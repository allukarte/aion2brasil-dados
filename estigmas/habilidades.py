"""Lista oficial das habilidades de cada classe (nomes em PT, ícones e categoria), para o Editor de Build do site.

Abre a ficha pública oficial (a mesma da Busca de Personagem) do personagem com mais CP de cada classe no LatAm
e guarda só a lista de habilidades da classe (nada do personagem: sem nome, id ou níveis).
Saída: site/habilidades.json
"""
import collections, datetime, glob, gzip, json, sys, time, urllib.parse, urllib.request

SITE = "https://aion2.plaync.com/api/character/equipment?"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
CLASSE = {2: "Gladiador", 3: "Templário", 4: "Arqueiro", 5: "Assassino", 6: "Espiritualista", 7: "Mago", 8: "Clérigo", 9: "Encantador", 12: "Lutador"}
CAT = {"Active": "a", "Passive": "p", "Dp": "e"}

cand = collections.defaultdict(list)
for f in glob.glob("estado/*.json.gz"):
    S = json.load(gzip.open(f))
    for cid, p in S["p"].items():
        if p.get("l", 0) >= 45 and p.get("cp") and p.get("c") in CLASSE and p.get("k"):
            cand[p["c"]].append((p["cp"], S["id"], cid))
# classes novas que ainda não estão nas listas dos servidores (o robô acha pela busca no modo daevanion)
try:
    for c, (nv, sv, cid) in json.load(open("estado/classes-novas.json")).items():
        if int(c) in CLASSE and not cand[int(c)]:
            cand[int(c)].append((nv, sv, cid))
except (OSError, ValueError):
    pass


def ficha(sv, cid, lang="pt-BR"):
    q = urllib.parse.urlencode({"lang": lang, "region": "la", "serverId": sv, "characterId": cid})
    for t in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(SITE + q, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30)
            return json.load(r)
        except Exception:
            time.sleep(5 * (t + 1))
    return None


out = {"atualizado": datetime.date.today().isoformat(), "fonte": "ficha oficial (aion2.plaync.com)", "classes": {}}
for c, nome in CLASSE.items():
    lista = None
    for cp, sv, cid in sorted(cand[c], reverse=True)[:5]:
        d = ficha(sv, cid)
        time.sleep(1)
        sk = ((d or {}).get("skill") or {}).get("skillList") or []
        if len(sk) >= 30:
            lista = sk
            en = {}
            for lang in ("en-US", "en"):
                d2 = ficha(sv, cid, lang)
                time.sleep(1)
                en = {k["id"]: k["name"] for k in (((d2 or {}).get("skill") or {}).get("skillList") or [])}
                if en and any(en[i] != k["name"] for k in sk for i in [k["id"]] if i in en):
                    break
            break
    if not lista:
        print(nome, "sem ficha", flush=True)
        continue
    hs = [{"id": k["id"], "n": k["name"], "c": CAT.get(k.get("category"), "?"), "nv": k.get("needLevel", 1),
           "i": k.get("icon", "").rsplit("/", 1)[-1], "en": en.get(k["id"], "")} for k in lista]
    out["classes"][str(c)] = {"nome": nome, "habilidades": hs}
    print(nome, collections.Counter(h["c"] for h in hs), flush=True)

json.dump(out, open("site/habilidades.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
