"""CP dos Lutadores do LatAm pela ficha oficial (31/12/2026).

A consulta de CP do robô Go (biblioteca aion2-api) falha para a maioria dos Lutadores (classe 12):
em 30/12, 2.243 de 2.941 consultados voltaram sem CP. Este script lê o CP direto na ficha oficial
(rota "info", a mesma do robô do NA) só para os Lutadores nível 45+ que estão sem CP.
Uso: python3 estigmas/lutadores_cp.py [MINUTOS]   (padrão 20)
"""
import datetime, glob, gzip, json, sys, time, urllib.parse, urllib.request

INFO = "https://aion2.plaync.com/api/character/info"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
PAUSA = 0.3
MAX = float(sys.argv[1]) if len(sys.argv) > 1 else 20
INI = time.time()
HOJE = datetime.date.today().isoformat()


def get(q):
    url = INFO + "?" + urllib.parse.urlencode(q)
    for t in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30))
        except Exception:
            time.sleep(4 * (t + 1))
    return None


lidos = sem = 0
for f in sorted(glob.glob("estado/*.json.gz")):
    if time.time() - INI > MAX * 60:
        break
    S = json.load(gzip.open(f))
    mudou = False
    for cid, p in S.get("p", {}).items():
        if time.time() - INI > MAX * 60:
            break
        if p.get("c") != 12 or (p.get("l") or 0) < 45 or (p.get("cp") or 0) > 0:
            continue
        d = get({"lang": "pt-BR", "region": "la", "serverId": S["id"], "characterId": cid}); time.sleep(PAUSA)
        pf = (d or {}).get("profile") or {}
        if not pf.get("combatPower"):
            sem += 1
            continue
        p["cp"] = pf["combatPower"]; p["l"] = pf.get("characterLevel", p.get("l"))
        p["i"] = next((x.get("value") for x in (((d or {}).get("stat") or {}).get("statList") or []) if x.get("type") == "ItemLevel"), p.get("i", 0))
        p["q"] = HOJE; p["k"] = False
        lidos += 1; mudou = True
        if lidos % 200 == 0:
            print("CP lidos:", lidos, flush=True)
    if mudou:
        with gzip.open(f, "wt", encoding="utf-8") as g:
            json.dump(S, g, ensure_ascii=False, separators=(",", ":"))
print("fim: CP lidos", lidos, "sem ficha", sem, "em", int(time.time() - INI), "s")
