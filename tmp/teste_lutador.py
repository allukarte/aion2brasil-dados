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
def conta(l): return collections.Counter(str(r.get("classId", r.get("pcId"))) for r in l).most_common(12)
bases = {
 "sem region": {"keyword": "a", "size": 200, "page": 1, "race": 1, "serverId": 1401},
 "region la": {"keyword": "a", "size": 200, "page": 1, "race": 1, "serverId": 1401, "region": "la"},
 "region sa": {"keyword": "a", "size": 200, "page": 1, "race": 1, "serverId": 1401, "region": "sa"},
 "raceId sa": {"keyword": "a", "size": 200, "page": 1, "raceId": 1, "serverId": 1401, "region": "sa"},
 "so keyword": {"keyword": "a", "size": 50, "page": 1},
 "nae (controle)": {"keyword": "a", "size": 200, "page": 1, "race": 1, "serverId": 1101, "region": "nae", "localeInfo": "pt-BR"},
}
boa = None
for n, q in bases.items():
    d = get(q); l = d.get("list") or []
    print(n, "->", len(l), (sorted(l[0].keys()) if l else d.get("pagination", d)), conta(l))
    if l and not boa and "nae" not in n: boa = q
if boa:
    print("usando", boa)
    for extra in ({"classId": 12}, {"classIds": 12}, {"pcId": 12}, {"classId": 2}, {"class": 12}):
        q = dict(boa); q.update(extra); l = get(q).get("list") or []
        print(extra, "->", len(l), conta(l))
    c = collections.Counter()
    for kw in "aeiou":
        for pg in range(1, 4):
            q = dict(boa); q["page"] = pg; q["keyword"] = kw
            for r in get(q).get("list") or []: c[str(r.get("classId", r.get("pcId")))] += 1
    print("varias buscas sem filtro:", c.most_common())
