"""Quanto cada nó de Daevanion soma no GS (análise para o Editor de Build; não vai para o site).

Escolhe N personagens nível 45 de cada classe, espalhados pelo nível de item, e lê na ficha oficial:
equipamento (peças e Estigmas), GS do jogo e os nós abertos dos 6 tabuleiros (com o grau de cada nó).
Não guarda nome nem id. Saída: analise/daevanion-gs.json
Uso: python3 analise/daevanion_gs.py [N]   (padrão 20 por classe)
"""
import collections, datetime, glob, gzip, json, sys, time, urllib.parse, urllib.request
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
SITE = "https://aion2.plaync.com/api/character/"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
PAUSA = 0.8


def pega(rota, **q):
    q.update(lang="pt-BR", region="la")
    url = SITE + rota + "?" + urllib.parse.urlencode(q)
    for t in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30))
        except Exception:
            time.sleep(5 * (t + 1))
    return None


EQ = json.load(open("site/equipamentos.json", encoding="utf-8"))["itens"]
grupos = collections.defaultdict(list)
for f in glob.glob("estado/*.json.gz"):
    S = json.load(gzip.open(f))
    for cid, p in S["p"].items():
        if p.get("l", 0) >= 45 and p.get("i") and 2 <= p.get("c", 0) <= 9:
            grupos[p["c"]].append((p["i"], S["id"], cid))
out, exemplo = [], None
for c, L in sorted(grupos.items()):
    L.sort()
    for il0, sv, cid in [L[int(k * (len(L) - 1) / max(1, N - 1))] for k in range(min(N, len(L)))]:
        d = pega("equipment", serverId=sv, characterId=cid); time.sleep(PAUSA)
        lst = (((d or {}).get("equipment") or {}).get("equipmentList")) or []
        if not lst or not all(str(e["id"]) in EQ for e in lst):
            continue
        inf = pega("info", serverId=sv, characterId=cid); time.sleep(PAUSA)
        il = next((x.get("value") for x in (((inf or {}).get("stat") or {}).get("statList") or []) if x.get("type") == "ItemLevel"), 0)
        if not il:
            continue
        pc = sum(EQ[str(e["id"])]["lv"] + e.get("enchantLevel", 0) + (e.get("exceedLevel", 0) or 0) for e in lst)
        est = sum(k.get("skillLevel", 0) for k in (((d or {}).get("skill") or {}).get("skillList") or []) if k.get("category") == "Dp" and k.get("equip"))
        tab, ok = {}, True
        for pos in range(1, 7):
            b = pega("daevanion/detail", serverId=sv, characterId=cid, boardId=(c - 1) * 10 + pos); time.sleep(PAUSA)
            if b is None:
                ok = False; break
            if exemplo is None and b.get("nodeList"):
                exemplo = {k: v for k, v in b.items() if k != "nodeList"}; exemplo["no"] = b["nodeList"][:3]
            tab[pos] = [[n.get("row"), n.get("col"), n.get("grade"), n.get("type")] for n in b.get("nodeList") or [] if n.get("open") in (1, True, "1")]
        if ok:
            out.append({"c": c, "il": il, "pc": pc, "est": est, "tab": tab})
    print("classe", c, "fichas", len(out), flush=True)
json.dump({"atualizado": datetime.date.today().isoformat(), "exemplo": exemplo, "amostra": out}, open("analise/daevanion-gs.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("ok", len(out))
