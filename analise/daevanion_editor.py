"""Monta site/daevanion-editor.json para o Editor de Build do site.

- cl: tabuleiros de cada classe (mesmo formato compacto do Otimizador de Daevanion), de site/daevanion/<classe>.json
- gw: GS de cada nó por grau [_, Comum, Raro, Lendário, Único], medido em analise/daevanion-gs.json
- resto: [classe, GS das peças, resto do GS sem Estigmas e sem Daevanion] de cada ficha medida
Uso: python3 analise/daevanion_editor.py
"""
import datetime, json
import numpy as np
G = {'None': 0, 'Common': 1, 'Rare': 2, 'Legend': 3, 'Unique': 4}
T = {'Start': 0, 'Stat': 1, 'SkillLevel': 2}
cl = {}
for c in list(range(2, 10)) + [12]:
    d = json.load(open('site/daevanion/%d.json' % c, encoding='utf-8'))
    K, E, B = [], [], []
    for t in d['tabuleiros']:
        nos = []
        for n in t['nos']:
            if n['tipo'] == 'None':
                continue
            key = n['efeito'][0].rsplit(' +', 1)[0] if n['tipo'] == 'SkillLevel' else ('' if n['tipo'] == 'Start' else n['nome'])
            if key not in K:
                K.append(key)
            ef = '|'.join(n['efeito'])
            if ef not in E:
                E.append(ef)
            nos.append([n['l'], n['c'], G[n['grau']], T[n['tipo']], K.index(key), E.index(ef)])
        B.append([t['id'], t['nome'], nos])
    cl[str(c)] = {'k': K, 'e': E, 'b': B}
# GS por nó: o que explica é o tabuleiro (a raridade não), medido em duas amostras:
# analise/daevanion-gs.json (nós abertos de cada ficha) e analise/gs-skills.json (nós abertos por tabuleiro).
def ajusta(linhas):
    X = np.array([[a, b, 1] for a, b, y in linhas], float); y = np.array([y for a, b, y in linhas], float)
    w, *_ = np.linalg.lstsq(X, y, rcond=None); return w, (y - X @ w).std()
A = json.load(open('analise/daevanion-gs.json', encoding='utf-8'))['amostra']
L1 = [(sum(len(a['tab'].get(p, [])) for p in '1234'), sum(len(a['tab'].get(p, [])) for p in '56'), a['il'] - a['pc'] - a['est']) for a in A]
B = [b for b in json.load(open('analise/gs-skills.json', encoding='utf-8'))['amostra'] if b['pc']]
est = lambda b: sum(k[2] for k in b['sk'] if k[1] == 'Dp' and k[3])
L2 = [(sum(n for i, n in b['dv'] if i % 10 <= 4), sum(n for i, n in b['dv'] if i % 10 >= 5), b['il'] - b['pc'] - est(b)) for b in B]
w1, d1 = ajusta(L1); w2, d2 = ajusta(L2)
gb = [round(float((w1[0] * len(L1) + w2[0] * len(L2)) / (len(L1) + len(L2))), 2), round(float((w1[1] * len(L1) + w2[1] * len(L2)) / (len(L1) + len(L2))), 2)]
print('amostra 1', w1.round(2), round(d1, 1), '| amostra 2', w2.round(2), round(d2, 1), '| usado', gb)
resto = sorted([[b['c'], b['pc'], int(round(y - gb[0] * a1 - gb[1] * a2))] for b, (a1, a2, y) in zip(B, L2)], key=lambda r: r[1])
out = {'atualizado': datetime.date.today().isoformat(), 'fonte': 'ficha oficial (aion2.plaync.com)', 'gb': gb, 'resto': resto, 'cl': cl}
json.dump(out, open('site/daevanion-editor.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('ok', len(json.dumps(out)) // 1024, 'KB')
