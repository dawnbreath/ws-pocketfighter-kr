"""Fit a 288x208 picture to K shared 4bpp tiles and 8 palette rows (4x15 + 4x11 colours).

Alternates palette choice, tile sharing (with flips) and colours. The error is
OKLab distance per dot, raised at cell borders, plus the mean of each quarter
of a cell so that shared tiles do not leave flat blocks. chroma weighs hue.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np


def lab(rgb, chroma=1.0):
    c = np.asarray(rgb, float) / 255
    l = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = l @ np.array(
        [
            [0.4122214708, 0.2119034982, 0.0883024619],
            [0.5363325363, 0.6806995451, 0.2817188376],
            [0.0514459929, 0.1073969566, 0.6299787005],
        ]
    )
    return (
        np.cbrt(m)
        @ np.array(
            [
                [0.2104542553, 1.9779984951, 0.0259040371],
                [0.793617785, -2.428592205, 0.7827717662],
                [-0.0040720468, 0.4505937099, -0.808675766],
            ]
        )
        * [100, 100 * chroma, 100 * chroma]
    )


ALL = np.stack(np.meshgrid(*[np.arange(16)] * 3, indexing="ij"), -1).reshape(-1, 3)
FL = np.arange(64).reshape(8, 8)
# dot order for none, left-right, top-bottom and both
FLIP = np.stack([FL, FL[:, ::-1], FL[::-1], FL[::-1, ::-1]]).reshape(4, 64)
EDGE = np.where(
    (np.arange(64) % 8 % 7 == 0) | (np.arange(64) // 8 % 7 == 0), 1.5, 0.75
).astype("f4")
QD = (np.arange(64) // 8 > 3) * 2 + (np.arange(64) % 8 > 3)
QM = np.eye(4, dtype="f4")[QD] / 16
# rows 4-7 leave their first five entries to the HUD
START = np.array([1, 1, 1, 1, 5, 5, 5, 5])


def snap(x, ALLB):
    return ((x[:, None] - ALLB[None]) ** 2).sum(-1).argmin(1)


def kmeans(x, w, k, rng, it=12, init=None):
    if init is None:
        c = [x[rng.integers(len(x))]]
        d = ((x - c[0]) ** 2).sum(1)
        for _ in range(k - 1):
            p = d * w + 1e-09
            c.append(x[rng.choice(len(x), p=p / p.sum())])
            d = np.minimum(d, ((x - c[-1]) ** 2).sum(1))
        c = np.array(c)
    else:
        c = init.copy()
    for _ in range(it):
        a = ((x[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        s = np.bincount(a, w, k)
        for j in range(3):
            c[:, j] = np.where(
                s > 0, np.bincount(a, w * x[:, j], k) / np.maximum(s, 1e-09), c[:, j]
            )
    return c


class Fit:

    def __init__(s, rgb, W, K, seed=0, lam=1.5, chroma=1.0, log=None):
        s.C = lab(ALL * 17, chroma).astype("f4")
        H, V = (rgb.shape[1] // 8, rgb.shape[0] // 8)
        s.H, s.V, s.K, s.lam = (H, V, K, lam)
        s.rng = np.random.default_rng(seed)
        s.T = (
            lab(rgb, chroma)
            .reshape(V, 8, H, 8, 3)
            .transpose(0, 2, 1, 3, 4)
            .reshape(-1, 64, 3)
            .astype("f4")
        )
        s.W = W.reshape(-1).astype("f4")
        s.n = len(s.T)
        s.M = s.T.mean(1)
        s.T4 = np.einsum("npc,pq->nqc", s.T, QM)
        s.log = log
        s.init()

    def setE(s):
        s.PL = s.C[s.P]
        d = ((s.T[:, None, :, None] - s.PL[None, :, None]) ** 2).sum(-1)
        for p in range(8):
            d[:, p, :, : START[p]] = 100000.0
        d *= EDGE[None, None, :, None]
        s.E = d

    def init(s):
        f = np.concatenate(
            [s.M, s.T.std(1) * 0.7, s.T.reshape(-1, 8, 8, 3)[:, :4].mean((1, 2)) * 0.5],
            1,
        )
        best = None
        for tr in range(3):
            c = kmeans(f, s.W, 8, s.rng, 20)
            a = ((f[:, None] - c[None]) ** 2).sum(-1).argmin(1)
            sp = np.array(
                [
                    (
                        s.T[a == p].reshape(-1, 3).std(0).sum() * (a == p).sum()
                        if (a == p).any()
                        else 0
                    )
                    for p in range(8)
                ]
            )
            r = np.argsort(np.argsort(-sp))
            a = r[a]
            P = np.zeros((8, 16), int)
            for it in range(12):
                for p in range(8):
                    x = s.T[a == p].reshape(-1, 3)
                    n = 16 - START[p]
                    if len(x) < n:
                        x = s.T[s.rng.integers(s.n, size=3)].reshape(-1, 3)
                        w = np.ones(len(x))
                    else:
                        w = np.repeat(s.W[a == p], 64)
                    if len(x) > 6000:
                        i = s.rng.choice(len(x), 6000, replace=False)
                        x, w = (x[i], w[i])
                    P[p, START[p] :] = np.sort(snap(kmeans(x, w, n, s.rng, 6), s.C))
                s.P = P
                s.setE()
                e = s.E.min(3).sum(2)
                a = e.argmin(1)
                tot = (e.min(1) * s.W).sum()
            if best is None or tot < best[0]:
                best = (tot, P.copy())
        s.P = best[1]
        s.setE()
        s.Q = s.own()

    def own(s):
        e = s.E.min(3).sum(2)
        p = e.argmin(1)
        return s.E[np.arange(s.n), p].argmin(2)

    def cost(s, Q):
        """(patterns, cells) -> best cost and (flip,palette)"""
        K = len(Q)
        best = np.full((K, s.n), 1e18, "f4")
        arg = np.zeros((K, s.n), "i2")
        O = np.zeros((K, 64, 16), "f4")
        O[np.arange(K)[:, None], np.arange(64), Q] = 1
        X = s.PL[:, Q]
        for f in range(4):
            G = O[:, FLIP[f]].reshape(K, -1)
            x4 = np.einsum("akpc,pq->akqc", X[:, :, FLIP[f]], QM).reshape(8, K, 12)
            t4 = s.T4.reshape(s.n, 12)
            tt = (t4**2).sum(1)
            for p in range(8):
                c = (
                    G @ s.E[:, p].reshape(s.n, -1).T
                    + ((x4[p] ** 2).sum(1)[:, None] + tt[None] - 2 * x4[p] @ t4.T)
                    * 16
                    * s.lam
                )
                m = c < best
                best[m] = c[m]
                arg[m] = f * 8 + p
        return (best * s.W, arg)

    def reduce(s, D, K):
        live = np.ones(len(D), bool)
        INF = np.float32(1e18)
        D = D.copy()
        idx = np.arange(s.n)
        while live.sum() > K:
            b = D.argmin(0)
            v = D[b, idx].copy()
            D[b, idx] = INF
            sec = D.min(0)
            D[b, idx] = v
            loss = np.bincount(b, sec - v, len(D))
            loss[~live] = 1e30
            n = max(1, int((live.sum() - K) // 25))
            for j in np.argsort(loss)[:n]:
                live[j] = False
                D[j] = INF
        return np.nonzero(live)[0]

    def assign(s):
        D, A = s.cost(s.Q)
        s.q = D.argmin(0)
        i = np.arange(s.n)
        s.err = D[s.q, i]
        a = A[s.q, i]
        s.f, s.p = (a // 8, a % 8)
        return s.err.sum()

    def upd_pattern(s):
        O = np.zeros((len(s.Q), 64, 16), "f8")
        for c in range(s.n):
            e = s.E[c, s.p[c]] * s.W[c]
            O[s.q[c]] += e[FLIP[s.f[c]]]
        u = np.bincount(s.q, minlength=len(s.Q)) > 0
        s.Q[u] = O[u].argmin(2)

    def upd_pal(s):
        sm = np.zeros((8, 16, 3))
        sw = np.zeros((8, 16))
        for c in range(s.n):
            ix = s.Q[s.q[c]][FLIP[s.f[c]]]
            np.add.at(sm[s.p[c]], ix, s.T[c] * s.W[c])
            np.add.at(sw[s.p[c]], ix, s.W[c])
        for p in range(8):
            g = sw[p] > 0
            if g.any():
                s.P[p, g] = snap(sm[p, g] / sw[p, g, None], s.C)
            free = [j for j in range(START[p], 16) if not g[j]]
            cs = np.nonzero(s.p == p)[0]
            if free and len(cs):
                x = s.T[cs].reshape(-1, 3)
                d = ((x[:, None] - s.C[s.P[p]][None, START[p] :]) ** 2).sum(-1).min(1)
                for j in free:
                    k = d.argmax()
                    s.P[p, j] = snap(x[k : k + 1], s.C)[0]
                    d = np.minimum(d, ((x - s.C[s.P[p, j]]) ** 2).sum(1))
        s.setE()

    def run(s, rounds=6, inner=5):
        best = None
        for r in range(rounds):
            C = np.unique(np.concatenate([s.Q, s.own()]) if r else s.Q, axis=0)
            D, _ = s.cost(C)
            s.Q = C[s.reduce(D, s.K)]
            for i in range(inner):
                e = s.assign()
                s.upd_pattern()
                s.assign()
                s.upd_pal()
            e = s.assign()
            if s.log:
                print(s.log, r, round(e / 1000), flush=True)
            if best is None or e < best[0]:
                best = (e, s.P.copy(), s.Q.copy(), s.q.copy(), s.f.copy(), s.p.copy())
        e, s.P, s.Q, s.q, s.f, s.p = best
        s.setE()
        return e

    def render(s):
        out = np.zeros((s.n, 64, 3), "u1")
        for c in range(s.n):
            out[c] = ALL[s.P[s.p[c]][s.Q[s.q[c]][FLIP[s.f[c]]]]] * 17
        return (
            out.reshape(s.V, s.H, 8, 8, 3)
            .transpose(0, 2, 1, 3, 4)
            .reshape(s.V * 8, s.H * 8, 3)
        )


def weights(rows=26, cols=36):
    w = np.ones((rows, cols))
    w[:8] = 0.35
    w[8:11] = 0.65
    w[24:] = 0.7
    return w
