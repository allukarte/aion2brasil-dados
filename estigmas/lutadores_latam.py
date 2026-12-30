"""Lutadores do LatAm na lista do robô (29/12/2026).

A busca por classe que o robô Go usa (biblioteca aion2-api, ClassIDs) não devolve o Lutador (classe 12),
então nenhum Lutador entrava em estado/*.json.gz e o Lutador ficava zerado no Censo, nas Estigmas e
em "O que os mais fortes usam". Na busca oficial o personagem vem com pcId (classe + gênero):
5-8 Gladiador, 9-12 Templário, ..., 33-36 Encantador e 45-48 Lutador. Filtrando por pcId 45-48 a busca acha.

Este script roda antes do robô Go: para cada servidor do LatAm (uma vez por semana), busca letra por letra
os Lutadores e põe na lista com c=12. O robô Go depois consulta o CP deles (fila começa pelos sem consulta).
Uso: python3 estigmas/lutadores_latam.py [MINUTOS]   (padrão 15)
"""
import datetime, gzip, json, os, re, sys, time, urllib.parse, urllib.request

BUSCA = "https://api-search.plaync.com/aion2global/search/v2/character"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
PCID = [45, 46, 47, 48]
LETRAS = list("abcdefghijklmnopqrstuvwxyz0123456789")
PAUSA = 0.45
MAX = float(sys.argv[1]) if len(sys.argv) > 1 else 15
INI = time.time()
HOJE = datetime.date.today().isoformat()
CONTROLE = "estado/lutadores-latam.json"
TAG = re.compile(r"<[^>]+>")  # a busca devolve o nome com <strong> em volta da letra buscada


def tempo():
    return time.time() - INI < MAX * 60


def busca(q):
    url = BUSCA + "?" + urllib.parse.urlencode(q, doseq=True)
    for t in range(3):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30))
            time.sleep(PAUSA)
            return d
        except Exception as e:
            print("  erro:", str(e)[:120], flush=True)
            time.sleep(5 * (t + 1))
    return None


try:
    ctl = json.load(open(CONTROLE))
except (OSError, ValueError):
    ctl = {}

sv = json.load(open("dados/servidores.json"))["servidores"]
novos = total = 0
for s in sorted(sv, key=lambda x: ctl.get(str(x["serverId"]), {}).get("dia", "")):
    sid = str(s["serverId"])
    c = ctl.get(sid, {})
    if c.get("dia") and c.get("prox", 0) == 0 and (datetime.date.today() - datetime.date.fromisoformat(c["dia"])).days < 7:
        continue
    if not tempo():
        break
    f = "estado/%s.json.gz" % sid
    try:
        S = json.load(gzip.open(f))
    except OSError:
        print("sem lista de", s["serverName"]); continue
    P = S.setdefault("p", {})
    achados = 0
    i = c.get("prox", 0)
    while i < len(LETRAS):
        if not tempo():
            break
        pg = 1
        while True:
            d = busca({"keyword": LETRAS[i], "page": pg, "size": 200, "race": s["raceId"], "serverId": s["serverId"],
                       "region": "la", "localeInfo": "pt-BR", "pcId": PCID})
            lst = (d or {}).get("list") or []
            for r in lst:
                if r.get("pcId") not in PCID or not r.get("characterId"):
                    continue
                cid = urllib.parse.unquote(r["characterId"])
                nome = TAG.sub("", r.get("name") or "")
                p = P.get(cid)
                if p is None:
                    P[cid] = {"n": nome, "c": 12, "l": r.get("level") or 0, "r": s["raceId"], "v": HOJE}
                    novos += 1
                else:
                    p["c"] = 12; p["l"] = r.get("level") or p.get("l", 0); p["n"] = nome or p.get("n", "")
                achados += 1
            pag = (d or {}).get("pagination") or {}
            if not lst or pg >= (pag.get("endPage") or 1):
                break
            pg += 1
        i += 1
    terminou = i >= len(LETRAS)
    ctl[sid] = {"dia": HOJE if terminou else c.get("dia", ""), "prox": 0 if terminou else i}
    with gzip.open(f, "wt", encoding="utf-8") as g:
        json.dump(S, g, ensure_ascii=False, separators=(",", ":"))
    total += achados
    n12 = sum(1 for p in P.values() if p.get("c") == 12)
    print(s["serverName"], sid, "letras até", i, "achados", achados, "Lutadores na lista", n12, flush=True)

json.dump(ctl, open(CONTROLE, "w"), indent=1)
print("fim: novos", novos, "vistos", total, "em", int(time.time() - INI), "s")
