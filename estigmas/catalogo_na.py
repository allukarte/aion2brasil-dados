"""Catálogo do NA para o Banco de Dados e o Editor de Build (rotina leve, complemento do LatAm).

O LatAm continua sendo a base: este script só ACRESCENTA ao site/equipamentos.json as peças (armas, armaduras,
acessórios, Arcanas...) que apareceram em fichas do NA e que ainda não estão no catálogo do LatAm. Essas peças
ganham "na": 1. As contagens de uso ("uso") continuam só do LatAm.

Para não pesar no site da NC: poucos servidores por dia (rodízio), poucas fichas por servidor, pausa entre os
pedidos e um teto de pedidos por rodada. Não guarda nome nem id de personagem: só itens, asas e pets vistos.

Uso: python3 estigmas/catalogo_na.py [TETO_DE_PEDIDOS]   (padrão 1200; TESTE=1 faz uma rodada mínima)
Saída: site/equipamentos.json (itens novos com "na": 1) e dados/regioes/na-catalogo.json (resumo)
"""
import datetime, json, os, random, sys, time, urllib.parse, urllib.request

TETO = int(sys.argv[1]) if len(sys.argv) > 1 else 1200
TESTE = os.environ.get("TESTE") == "1"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
SITE = "https://aion2.plaync.com/api/character/"
BUSCA = "https://api-search.plaync.com/aion2global/search/v2/character"
PAUSA = 1.2
SERV_DIA = 1 if TESTE else 4      # servidores por região por dia (NA Leste 18, NA Oeste 10: rodízio)
FICHAS = 3 if TESTE else 25       # fichas nível 45 por servidor
DETALHES = 5 if TESTE else 300    # detalhes de peças novas por rodada
pedidos = 0


def get(url):
    global pedidos
    if pedidos >= TETO:
        return None
    pedidos += 1
    for t in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30)
            d = json.load(r)
            time.sleep(PAUSA)
            return d
        except Exception as e:
            print("  erro:", str(e)[:120], flush=True)
            time.sleep(5 * (t + 1))
    return None


def ficha(reg, rota, **q):
    q.update(lang="pt-BR", region=reg)
    return get(SITE + rota + "?" + urllib.parse.urlencode(q))


hoje = datetime.date.today()
dia = hoje.toordinal()
cat = json.load(open("site/equipamentos.json", encoding="utf-8"))
itens = cat["itens"]
resumo = {"data": hoje.isoformat(), "servidores": [], "fichas": 0, "itens_novos": 0, "asas": {}, "pets": {}, "pecas_vistas": 0}
novos = {}  # id -> (região, servidor, personagem, slotPos, dados básicos)

for reg in ("nae", "naw"):
    try:
        sv = json.load(open("dados/regioes/%s/servidores.json" % reg))["servidores"]
    except OSError:
        print("sem lista de servidores de", reg)
        continue
    sv = sorted(sv, key=lambda s: s["serverId"])
    hojesv = [sv[(dia * SERV_DIA + k) % len(sv)] for k in range(SERV_DIA)]
    for s in hojesv:
        if pedidos >= TETO:
            break
        letra = random.choice("aeiorns")
        q = {"keyword": letra, "page": random.randint(1, 3), "size": 200, "race": s["raceId"], "serverId": s["serverId"],
             "region": reg, "localeInfo": "pt-BR"}
        d = get(BUSCA + "?" + urllib.parse.urlencode(q))
        lst = (d or {}).get("list") or []
        if TESTE and lst:
            print("chaves da busca:", sorted(lst[0].keys()))
        nv45 = [r for r in lst if (r.get("level") or 0) >= 45 and r.get("characterId")]
        random.shuffle(nv45)
        resumo["servidores"].append([reg, s["serverId"], s["serverName"], len(lst), len(nv45)])
        print(reg, s["serverId"], s["serverName"], "busca:", len(lst), "nível 45:", len(nv45), flush=True)
        for r in nv45[:FICHAS]:
            cid = urllib.parse.unquote(r["characterId"])
            e = ficha(reg, "equipment", serverId=s["serverId"], characterId=cid)
            if not e:
                continue
            resumo["fichas"] += 1
            eq = (e.get("equipment") or {})
            for x in eq.get("equipmentList") or []:
                resumo["pecas_vistas"] += 1
                i = str(x["id"])
                if i not in itens and i not in novos:
                    novos[i] = (reg, s["serverId"], cid, x["slotPos"],
                                {"n": x["name"], "g": x["grade"], "i": x.get("icon", "").rsplit("/", 1)[-1], "s": x["slotPosName"]})
            pw = e.get("petwing") or {}
            w = pw.get("wing") or e.get("wing")
            if isinstance(w, dict) and w.get("name"):
                resumo["asas"][w["name"]] = resumo["asas"].get(w["name"], 0) + 1
                resumo.setdefault("asas_info", {})[w["name"]] = {"id": w.get("id"), "g": w.get("grade"), "i": (w.get("icon") or "").rsplit("/", 1)[-1]}
            p = pw.get("pet") or e.get("pet")
            if isinstance(p, dict) and p.get("name"):
                resumo["pets"][p["name"]] = resumo["pets"].get(p["name"], 0) + 1
                resumo.setdefault("pets_info", {})[p["name"]] = {"id": p.get("id"), "i": (p.get("icon") or "").rsplit("/", 1)[-1]}
            if TESTE:
                print("petwing:", json.dumps(pw, ensure_ascii=False)[:300])


def stats(ms):
    return [[s.get("name"), s.get("value"), s.get("extra", "0")] for s in (ms or [])]


feitos = 0
for i, (reg, sid, cid, sp, base) in list(novos.items())[:DETALHES]:
    d0 = ficha(reg, "equipment/item", serverId=sid, characterId=cid, id=i, enchantLevel=0, slotPos=sp)
    if not d0 or "level" not in d0:
        continue
    it = dict(base)
    it.update({"lv": d0.get("level"), "cat": d0.get("categoryName"), "cls": d0.get("classNames") or [], "raca": d0.get("raceName"),
               "nv": d0.get("equipLevel"), "mE": d0.get("maxEnchantLevel") or 0, "mX": d0.get("maxExceedEnchantLevel") or 0,
               "b": stats(d0.get("mainStats")), "o": d0.get("sources") or [], "na": 1})
    if (d0.get("set") or {}).get("name"):
        it["set"] = d0["set"]["name"]
        cat.setdefault("conjuntos", {}).setdefault(d0["set"]["name"], d0["set"])
    for k in ("subStats", "randomStats", "optionStats", "magicStoneStatList", "godStoneStatList"):
        if d0.get(k):
            it.setdefault("x", {})[k] = d0[k]
    if it["mE"]:
        dm = ficha(reg, "equipment/item", serverId=sid, characterId=cid, id=i, enchantLevel=it["mE"], slotPos=sp)
        if dm and dm.get("mainStats"):
            it["m"] = stats(dm["mainStats"])
    itens[i] = it
    feitos += 1

resumo["itens_novos"] = feitos
resumo["pedidos"] = pedidos
cat["itens"] = {k: itens[k] for k in sorted(itens, key=lambda k: int(k))}
cat["na"] = {"atualizado": hoje.isoformat(), "itens": sum(1 for v in itens.values() if v.get("na"))}
if not TESTE:
    json.dump(cat, open("site/equipamentos.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
# histórico curto do NA (sem nomes nem ids de personagem)
try:
    hist = json.load(open("dados/regioes/na-catalogo.json", encoding="utf-8"))
except (OSError, ValueError):
    hist = {"rodadas": []}
hist["rodadas"] = (hist["rodadas"] + [resumo])[-60:]
os.makedirs("dados/regioes", exist_ok=True)
json.dump(hist, open("dados/regioes/na-catalogo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("fichas", resumo["fichas"], "| peças novas no catálogo:", feitos, "| itens do NA no catálogo:", cat["na"]["itens"],
      "| pedidos:", pedidos, "| asas:", len(resumo["asas"]), "| pets:", len(resumo["pets"]))
