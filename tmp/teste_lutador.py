import json, urllib.request, urllib.parse, collections, time
BUSCA = "https://api-search.plaync.com/aion2global/search/v2/character"
SITE = "https://aion2.plaync.com/api/character/"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
def get(url):
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30))
    except Exception as e:
        return {"erro": str(e)[:200]}
    time.sleep(0.7)
    return d
def busca(q): return get(BUSCA + "?" + urllib.parse.urlencode(q))
def conta(l): return collections.Counter(r.get("pcId") for r in l).most_common(20)
for reg in ("la", "sa", "LA"):
    q = {"keyword": "a", "page": 1, "size": 200, "race": 1, "serverId": 1401, "region": reg, "localeInfo": "pt-BR"}
    d = busca(q); l = d.get("list") or []
    print("LatAm region", reg, "->", len(l), d.get("pagination", d.get("erro")), conta(l))
# mapa pcId -> classe pelo perfil
mapa = {}
for reg, sv, race in (("la", 1401, 1), ("la", 1402, 1), ("la", 2401, 2), ("nae", 1101, 1)):
    for kw in "aeo":
        l = busca({"keyword": kw, "page": 1, "size": 200, "race": race, "serverId": sv, "region": reg, "localeInfo": "pt-BR"}).get("list") or []
        for r in l:
            p = r.get("pcId")
            if p in mapa or not r.get("characterId"): continue
            inf = get(SITE + "info?" + urllib.parse.urlencode({"lang": "pt-BR", "region": reg, "serverId": sv, "characterId": urllib.parse.unquote(r["characterId"])}))
            pf = (inf or {}).get("profile") or {}
            mapa[p] = (pf.get("className"), pf.get("pcId"), pf.get("gender") or pf.get("genderName"))
print("pcId -> classe:", json.dumps({str(k): v for k, v in sorted(mapa.items(), key=lambda x: (x[0] or 0))}, ensure_ascii=False))
# filtros de classe na busca (nae)
for extra in ({"classId": 12}, {"pcId": 12}, {"classIds": "12"}, {"class": "Fighter"}, {"classId": 2}):
    q = {"keyword": "a", "page": 1, "size": 200, "race": 1, "serverId": 1101, "region": "nae", "localeInfo": "pt-BR"}; q.update(extra)
    d = busca(q); l = d.get("list") or []
    print("filtro", extra, "->", len(l), d.get("pagination", d.get("erro")), conta(l)[:8])
