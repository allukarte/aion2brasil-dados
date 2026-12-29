"""O que os personagens com mais CP de cada classe usam no LatAm (para os guias de classe).

Mesma escolha do contar.py (nível 45, sem CP suspeito, os TOP de cada classe por CP). Para cada um
lê a ficha pública oficial: equipamento, detalhe de cada peça (atributos sorteados e skills gravadas),
nível das skills e quantos nós abertos em cada tabuleiro de Daevanion.
Não guarda nome nem id de ninguém: só contagens por classe.

Uso: python3 estigmas/elite.py [TOP]   (padrão: 30 por classe)
Saída: dados/elite-AAAA-MM-DD.json (contagens) e analise/ficha-exemplo.json (formato da ficha, sem nome nem id)
"""
import collections, datetime, glob, gzip, json, os, sys, time, urllib.parse, urllib.request

TOP = int(sys.argv[1]) if len(sys.argv) > 1 else 30
SITE = "https://aion2.plaync.com/api/character/"
UA = "robo-aion2brasil (+https://www.aion2brasil.com.br)"
PAUSA = 0.7
CLASSE = {2: "Gladiador", 3: "Templário", 4: "Arqueiro", 5: "Assassino", 6: "Espiritualista", 7: "Mago", 8: "Clérigo", 9: "Encantador", 12: "Lutador"}
PRIVADO = {"characterId", "characterName", "serverId", "serverName", "legionName", "legionId", "guildName", "accountId", "profileImage", "userId"}


def pega(rota, **q):
    q.update(lang="pt-BR", region="la")
    url = SITE + rota + "?" + urllib.parse.urlencode(q)
    for t in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=30))
        except Exception:
            time.sleep(5 * (t + 1))
    return None


def suspeito(p, rep):
    if p.get("i"):
        return p["cp"] > p["i"] * 100
    return p["cp"] >= 300000 or (rep[p["cp"]] >= 3 and not p.get("k"))


def limpa(x):  # tira tudo que identifica a pessoa (o perfil vira só a lista de campos)
    if isinstance(x, dict):
        return {k: (sorted(v) if k == "profile" and isinstance(v, dict) else "…" if k in PRIVADO else limpa(v)) for k, v in x.items()}
    if isinstance(x, list):
        return [limpa(v) for v in x[:6]]
    return x


cand = collections.defaultdict(list)
for f in glob.glob("estado/*.json.gz"):
    S = json.load(gzip.open(f))
    rep = collections.Counter(p.get("cp", 0) for p in S["p"].values() if p.get("cp"))
    for cid, p in S["p"].items():
        if p.get("l", 0) >= 45 and p.get("cp") and p.get("c") in CLASSE and not suspeito(p, rep):
            cand[p["c"]].append((p["cp"], S["id"], cid))

C = lambda: collections.Counter()
saida = {"data": datetime.date.today().isoformat(), "top": TOP, "fonte": "ficha oficial (aion2.plaync.com), LatAm", "classes": {}}
SO = [x.strip() for x in os.environ.get("SO_CLASSES", "").split(",") if x.strip()]  # ex.: SO_CLASSES=Lutador lê só essa classe
if SO:  # parte da última leitura e troca só as classes pedidas
    ant = sorted(glob.glob("dados/elite-*.json"))
    if ant:
        velho = json.load(open(ant[-1], encoding="utf-8"))
        saida["classes"] = velho.get("classes", {})
        saida["parcial"] = {"base": os.path.basename(ant[-1]), "relidas": SO}
exemplo = {}
for c, nome in CLASSE.items():
    if SO and nome not in SO:
        continue
    L = sorted(cand[c], reverse=True)[:TOP]
    lidos = 0
    skills = collections.defaultdict(C)        # nome da skill -> {nível: quantos}
    sk_cat = {}
    slot_item = collections.defaultdict(C)     # slot -> nome da peça
    slot_stat = collections.defaultdict(C)     # slot -> atributo sorteado
    slot_gravada = collections.defaultdict(C)  # slot -> skill gravada
    gravada_nv = collections.defaultdict(C)    # skill gravada -> nível somado (para média)
    slot_n = C()
    conj = C()
    dv = collections.defaultdict(list)         # tabuleiro -> nós abertos de cada ficha
    slot_enc = collections.defaultdict(C)      # slot -> nível de encantamento (+N)
    slot_exc = collections.defaultdict(C)      # slot -> nível de superação (exceed)
    slot_grau = collections.defaultdict(C)     # slot -> grau da peça
    pets, pet_nv, asas, asa_enc, titulos = C(), C(), C(), C(), C()
    icone = {}                                 # nome -> ícone oficial (peças, pets, asas)
    cps = []
    for cp, sv, cid in L:
        d = pega("equipment", serverId=sv, characterId=cid); time.sleep(PAUSA)
        lst = (((d or {}).get("equipment") or {}).get("equipmentList")) or []
        if not lst:
            continue
        inf = pega("info", serverId=sv, characterId=cid); time.sleep(PAUSA)
        lidos += 1
        cps.append(cp)
        pw = (d or {}).get("petwing") or {}
        if (pw.get("pet") or {}).get("name"):
            pets[pw["pet"]["name"]] += 1; pet_nv[pw["pet"].get("level", 0)] += 1; icone[pw["pet"]["name"]] = pw["pet"].get("icon")
        if (pw.get("wing") or {}).get("name"):
            asas[pw["wing"]["name"]] += 1; asa_enc[pw["wing"].get("enchantLevel", 0)] += 1; icone[pw["wing"]["name"]] = pw["wing"].get("icon")
        for t in (((inf or {}).get("title") or {}).get("titleList") or []):
            if t.get("name"):
                titulos[(t.get("equipCategory") or "Etc", t["name"], t.get("grade") or "", " / ".join(x.get("desc", "") for x in t.get("equipStatList") or []))] += 1
        if not exemplo:
            exemplo = {"equipment": limpa(d), "info": limpa(inf)}
        for k in (((d or {}).get("skill") or {}).get("skillList") or []):
            if k.get("name"):
                skills[k["name"]][k.get("skillLevel", 0)] += 1
                sk_cat[k["name"]] = k.get("category")
        for b in ((((inf or {}).get("daevanion") or {}).get("boardList")) or []):
            dv[str(b.get("id"))].append(b.get("openNodeCount", 0))
        vistos = set()
        for e in lst:
            sp = e.get("slotPosName") or str(e.get("slotPos"))
            slot_n[sp] += 1
            slot_item[sp][e.get("name")] += 1
            slot_enc[sp][e.get("enchantLevel", 0)] += 1
            slot_exc[sp][e.get("exceedLevel", 0)] += 1
            slot_grau[sp][e.get("grade") or ""] += 1
            icone.setdefault(e.get("name"), e.get("icon"))
            it = pega("equipment/item", serverId=sv, characterId=cid, id=e["id"], enchantLevel=e.get("enchantLevel", 0), slotPos=e.get("slotPos")); time.sleep(PAUSA)
            if not it:
                continue
            if "item_" + sp not in exemplo:
                exemplo["item_" + sp] = limpa(it)
            for s in it.get("subStats") or []:
                slot_stat[sp][s.get("name")] += 1
            for s in it.get("subSkills") or []:
                slot_gravada[sp][s.get("name")] += 1
                gravada_nv[s.get("name")][s.get("level", 0)] += 1
            st = (it.get("set") or {}).get("name")
            if st and st not in vistos:
                vistos.add(st); conj[st] += 1
    saida["classes"][nome] = {
        "lidos": lidos, "cp_min": L[-1][0] if L else 0,
        "skills": {k: {"cat": sk_cat[k], "niveis": {str(n): q for n, q in sorted(v.items())}} for k, v in skills.items()},
        "slots": {sp: {"n": slot_n[sp], "pecas": slot_item[sp].most_common(6), "atributos": slot_stat[sp].most_common(12),
                       "gravadas": slot_gravada[sp].most_common(15),
                       "encant": {str(k): v for k, v in sorted(slot_enc[sp].items())},
                       "superacao": {str(k): v for k, v in sorted(slot_exc[sp].items())},
                       "graus": dict(slot_grau[sp])} for sp in slot_n},
        "cp": sorted(cps),
        "pets": pets.most_common(10), "pet_nivel": {str(k): v for k, v in sorted(pet_nv.items())},
        "asas": asas.most_common(10), "asa_encant": {str(k): v for k, v in sorted(asa_enc.items())},
        "titulos": [[k[0], k[1], k[2], k[3], v] for k, v in titulos.most_common(30)],
        "icones": {k: v for k, v in icone.items() if k and v},
        "gravadas_nivel": {k: {str(n): q for n, q in sorted(v.items())} for k, v in gravada_nv.items()},
        "conjuntos": conj.most_common(10),
        "daevanion": {b: sorted(v) for b, v in sorted(dv.items())}}
    print(nome, lidos, "fichas", flush=True)

json.dump(saida, open("dados/elite-%s.json" % saida["data"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(exemplo, open("analise/ficha-exemplo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
