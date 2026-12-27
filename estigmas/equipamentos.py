"""Lista de equipamentos para o Editor de Build do site (nome, ícone, nível de item, atributos e de onde sai).

Lê a lista de personagens do robô (estado/*.json.gz) e, para cada classe e facção, escolhe personagens
nível 45 espalhados por todo o nível de item (do mais fraco ao mais forte), para pegar as peças que o
pessoal realmente usa em cada fase. Abre a ficha pública oficial (a mesma da Busca de Personagem) e o
detalhe de cada peça nova. Não guarda nada que identifique o personagem (sem nome nem id): só os itens, quantas vezes cada um
apareceu por classe e, de cada ficha lida, a classe, o GS do jogo e o GS só das peças.

Uso: python3 estigmas/equipamentos.py [POR_GRUPO]   (padrão: 25 personagens por classe e facção)
Saída: site/equipamentos.json
"""
import collections, datetime, glob, gzip, json, sys, time, urllib.parse, urllib.request

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25
SITE = "https://aion2.plaync.com/api/character/"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
CLASSE = {2: "Gladiador", 3: "Templário", 4: "Arqueiro", 5: "Assassino", 6: "Espiritualista", 7: "Mago", 8: "Clérigo", 9: "Encantador", 12: "Lutador"}
PAUSA = 0.8


def pega(rota, **q):
    q.update(lang="pt-BR", region="la")
    url = SITE + rota + "?" + urllib.parse.urlencode(q)
    for t in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30)
            return json.load(r)
        except Exception:
            time.sleep(5 * (t + 1))
    return None


grupos = collections.defaultdict(list)
for f in glob.glob("estado/*.json.gz"):
    S = json.load(gzip.open(f))
    for cid, p in S["p"].items():
        if p.get("l", 0) >= 45 and p.get("i") and p.get("c") in CLASSE and p.get("r") in (1, 2):
            grupos[(p["c"], p["r"])].append((p["i"], S["id"], cid))
# classes novas que ainda não estão nas listas dos servidores: usa o personagem de referência guardado pelo robô
try:
    for c, (nv, sv, cid) in json.load(open("estado/classes-novas.json")).items():
        if int(c) in CLASSE and not any(k[0] == int(c) for k in grupos):
            grupos[(int(c), 0)].append((0, sv, cid))
except (OSError, ValueError):
    pass

itens, dono, uso, pares, amostra = {}, {}, collections.defaultdict(collections.Counter), [], []
lidos = 0
novos = []  # quantas peças novas cada ficha trouxe (para saber quando parar de ampliar)
for (c, r), L in sorted(grupos.items()):
    L.sort()
    esc = [L[int(k * (len(L) - 1) / max(1, N - 1))] for k in range(min(N, len(L)))]
    for il, sv, cid in esc:
        d = pega("equipment", serverId=sv, characterId=cid)
        time.sleep(PAUSA)
        lst = (((d or {}).get("equipment") or {}).get("equipmentList")) or []
        if not lst:
            continue
        lidos += 1
        inf = pega("info", serverId=sv, characterId=cid)
        time.sleep(PAUSA)
        il = next((x.get("value") for x in (((inf or {}).get("stat") or {}).get("statList") or []) if x.get("type") == "ItemLevel"), 0)
        if il:
            est = sum(k.get("skillLevel", 0) for k in (((d or {}).get("skill") or {}).get("skillList") or []) if k.get("category") == "Dp" and k.get("equip"))
            pares.append([c, il, [[e["id"], e.get("enchantLevel", 0), e.get("exceedLevel", 0) or 0] for e in lst], est])
            # para descobrir quanto o nível das skills e o Daevanion pesam no GS e no CP (sem nome nem id)
            pf = (inf or {}).get("profile") or {}
            sk = [[k.get("id"), k.get("category"), k.get("skillLevel", 0), k.get("equip", 0)] for k in (((d or {}).get("skill") or {}).get("skillList") or [])]
            dv = [[b.get("id"), b.get("openNodeCount", 0)] for b in ((((inf or {}).get("daevanion") or {}).get("boardList")) or [])]
            amostra.append({"c": c, "il": il, "cp": pf.get("combatPower", 0), "eq": pares[-1][2], "sk": sk, "dv": dv})
        antes = len(itens)
        for e in lst:
            i = e["id"]
            uso[c][i] += 1
            if i not in itens:
                itens[i] = {"n": e["name"], "g": e["grade"], "i": e.get("icon", "").rsplit("/", 1)[-1], "s": e["slotPosName"]}
                dono[i] = (sv, cid, e["slotPos"])
        novos.append(len(itens) - antes)
    print(CLASSE[c], {1: "Elyos", 2: "Asmodiano"}.get(r, "referência"), len(esc), "personagens; itens até agora:", len(itens),
          "| novos nas últimas 100 fichas:", sum(novos[-100:]), flush=True)


def stats(ms):
    return [[s.get("name"), s.get("value"), s.get("extra", "0")] for s in (ms or [])]


conj, exemplo = {}, None
for n, (i, (sv, cid, sp)) in enumerate(sorted(dono.items())):
    d0 = pega("equipment/item", serverId=sv, characterId=cid, id=i, enchantLevel=0, slotPos=sp)
    time.sleep(PAUSA)
    if not d0 or "level" not in d0:
        continue
    it = itens[i]
    it.update({"lv": d0.get("level"), "cat": d0.get("categoryName"), "cls": d0.get("classNames") or [], "raca": d0.get("raceName"),
               "nv": d0.get("equipLevel"), "mE": d0.get("maxEnchantLevel") or 0, "mX": d0.get("maxExceedEnchantLevel") or 0,
               "b": stats(d0.get("mainStats")), "o": d0.get("sources") or []})
    if (d0.get("set") or {}).get("name"):
        it["set"] = d0["set"]["name"]
        conj.setdefault(d0["set"]["name"], d0["set"])  # efeitos do conjunto, como vêm da ficha
        if exemplo is None:
            exemplo = d0
    for k in ("subStats", "randomStats", "optionStats", "magicStoneStatList", "godStoneStatList"):
        if d0.get(k):
            it.setdefault("x", {})[k] = d0[k]  # campos extras que a página pode mostrar depois
    if it["mE"]:
        dm = pega("equipment/item", serverId=sv, characterId=cid, id=i, enchantLevel=it["mE"], slotPos=sp)
        time.sleep(PAUSA)
        if dm and dm.get("mainStats"):
            it["m"] = stats(dm["mainStats"])
    if n % 100 == 0:
        print("detalhes", n, "de", len(dono), flush=True)

# GS do jogo x GS só das peças (nível de item + aprimoramento + superação): o resto vem de Daevanion, pedras etc.
gx = []
for c, il, L, est in pares:  # [classe, GS do jogo, GS das peças, níveis das Estigmas equipadas]
    if all("lv" in itens.get(i, {}) for i, a, x in L):
        gx.append([c, il, sum(itens[i]["lv"] + a + x for i, a, x in L), est])
out = {"atualizado": datetime.date.today().isoformat(), "fonte": "ficha oficial (aion2.plaync.com)", "personagens": lidos,
       "icone": "https://assets.playnccdn.com/static-aion2-gamedata/resources/",
       "itens": {str(i): v for i, v in sorted(itens.items()) if "lv" in v},
       "gs": sorted(gx, key=lambda r: r[2]),
       "uso": {str(c): {str(i): k for i, k in u.most_common()} for c, u in uso.items()},
       "conjuntos": conj}
# mantém as peças que só apareceram no NA (catalogo_na.py): o LatAm tem prioridade, o NA só completa
try:
    velho = json.load(open("site/equipamentos.json", encoding="utf-8"))
    for i, v in (velho.get("itens") or {}).items():
        if v.get("na") and i not in out["itens"]:
            out["itens"][i] = v
    for k, v in (velho.get("conjuntos") or {}).items():
        out["conjuntos"].setdefault(k, v)
    if velho.get("na"):
        out["na"] = velho["na"]
except (OSError, ValueError):
    pass
json.dump(out, open("site/equipamentos.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
for a in amostra:
    a["pc"] = sum(itens[i]["lv"] + e + x for i, e, x in a["eq"]) if all("lv" in itens.get(i, {}) for i, e, x in a["eq"]) else None
json.dump({"atualizado": out["atualizado"], "amostra": amostra}, open("analise/gs-skills.json", "w", encoding="utf-8"), separators=(",", ":"))
json.dump({"chaves": sorted((exemplo or {}).keys()), "exemplo": exemplo}, open("analise/item-exemplo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("itens", len(out["itens"]), "personagens", lidos, "conjuntos", len(conj), "| peças novas por 100 fichas, do início ao fim:",
      [sum(novos[k:k + 100]) for k in range(0, len(novos), 100)])
