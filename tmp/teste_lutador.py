import json, urllib.request, urllib.parse, collections, time
BUSCA = "https://api-search.plaync.com/aion2global/search/v2/character"
UA = "Mozilla/5.0 (aion2brasil robo)"
def get(q):
    url = BUSCA + "?" + urllib.parse.urlencode(q, doseq=True)
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30))
    except Exception as e:
        return {"erro": str(e)[:200]}
    time.sleep(0.7)
    return d
base = {"keyword": "a", "size": 200, "page": 1, "race": 1, "serverId": 1401, "region": "sa", "localeInfo": "pt-BR"}
d = get(base)
lst = d.get("list") or []
print("sem filtro:", len(lst), "chaves:", sorted(lst[0].keys()) if lst else d)
for k in ("classId", "pcId", "className", "classText"):
    print(" ", k, collections.Counter(str(r.get(k)) for r in lst).most_common(12))
print("pagina:", {k: v for k, v in d.items() if k != "list"})
for nome, extra in [("classId=12", {"classId": 12}), ("classIds=12", {"classIds": 12}), ("pcId=12", {"pcId": 12}),
                    ("classId=2", {"classId": 2}), ("classId=12 keyword e", {"classId": 12, "keyword": "e"})]:
    q = dict(base); q.update(extra)
    d = get(q); l = d.get("list") or []
    print(nome, "->", len(l), collections.Counter(str(r.get("classId", r.get("pcId"))) for r in l).most_common(5), {k: v for k, v in d.items() if k != "list"} if not l else "")
# pagina 2..5 sem filtro: procurar qualquer 12
c = collections.Counter()
for pg in range(1, 8):
    q = dict(base); q["page"] = pg; q["keyword"] = "o"
    l = get(q).get("list") or []
    for r in l: c[str(r.get("classId", r.get("pcId")))] += 1
print("varias paginas keyword o:", c.most_common())
