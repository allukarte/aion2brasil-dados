"""Rotina 2 do NA: monta aos poucos a lista de personagens nível 45 do NA com o CP de cada um.

O LatAm tem prioridade: esta rotina é leve e roda uma vez por dia, longe do robô do LatAm, com tempo
limitado (MINUTOS), pausa entre pedidos e sem nomes. Cada dia ela:
  1. descobre personagens nível 45 em alguns servidores (busca oficial por letras, em rodízio);
  2. lê o CP (ficha oficial) primeiro de quem ainda não tem CP, depois de quem tem CP com mais de 21 dias.
Com o tempo a amostra cresce e os maiores CP de cada classe ficam confiáveis (contar.py com REGIAO=na).

Guarda em estado-na/<servidor>.json.gz: {id, nome, raca, regiao, p: {characterId: {c, l, cp, i, q, v}}}
(c = classe, l = nível, cp, i = nível de item, q = data do CP, v = data em que foi visto). Sem nome do personagem.
Uso: MINUTOS=170 python3 estigmas/na_cp.py
"""
import datetime, glob, gzip, json, os, random, time, urllib.parse, urllib.request

MINUTOS = float(os.environ.get("MINUTOS", "170"))
PAUSA = float(os.environ.get("PAUSA", "1.0"))
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
BUSCA = "https://api-search.plaync.com/aion2global/search/v2/character"
INFO = "https://aion2.plaync.com/api/character/info"
CLASSE = {"Gladiador": 2, "Templário": 3, "Arqueiro": 4, "Assassino": 5, "Espiritualista": 6, "Mago": 7, "Feiticeiro": 7,
          "Clérigo": 8, "Encantador": 9, "Lutador": 12}
BUSCAS_POR_SERV = 6
SERV_DIA = 6           # servidores por região que ganham buscas novas por dia (NA Leste 18, NA Oeste 10)
VELHO = 21             # dias para reler o CP
t0 = time.time()
hoje = datetime.date.today()
H = hoje.isoformat()
pedidos = 0


def tempo():
    return (time.time() - t0) / 60 < MINUTOS


def get(url):
    global pedidos
    pedidos += 1
    for t in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30)
            d = json.load(r)
            time.sleep(PAUSA)
            return d
        except Exception as e:
            print("  erro:", str(e)[:100], flush=True)
            time.sleep(5 * (t + 1))
    return None


os.makedirs("estado-na", exist_ok=True)
E, SV = {}, {}
for reg in ("nae", "naw"):
    for s in json.load(open("dados/regioes/%s/servidores.json" % reg))["servidores"]:
        sid = s["serverId"]
        SV[sid] = (reg, s)
        f = "estado-na/%d.json.gz" % sid
        E[sid] = json.load(gzip.open(f)) if os.path.exists(f) else {"id": sid, "nome": s["serverName"], "raca": s["raceId"], "regiao": reg, "p": {}}

# 1) descoberta: rodízio de servidores por região
dia = hoje.toordinal()
novos = 0
for reg in ("nae", "naw"):
    lst = sorted(k for k, v in SV.items() if v[0] == reg)
    for k in range(SERV_DIA):
        sid = lst[(dia * SERV_DIA + k) % len(lst)]
        s = SV[sid][1]
        for b in range(BUSCAS_POR_SERV):
            if not tempo():
                break
            kw = random.choice("aeiou") + random.choice("lnrsmtkdc")
            q = {"keyword": kw, "page": random.randint(1, 4), "size": 200, "race": s["raceId"], "serverId": sid, "region": reg, "localeInfo": "pt-BR"}
            d = get(BUSCA + "?" + urllib.parse.urlencode(q))
            for r in (d or {}).get("list") or []:
                if (r.get("level") or 0) >= 45 and r.get("characterId"):
                    cid = urllib.parse.unquote(r["characterId"])
                    p = E[sid]["p"].get(cid)
                    if p is None:
                        E[sid]["p"][cid] = {"l": r["level"], "v": H}
                        novos += 1
                    else:
                        p["v"] = H
print("descoberta: novos nível 45:", novos, "| pedidos:", pedidos, flush=True)

# 2) CP: primeiro quem não tem, depois os mais velhos
fila = []
for sid, S in E.items():
    for cid, p in S["p"].items():
        if not p.get("cp"):
            fila.append((0, random.random(), sid, cid))
        elif (hoje - datetime.date.fromisoformat(p.get("q", "2000-01-01"))).days >= VELHO:
            fila.append((1, random.random(), sid, cid))
fila.sort()
lidos = 0
for _, _, sid, cid in fila:
    if not tempo():
        break
    reg = SV[sid][0]
    d = get(INFO + "?" + urllib.parse.urlencode({"lang": "pt-BR", "region": reg, "serverId": sid, "characterId": cid}))
    pf = (d or {}).get("profile") or {}
    p = E[sid]["p"][cid]
    if not pf.get("characterId") and not pf.get("combatPower"):
        p["q"] = H  # sem ficha: não tenta de novo antes de 21 dias
        continue
    p["cp"] = pf.get("combatPower", 0)
    p["c"] = CLASSE.get(pf.get("className"), pf.get("pcId"))
    p["l"] = pf.get("characterLevel", p.get("l"))
    p["i"] = next((x.get("value") for x in (((d or {}).get("stat") or {}).get("statList") or []) if x.get("type") == "ItemLevel"), 0)
    p["q"] = H
    lidos += 1
    if lidos % 500 == 0:
        print("CP lidos:", lidos, flush=True)

for sid, S in E.items():
    json.dump(S, gzip.open("estado-na/%d.json.gz" % sid, "wt", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
tot = sum(len(S["p"]) for S in E.values())
comcp = sum(1 for S in E.values() for p in S["p"].values() if p.get("cp"))
res = {"data": H, "novos": novos, "cp_lidos": lidos, "pedidos": pedidos, "minutos": round((time.time() - t0) / 60, 1),
       "personagens_45": tot, "com_cp": comcp, "fila_restante": max(0, len(fila) - lidos)}
try:
    hist = json.load(open("dados/regioes/na-cp.json"))
except (OSError, ValueError):
    hist = {"rodadas": []}
hist["rodadas"] = (hist["rodadas"] + [res])[-90:]
json.dump(hist, open("dados/regioes/na-cp.json", "w"), indent=1)
print(json.dumps(res, ensure_ascii=False))
