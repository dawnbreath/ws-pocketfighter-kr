"""Scale the Saturn stage maps to 288 by 208 and add the guests they lack.

maps    ST00-Saturn.png ... ST07-Saturn.png, 640 by 384, from saturn_stages.py
stills  i-NNN.png, 352 by 224 Saturn battle captures (camera at 144, 144)
crops   T87 comparison crops with the sprites of ski, beach and mansion
native  n0.png and n2.png, the T105 maps: the barman and the lift passenger

All inputs and outputs derive from the game discs. Keep them out of git.
"""

import argparse
import numpy as np
from pathlib import Path
from PIL import Image, ImageFilter
from scipy.ndimage import binary_fill_holes, gaussian_filter, label

ROOT = Path()
sat = lambda s: np.array(
    Image.open(ROOT / f"maps/ST0{s}-Saturn.png").convert("RGB")
).astype(int)
still = lambda i: np.array(
    Image.open(ROOT / f"stills/i-{i:03d}.png").convert("RGB")
).astype(int)
ws = lambda s: np.array(Image.open(ROOT / f"native/n{s}.png").convert("RGB")).astype(
    int
)


def crop(n):
    i = np.array(
        Image.open(next((ROOT / "crops").glob(f"*crop-{n:02d}.png"))).convert("RGB")
    ).astype(int)
    i = i[:, : i.shape[1] // 3]
    g, k = label(i.sum(2) == 0)
    edge = set(g[0]) | set(g[-1]) | set(g[:, 0]) | set(g[:, -1])
    return (i, ~np.isin(g, [e for e in edge if e]))


def stamp(im, a, m, x, y):
    h, w = m.shape
    v = im[y : y + h, x : x + w]
    m = m[: v.shape[0], : v.shape[1]]
    v[m] = a[: v.shape[0], : v.shape[1]][m]


def big(m, minsize=30):
    g, n = label(m, np.ones((3, 3)))
    c = np.bincount(g.ravel())
    c[0] = 0
    return np.isin(g, np.nonzero(c >= minsize)[0])


def full(s):
    """native 640x384 picture with the actors the stills show"""
    M = sat(s)
    V = M[144:368, 144:496]

    def take(m, src, box, fill=True, minsize=60):
        x0, y0, x1, y1 = box
        k = np.zeros(m.shape, bool)
        k[y0:y1, x0:x1] = m[y0:y1, x0:x1]
        k = big(k, minsize)
        if fill:
            k = binary_fill_holes(k)
        V[k] = src[k]

    if s == 7:
        a = still(0)
        take(np.abs(a - V).sum(2) > 45, a, (288, 122, 317, 166))
    if s == 6:
        a = still(18)
        take(np.abs(a - [66, 66, 99]).sum(2) < 50, a, (130, 90, 182, 129))
    if s == 4:
        a, b = (still(7), still(30))
        d = (np.abs(a - b).sum(2) < 24) & (np.abs(a - V).sum(2) > 36)
        for bx in ((0, 100, 72, 155), (108, 122, 176, 157)):
            take(d, a, bx)
    if s == 1:
        a, b = (still(13), still(19))
        da = np.abs(a - V).sum(2) > 60
        take(da, a, (119, 135, 147, 183))
    return M


def sky(im):
    src = im.astype(float)
    blue = (src[..., 2] > 170) & (src[..., 2] - src[..., 0] > 25)
    y, x = np.mgrid[:208, :288]
    good = blue.copy()
    good[:45, :112] = 0
    good[:, :31] = 0
    good[125:] = 0
    num = np.stack(
        [gaussian_filter(src[..., c] * good, (16, 45)) for c in range(3)], -1
    )
    den = gaussian_filter(good.astype(float), (16, 45))[..., None]
    soft = num / np.maximum(den, 1e-300)
    edge = np.clip(
        np.maximum(
            (44 - y) / 14 * (x < 118) * np.clip((118 - x) / 16, 0, 1), (44 - x) / 16
        ),
        0,
        1,
    ) * np.clip((126 - y) / 8, 0, 1)
    edge = np.where(blue, edge, 0)[..., None]
    return np.rint(src * (1 - edge) + soft * edge).astype(int)


def target(s):
    im = np.array(
        Image.fromarray(full(s).astype("u1"))
        .resize((288, 208), Image.LANCZOS)
        .filter(ImageFilter.UnsharpMask(0.7, 45, 0))
    ).astype(int)
    if s == 7:
        for n, x, y in (
            (145, 249, 139),
            (147, 71, 146),
            (148, 95, 148),
            (149, 136, 148),
            (150, 116, 153),
            (151, 158, 146),
        ):
            a, m = crop(n)
            stamp(im, a, m, x, y)
    if s == 2:
        im = sky(im)
        for n, x, y in ((56, 154, 161), (57, 169, 166)):
            a, m = crop(n)
            stamp(im, a, m, x, y)
        w = ws(2)[53:72, 119:136]
        stamp(im, w, binary_fill_holes(big(w[..., 0] > w[..., 2] * 0.8, 12)), 119, 53)
    if s == 3:
        a, m = crop(73)
        h = Image.fromarray(np.dstack([a, m * 255]).astype("u1")).resize(
            (28, 50), Image.LANCZOS
        )
        h = np.array(h).astype(int)
        stamp(im, h[..., :3], h[..., 3] > 110, 208, 130)
    if s == 0:
        w = ws(0)[143:160, 139:160]
        stamp(im, w, binary_fill_holes(big(w.max(2) > 125, 12)), 141, 141)
    return im.clip(0, 255).astype("u1")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    ROOT = a.inputs
    a.output.mkdir(parents=True, exist_ok=True)
    for s in range(8):
        Image.fromarray(target(s)).save(a.output / f"t_{s}.png")
