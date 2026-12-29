import json, urllib.request, urllib.parse, collections, time
BUSCA = "https://api-search.plaync.com/aion2global/search/v2/character"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
def get(url):
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30))
    except Exception as e:
        return {"erro": str(e)[:200]}
    time.sleep(0.7)
    return d
def busca(q): return get(BUSCA + "?" + urllib.parse.urlencode(q, doseq=True))
def conta(l): return collections.Counter(r.get("pcId") for r in l).most_common(10)
B = {"keyword": "a", "page": 1, "size": 200, "race": 1, "serverId": 1401, "region": "la", "localeInfo": "pt-BR"}
for extra in ({"pcId": 34}, {"pcId": 45}, {"pcId": [45, 46, 47, 48]}, {"pcIds": "45,46,47,48"}, {"pcId": "45,46,47,48"},
              {"classId": 12}, {"classId": 9}, {"class": 12}, {"classType": 12}, {"pcClass": 12}, {"job": 12}):
    q = dict(B); q.update(extra); d = busca(q); l = d.get("list") or []
    print(extra, "->", len(l), (d.get("pagination") or {}).get("total"), d.get("erro", ""), conta(l))
c = collections.Counter(); tot = 0
for sv, race in ((1401, 1), (1402, 1), (2401, 2), (2402, 2)):
    for kw in "aeionr":
        l = busca(dict(B, serverId=sv, race=race, keyword=kw)).get("list") or []
        tot += len(l)
        for r in l: c[r.get("pcId")] += 1
print("amostra sem filtro", tot, "lutadores (45-48):", sum(c[x] for x in (45, 46, 47, 48)), c.most_common())
