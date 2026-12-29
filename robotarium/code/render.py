"""Side-by-side film from recorded positions (needs ffmpeg).

    python code/render.py chain8 4 media/chain8_side_by_side.mp4 --crf 31

Everything on screen (links, news, counters) is recomputed from the positions; the timetable is not used."""

import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import numpy as np
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from express_wave_robotarium import World, evaluate, RANGE

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('scenario', choices=['chain8', 'fig9'])
p.add_argument('draw', type=int, help='seed of the team in the study')
p.add_argument('out', help='file to write')
p.add_argument('--speed', type=float, default=10, help='seconds of simulated time per second of film')
p.add_argument('--until', type=float, default=1e9, help='seconds of simulated time')
p.add_argument('--crf', type=int, default=21, help='ffmpeg quality: a larger number makes a smaller file')
p.add_argument('--runs', default=os.path.join(HERE, '..', 'runs'), help='folder of the positions files')
a = p.parse_args()
sc, seed, out, speed, T0, T1 = a.scenario, a.draw, a.out, a.speed, 0.0, a.until
INK, MUT, LINE = '#191919', '#666666', '#e4e4e4'
EAST, WEST = '#6a4ce2', '#f2a600'
lab = 'waves_calm'
slow = 'slowed_waves_calm_by_mean'
MC = {'max': '#00a07f', slow: '#e2601c', lab: '#2370cd'}
NAME = {'max': 'Max-consensus', slow: 'Slowed max-consensus', lab: 'Express waves, calm setting'}
NOTE = {
    'max': 'as published',
    slow: 'at least as fresh as the waves; best phases given',
    lab: 'planned centrally',
}
SHORT = {'max': 'max', slow: 'slowed max', lab: 'waves'}
W = World(sc)
n = W.n
far = n - 1 if sc == 'chain8' else 2
nb = [[] for _ in range(n)]
for g, h in W.edges:
    nb[g].append(h)
    nb[h].append(g)


def dist(s):
    d = {s: 0}
    q = [s]
    for x in q:
        for y in nb[x]:
            if y not in d:
                d[y] = d[x] + 1
                q.append(y)
    return d


src = (0, far)
hop = [dist(s) for s in src]
H = {}
for m in MC:
    info = json.load(open(os.path.join(a.runs, '%s_%s_%d_0.json' % (sc, m, seed))))
    z = np.load(os.path.join(a.runs, info['positions']))
    X = z['poses'].astype(float)
    dt = float(z['dt'])
    A, s = evaluate(W, z['pref'], X, dt)
    K = X.shape[2]
    pref = z['pref']
    I = np.zeros((2, n))
    carry = np.zeros((2, n, K), bool)
    E = [s['pairs'].index(tuple(sorted(e))) for e in W.edges]
    on = s['on'][E]
    for k in range(K):
        for q in range(2):
            I[q, src[q]] = k * dt
        for r in range(2):
            for e in np.flatnonzero(on[:, k]):
                g, h = W.edges[e]
                I[:, g] = I[:, h] = np.maximum(I[:, g], I[:, h])
        for q in range(2):
            for i in range(n):
                carry[q, i, k] = i != src[q] and any(
                    hop[q][j] > hop[q][i] and I[q, j] < I[q, i] - 0.5 for j in nb[i]
                )
    H[m] = dict(X=X, S=s['S'], D=60 * s['dev'], on=on, carry=carry, A=A)
print({m: (round(h['A']['stale_mean'], 1), round(60 * h['A']['dev_mean'], 2)) for m, h in H.items()})
t = np.arange(K) * dt
plt.rcParams.update(
    {
        'font.family': 'DejaVu Sans',
        'text.color': INK,
        'axes.edgecolor': LINE,
        'axes.labelcolor': MUT,
        'xtick.color': MUT,
        'ytick.color': MUT,
    }
)
fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor='white')
fig.text(
    0.02,
    0.965,
    '%d robots, same start, same preferred lap rates' % n,
    fontsize=22,
    weight='bold',
    va='center',
)
fig.text(
    0.02,
    0.93,
    'Simulation in the official Robotarium simulator, no real robots.  Robots talk only within %.2f m.' % RANGE,
    fontsize=14,
    color=MUT,
    va='center',
)
clock = fig.text(0.98, 0.965, '', fontsize=20, ha='right', va='center')
for x, c, s in (
    (0.60, EAST, 'carrying news from robot 1'),
    (0.785, WEST, 'carrying news from robot %d' % (far + 1)),
):
    fig.text(x, 0.93, '\u25cf', color=c, fontsize=20, va='center', ha='center')
    fig.text(x + 0.01, 0.93, s, fontsize=14, va='center')
P = {}
order = ['max', slow, lab]
for c, m in enumerate(order):
    ax = fig.add_axes([0.012 + c * 0.329, 0.40, 0.318, 0.36])
    ax.set_xlim(-1.62, 1.62)
    ax.set_ylim(-1.02, 1.02)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.add_patch(plt.Rectangle((-1.6, -1), 3.2, 2, fc='#fafafa', ec='#c8c8c8', lw=1.2))
    for l in W.loops:
        ax.plot(*np.r_[l.xy[::20], l.xy[:1]].T, color='#d9d9d9', lw=2, zorder=1)
    x0 = 0.02 + c * 0.329
    fig.text(x0, 0.865, NAME[m], fontsize=20, weight='bold', va='center')
    fig.patches.append(plt.Rectangle((x0, 0.843), 0.07, 0.005, transform=fig.transFigure, color=MC[m]))
    fig.text(x0 + 0.075, 0.845, NOTE[m], fontsize=11, color=MUT, va='center')
    q = {}
    fig.text(x0, 0.795, 'oldest news in the team', fontsize=13, color=MUT, va='bottom')
    q['s'] = fig.text(x0, 0.762, '', fontsize=24, weight='bold', va='bottom')
    fig.text(x0 + 0.16, 0.795, 'off the preferred rates, summed', fontsize=13, color=MUT, va='bottom')
    q['d'] = fig.text(x0 + 0.16, 0.762, '', fontsize=24, weight='bold', va='bottom')
    q['trail'] = [
        LineCollection([], colors=c_, linewidths=lw, zorder=z_, alpha=0.85, capstyle='round')
        for c_, lw, z_ in ((EAST, 9, 2), (WEST, 4.5, 3))
    ]
    [ax.add_collection(a) for a in q['trail']]
    q['link'] = [ax.plot([], [], color='#0aac23', lw=5, zorder=4, solid_capstyle='round')[0] for _ in W.edges]
    q['ring'] = [
        [ax.add_patch(plt.Circle((0, 0), r, fill=False, ec=c_, lw=3.5, zorder=5)) for _ in range(n)]
        for c_, r in ((EAST, 0.078), (WEST, 0.103))
    ]
    q['body'] = [
        ax.add_patch(plt.Circle((0, 0), 0.057, fc='#3a3a3a', ec='white', lw=1, zorder=6)) for _ in range(n)
    ]
    q['id'] = [
        ax.text(
            0, 0, str(i + 1), color='white', fontsize=11, weight='bold', ha='center', va='center', zorder=8
        )
        for i in range(n)
    ]
    for i in range(n):
        cx, cy, _, _ = np.r_[W.loops[i].xy.min(0) / 2 + W.loops[i].xy.max(0) / 2, 0, 0]
        ax.text(cx, cy, '%.1f' % (60 * pref[i]), color=MUT, fontsize=11, ha='center', va='center', zorder=1)
    P[m] = q
fig.text(
    0.02, 0.385, 'Grey numbers inside loops: preferred laps per minute', fontsize=12, color=MUT, va='center'
)
ch = []
top = [
    1.12
    * np.percentile(
        np.r_[H['max']['S'], H[lab]['S'], H[slow]['S']], 100
    ),
    1.15 * max(np.percentile(h['D'], 99.5) for h in H.values()),
]
for c, (key, ttl) in enumerate(
    (
        ('S', 'Oldest news in the team (seconds)'),
        ('D', 'Total distance from preferred rates (laps per minute, summed over robots)'),
    )
):
    ax = fig.add_axes([0.04 + c * 0.49, 0.07, 0.40, 0.24])
    ax.set_xlim(0, t[-1])
    ax.set_ylim(0, top[c])
    ax.set_title(ttl, loc='left', fontsize=14, color=INK)
    ax.grid(axis='y', color=LINE, lw=0.8)
    [ax.spines[k].set_visible(False) for k in ('top', 'right', 'left')]
    ax.tick_params(length=0, labelsize=12)
    ax.set_xlabel('time (s)', fontsize=12)
    ax.set_axisbelow(True)
    ln = {}
    for m in order:
        ln[m] = (
            ax.plot([], [], color=MC[m], lw=2.2)[0],
            ax.text(0, 0, SHORT[m], fontsize=12, va='center'),
        )
    ch.append((ax, key, ln))
sm = {m: np.convolve(np.pad(h['D'], 15, 'edge'), np.ones(31) / 31, 'valid') for m, h in H.items()}


def spread(y, gap):
    o = np.argsort(y)
    y = np.array(y, float)
    for a, b in zip(o[:-1], o[1:]):
        y[b] = max(y[b], y[a] + gap)
    return y


def frame(k):
    clock.set_text('time %3d s   (played at %gx)' % (k * dt, speed))
    for m in order:
        h, q = H[m], P[m]
        X = h['X']
        kk = np.arange(max(0, k - int(4 / dt)), k + 1, 3)
        for w in range(2):
            seg = []
            for i in range(n):
                p = X[:2, i, kk].T
                g = h['carry'][w, i, kk]
                seg += [p[a : a + 2] for a in range(len(kk) - 1) if g[a] and g[a + 1]]
                r = q['ring'][w][i]
                r.center = X[0, i, k], X[1, i, k]
                r.set_visible(bool(h['carry'][w, i, k]))
            q['trail'][w].set_segments(seg)
        for i in range(n):
            q['body'][i].center = X[0, i, k], X[1, i, k]
            q['id'][i].set_position(X[:2, i, k])
        for l, (a, b), g in zip(q['link'], W.edges, h['on'][:, k]):
            l.set_data((X[0, [a, b], k], X[1, [a, b], k]) if g else ([], []))
        q['s'].set_text('%.0f s' % h['S'][k])
        q['d'].set_text('%.1f laps/min' % sm[m][k])
    for ax, key, ln in ch:
        Y = {m: (H[m]['S'] if key == 'S' else sm[m]) for m in order}
        yl = ax.get_ylim()[1]
        ys = spread([min(Y[m][k], 0.97 * yl) for m in order], 0.075 * yl)
        for m, y in zip(order, ys):
            ln[m][1].set_text(
                SHORT[m] + (' (off the scale)' if Y[m][k] > yl else '')
            )
            ln[m][0].set_data(t[: k + 1 : 8], Y[m][: k + 1 : 8])
            ln[m][1].set_position((t[k] + 0.012 * t[-1], y))


fps = 30
ks = np.arange(int(T0 / dt), min(K, int(T1 / dt)), speed / fps / dt).astype(int)
pr = subprocess.Popen(
    [
        'ffmpeg',
        '-y',
        '-loglevel',
        'error',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'rgba',
        '-s',
        '1920x1080',
        '-r',
        str(fps),
        '-i',
        '-',
        '-c:v',
        'libx264',
        '-threads',
        '1',
        '-crf',
        str(a.crf),
        '-preset',
        'medium',
        '-pix_fmt',
        'yuv420p',
        '-movflags',
        '+faststart',
        out,
    ],
    stdin=subprocess.PIPE,
)
for k in ks:
    frame(k)
    fig.canvas.draw()
    pr.stdin.write(bytes(fig.canvas.buffer_rgba()))
pr.stdin.close()
pr.wait()
print(out, len(ks), 'frames')
