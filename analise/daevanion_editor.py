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
for c in range(2, 10):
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
A = json.load(open('analise/daevanion-gs.json', encoding='utf-8'))['amostra']
X, y = [], []
for a in A:
    cnt = [0, 0, 0, 0]
    for pos, L in a['tab'].items():
        for r, c, g, t in L:
            if t != 'Start' and g in G and G[g]:
                cnt[G[g] - 1] += 1
    X.append(cnt + [1]); y.append(a['il'] - a['pc'] - a['est'])
X, y = np.array(X, float), np.array(y, float)
w, *_ = np.linalg.lstsq(X, y, rcond=None)
res = y - X[:, :4] @ w[:4]
print('GS por grau (Comum, Raro, Lendário, Único):', w[:4].round(3), 'constante', round(w[4], 1), 'desvio', round(float((y - X @ w).std()), 1), 'n', len(y))
out = {'atualizado': datetime.date.today().isoformat(), 'fonte': 'ficha oficial (aion2.plaync.com)', 'gw': [0] + [round(float(v), 2) for v in w[:4]],
       'resto': sorted([[a['c'], a['pc'], int(round(r))] for a, r in zip(A, res)], key=lambda r: r[1]), 'cl': cl}
json.dump(out, open('site/daevanion-editor.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('ok', len(json.dumps(out)) // 1024, 'KB')
