"""Scale the Saturn stage maps to 288 by 208 and add the guests they lack.

maps    ST00-Saturn.png ... ST07-Saturn.png, 640 by 384, from saturn_stages.py
stills  i-NNN.png, 352 by 224 Saturn battle captures (camera at 144, 144)
crops   T87 comparison crops with the sprites of ski, beach and mansion
guests  ST02.png and ST03.png, 352 by 224 captures from issue 131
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


def full(s, hidden=None):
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

    if s == 2:
        add_igloo(M)
    if s == 3:
        hidden[:] = add_beach(M)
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
        # The long-haired diner, down to the treasure chest.
        near = np.abs(a - b).sum(2)[122:157, 150:201] < 24
        V[122:157, 150:201][near] = a[122:157, 150:201][near]
    if s == 1:
        a, b = (still(13), still(19))
        da = np.abs(a - V).sum(2) > 60
        take(da, a, (119, 135, 147, 183))
    return M


def guest_still(s):
    path = ROOT / f"guests/ST0{s}.png"
    return np.array(Image.open(path).convert("RGB")).astype(int)


def add_igloo(M):
    """Two diners from the T36 capture; its igloo layer sits at (173, 144)."""
    a = guest_still(2)
    V = M[144:368, 173:525]
    m = np.zeros(V.shape[:2], bool)
    m[132:172, 274:332] = np.abs(a - V).sum(2)[132:172, 274:332] > 45
    m = binary_fill_holes(big(m, 40))
    V[m] = a[m]


def add_beach(M):
    """Elephant head, clouds and guests from the T39 capture at (232, 144).

    Returns the map pixels that Ken hides, for the elephant sprite.
    """
    a = guest_still(3)
    V = M[144:368, 232:584]
    y, x = np.mgrid[:224, :352]
    ken = (x >= 182) & (x < 240) & (y >= 126)
    m = (x >= 176) & (y >= 53) & (y < np.where(x < 254, 164, 181)) & ~ken
    # Chun-Li's name and gem touch the first rows; the climber is in the map.
    m &= ~((x >= 244) & (x < 330) & (y < 66))
    m &= ~((x < 261) & (y >= 162) & (a[..., 0] - a[..., 2] > 60))
    d = np.abs(a - V).sum(2) > 40
    guest = np.zeros_like(d)
    guest[120:183, 129:168] = d[120:183, 129:168]
    m |= big(guest, 40)
    # Fade the clouds in below the score bar instead of cutting them there.
    pale = (a[..., 2] - a[..., 0] > 18) & (a[..., 2] >= a[..., 1])
    rise = np.where(pale & (y < 76), (y - 52) / 24, 1).clip(0, 1)[..., None]
    V[m] = (V * (1 - rise) + a * rise)[m]
    # The disc repeats its last column beyond the capture: mirror the clouds,
    # and above them let the last columns fade into the sky.
    M[258:296, 584:640] = M[258:296, 528:584][:, ::-1]
    edge = M[190:258, 578:584].mean(1)[:, None]
    top = M[190, 600][None, None]
    fall = np.linspace(0, 1, 56)[None, :, None] ** 0.7
    low = (np.arange(68) / 67)[:, None, None] ** 2
    fall = fall * (1 - low)
    M[190:258, 584:640] = edge * (1 - fall) + top * fall
    hidden = np.zeros(M.shape[:2], bool)
    hidden[144:368, 232:584] = (x >= 180) & (x < 243) & (y >= 124)
    hidden[144 + 164 : 144 + 190, 232 + 176 : 232 + 256] = True
    return hidden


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
    hidden = np.zeros((384, 640), bool)
    im = np.array(
        Image.fromarray(full(s, hidden).astype("u1"))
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
        gap = np.array(Image.fromarray(hidden).resize((288, 208), 0))
        gap = gap[130:180, 208:236]
        stamp(im, h[..., :3], (h[..., 3] > 110) & gap, 208, 130)
    if s == 4:
        # The chest hides the diner's legs: take them from the T105 picture.
        w = np.array(
            Image.fromarray(ws(4).astype("u1")).filter(ImageFilter.MedianFilter(3))
        )
        y, x = np.mgrid[161:178, 144:162]
        m = (x < 162 - (y > 167)) & ~((y > 175) & (x > 160))
        stamp(im, w[161:178, 144:162].astype(int), m, 136, 161)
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
