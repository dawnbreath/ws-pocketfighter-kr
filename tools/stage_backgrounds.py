"""Build coloured static tiles from the cartridge's eight battle descriptors.

Only the stage loader writes tile bank 1. Resolve the two camera-dependent
source sets before packing coloured tiles for the handheld world map.
"""

import json
import os
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from paths import ROOT
from saturn_stages import reference_image, stage_actors, stage_files

DESCRIPTORS = 0x148C50
STAGE_BANK = 0x0E
BLOCK = 0x4000
FIRST_TILE = 64
MARGIN_BANK = 0x0B0000
MARGIN_STRIDE = 0x800
MARGIN_OVERLAP = 20
MARGIN_SIZE = 32 * 32
MARGIN_TAG = b"PF89TILE"
EXTRA_TAG = b"PF90TILE"
EXTRA_BANK = 0xA0000
EXTRA_TILES = 3
PALETTE_BYTES = 16 * 128
TILE_DATA = PALETTE_BYTES + 4
MAX_STAGE_TILES = min(512 - FIRST_TILE, (BLOCK - TILE_DATA) // 32)
MATERIALS = Path(ROOT) / "data/stages/saturn-materials.json"


def extra_colours(rom: bytes, stage: int, light: int) -> bytes:
    """Four packed rows of eleven RGB444 words after the native rows."""
    tag = MARGIN_BANK + 8 * MARGIN_STRIDE
    if rom[tag : tag + len(EXTRA_TAG)] != EXTRA_TAG:
        return b""
    start = EXTRA_BANK + stage * 4096 + light * 256
    old = (STAGE_BANK << 16) + stage * BLOCK + light * 128
    if rom[start : start + 128] != rom[old : old + 128]:
        raise ValueError("inconsistent base colours in extended table")
    return rom[start + 128 : start + 216]


def margin_tiles(rom: bytes, stage: int) -> bytes:
    """Return the optional bank 1 prefix below tile 64."""
    tag = MARGIN_BANK + 8 * MARGIN_STRIDE
    version = rom[tag : tag + len(MARGIN_TAG)]
    if version not in (MARGIN_TAG, EXTRA_TAG):
        return b""
    start = MARGIN_BANK + stage * MARGIN_STRIDE
    end = start + MARGIN_SIZE + (EXTRA_TILES * 32 if version == EXTRA_TAG else 0)
    first = (STAGE_BANK << 16) + stage * BLOCK + TILE_DATA
    if rom[end : end + MARGIN_OVERLAP] != rom[first : first + MARGIN_OVERLAP]:
        raise ValueError("margin DMA overlap differs from tile 64")
    return rom[start:end]


def word(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def rgb444(value: str) -> list[int]:
    return [int(c, 16) for c in value]


def material_map(spec: dict, tones: np.ndarray) -> tuple[list[str], np.ndarray]:
    names = list(spec["materials"])
    im = Image.new("L", (tones.shape[1], tones.shape[0]), names.index(spec["base"]))
    draw = ImageDraw.Draw(im)
    for name, polygon in spec["regions"]:
        draw.polygon(
            [(round(x * 8), round(y * 8)) for x, y in polygon], names.index(name)
        )
    classes = np.asarray(im).copy()
    # Snap a guide that just crosses a flat pixel cluster to its actual outline.
    seen = np.zeros_like(tones, dtype=bool)
    height, width = tones.shape
    for y, x in np.ndindex(tones.shape):
        if seen[y, x]:
            continue
        value = tones[y, x]
        points = [(y, x)]
        seen[y, x] = True
        for py, px in points:
            for ny, nx in ((py - 1, px), (py + 1, px), (py, px - 1), (py, px + 1)):
                if (
                    0 <= ny < height
                    and 0 <= nx < width
                    and not seen[ny, nx]
                    and tones[ny, nx] == value
                ):
                    seen[ny, nx] = True
                    points.append((ny, nx))
        iy, ix = np.asarray(points).T
        counts = np.bincount(classes[iy, ix])
        if counts.max() >= len(points) * 0.65:
            classes[iy, ix] = counts.argmax()
    return names, classes


def encode_tile(indices: np.ndarray) -> bytes:
    bitplanes = indices[:, None, :] >> np.arange(4)[None, :, None] & 1
    return np.packbits(bitplanes, axis=2).tobytes()


def registered_colours(
    reference: Image.Image, landmarks: list, tones: np.ndarray, fallback: np.ndarray
) -> np.ndarray:
    """Transfer local colour and illumination while retaining native WS edges."""
    height, width = tones.shape
    y, x = np.mgrid[:height, :width]
    marks = np.array(landmarks, dtype=float) * 8
    # Nearby named landmarks carry most of the displacement. Clamp the weight
    # at half a tile to keep the transform smooth at a control point.
    delta = np.stack((x, y), axis=-1)[..., None, :] - marks[:, :2]
    weights = 1 / (np.sum(delta**2, axis=-1) + 16) ** 1.5
    shift = (weights @ (marks[:, 2:] - marks[:, :2])) / weights.sum(axis=-1)[..., None]
    sx = np.clip(
        np.rint((x + shift[..., 0]) * reference.width / width).astype(int),
        0,
        reference.width - 1,
    )
    sy = np.clip(
        np.rint((y + shift[..., 1]) * reference.height / height).astype(int),
        0,
        reference.height - 1,
    )
    ref = np.asarray(reference)[sy, sx]
    # Where parallax leaves no source pixel, extend the nearest true background
    # colour in the same scanline. Entirely empty scanlines use the art guide.
    target = fallback.copy()
    for row in range(height):
        good = np.flatnonzero(ref[row, :, 3])
        if len(good):
            for channel in range(3):
                target[row, :, channel] = np.interp(
                    x[row], good, ref[row, good, channel]
                )
    source = np.asarray(
        Image.fromarray(target).filter(ImageFilter.GaussianBlur(2.8)), dtype=float
    )
    mono = np.uint8(tones * 36)
    local = np.asarray(
        Image.fromarray(mono).filter(ImageFilter.GaussianBlur(3.4)), dtype=float
    )
    contrast = mono.astype(float) - local
    # Remove Saturn raster detail at the portable pixel scale. WS strokes and
    # silhouette boundaries supply the high-frequency luminance information.
    rgb = source + contrast[..., None] * 0.93
    return np.clip(np.rint(rgb / 17), 0, 15).astype("u1")


def actor_sample(figure: dict, frames: dict[int, Image.Image]) -> Image.Image:
    """Select one pose or component from a decoded Saturn stage layout."""
    image = frames[figure["frame"]]
    if "crop" in figure:
        x, y, right, bottom = figure["crop"]
        if not (0 <= x < right <= image.width and 0 <= y < bottom <= image.height):
            raise ValueError(f"invalid actor crop for {figure['name']}")
        image = image.crop((x, y, right, bottom))
    if figure.get("flip_x"):
        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return image


def registered_sample(reference, frames, figure, width, height):
    """Sample a Saturn registration on the WS pixel grid before colour fitting."""
    x, y, right, bottom = figure["ws"]
    is_prop = "detail" in figure
    if "frame" in figure:
        source = actor_sample(figure, frames)
    else:
        box = [
            v * scale
            for v, scale in zip(
                figure["detail"] if is_prop else figure["background"],
                (reference.width / width, reference.height / height) * 2,
            )
        ]
        source = reference.crop(tuple(round(v) for v in box))
        if "pad_bottom" in figure:
            source = ImageOps.expand(source, (0, 0, 0, figure["pad_bottom"]), fill=0)
    size = (right - x, bottom - y)
    filter_mode = Image.Resampling.BOX if is_prop else Image.Resampling.NEAREST
    return source.resize(size, filter_mode)


def spectator_colours(
    reference: Image.Image,
    frames: dict[int, Image.Image],
    figures: list[dict],
    tones: np.ndarray,
    target: np.ndarray,
) -> tuple[np.ndarray, dict[tuple[int, int], list[int]]]:
    """Register scenery details first, then paint the guests in front of them."""
    height, width = tones.shape
    # Preserve the handheld's linework inside each local colour sample.
    mono = Image.fromarray((tones * 36).astype("u1"))
    detail = np.asarray(mono, dtype=float) - np.asarray(
        mono.filter(ImageFilter.GaussianBlur(1.25))
    )
    importance = np.ones(tones.shape, dtype="u1")
    fixed = {}
    for figure in figures:
        x, y, right, bottom = figure["ws"]
        if not (0 <= x < right <= width and 0 <= y < bottom <= height):
            raise ValueError(f"invalid WS bounds for {figure['name']}")
        is_prop = "detail" in figure
        sample = np.asarray(
            registered_sample(reference, frames, figure, width, height), dtype=float
        )
        weights = importance[y:bottom, x:right]
        weights[sample[..., 3] > 0] = 4 if is_prop else 12
        if "swatches" in figure:
            row = figure["row"]
            for slot, colour in enumerate(figure["swatches"], 5):
                fixed[row, slot] = rgb444(colour)
            weights[sample[..., 3] > 0] = 40
        alpha = sample[..., 3:] / 255
        rgb = sample[..., :3] + 0.38 * detail[y:bottom, x:right, None]
        if is_prop:
            # Keep small WS strokes. Reduce the Saturn luminance edges that would
            # otherwise draw the same outline again a pixel or two away.
            light = Image.fromarray(sample[..., :3].astype("u1")).convert("L")
            relief = np.asarray(light, dtype=float) - np.asarray(
                light.filter(ImageFilter.GaussianBlur(1.25))
            )
            contrast = 0.85 * detail[y:bottom, x:right] - 0.65 * relief
            rgb = sample[..., :3] + figure.get("relief_scale", 1.0) * contrast[..., None]
            iy, ix = np.indices((bottom - y, right - x))
            edge = np.minimum.reduce(
                [iy + 1, bottom - y - iy, ix + 1, right - x - ix]
            )
            alpha *= np.minimum(edge / 3, 1)[..., None]
        if "frame" in figure:
            # The ports redraw moving guests in different poses. Transfer their
            # colours while keeping the WS drawing's own light/dark structure.
            light = sample[..., :3] @ [0.299, 0.587, 0.114]
            native = tones[y:bottom, x:right].astype(float) * 36
            occupied = alpha[..., 0] > 0
            if occupied.any():
                shift = light[occupied].mean() - native[occupied].mean()
                native_weight = figure.get("native_weight", 0.8)
                rgb = sample[..., :3] + native_weight * (native + shift - light)[..., None]
        if "background" in figure and "swatches" in figure:
            # Retain identifying colours in the sampled guest even when nearby
            # scenery competes for the same per-tile palette.
            snapped = np.rint(sample[..., :3] / 17).astype("u1")
            for colour in figure["swatches"]:
                exact = (snapped == rgb444(colour)).all(axis=-1) & (alpha[..., 0] > 0)
                rgb[exact] = np.array(rgb444(colour)) * 17
                weights[exact] = 180
        old = target[y:bottom, x:right]
        old[:] = np.rint(np.clip(rgb / 17, 0, 15) * alpha + old * (1 - alpha))
        for colour, line, start, end in figure.get("accents", ()):
            if not (
                0 <= line < bottom - y
                and 0 <= start < end <= right - x
                and colour in figure["swatches"]
            ):
                raise ValueError(f"invalid colour accent for {figure['name']}")
            old[line, start:end] = rgb444(colour)
            weights[line, start:end] = 160
    return importance, fixed


def fit_palettes(
    target: np.ndarray,
    primary: np.ndarray,
    initial: np.ndarray,
    weights: np.ndarray | None = None,
    fixed: dict | None = None,
) -> np.ndarray:
    """Quantize reference colours by tile, respecting the per-cell palette latch."""
    tiles = target.reshape(-1, 8, 8, 3)
    groups = initial.ravel()
    palettes = []
    for bank, row in enumerate(primary):
        sample = tiles[groups == bank]
        if not len(sample):
            sample = tiles
        strip = Image.fromarray((sample * 17).reshape(-1, 8, 3))
        seed = strip.quantize(colors=11, method=Image.Quantize.MEDIANCUT)
        colours = np.array(seed.getpalette()[:33]).reshape(-1, 3)
        colours = np.pad(colours, ((0, 11 - len(colours)), (0, 0)), mode="edge")
        palettes.append([*row[::-1], row[3], *np.rint(colours / 17).astype(int)])
    palettes = np.array(palettes)
    # Keep the four base shades and their opaque zero alias. Static tiles can
    # also use those colours; the other slots fit the stage and its spectators.
    rgb = np.indices((16, 16, 16)).reshape(3, -1).T
    keys = tiles.astype(int) @ [256, 16, 1]
    fixed = fixed or {}
    for (bank, slot), colour in fixed.items():
        palettes[bank, slot] = colour
    previous_loss = None
    for _ in range(32):
        distances = ((rgb[:, None, None] - palettes[None, :, 1:]) ** 2 * [2, 3, 1]).sum(
            axis=-1
        )
        cost = distances.min(axis=-1)
        tile_cost = (
            cost[keys] if weights is None else cost[keys] * weights[..., None]
        ).sum(axis=(1, 2))
        groups = tile_cost.argmin(axis=1)
        loss = tile_cost.min(axis=1).sum()
        if loss == previous_loss:
            break
        previous_loss = loss
        for bank in range(len(palettes)):
            mask = groups == bank
            counts = np.bincount(
                keys[mask].ravel(),
                weights=None if weights is None else weights[mask].ravel(),
                minlength=len(rgb),
            )
            assigned = distances[:, bank].argmin(axis=1) + 1
            residual = counts * cost[:, bank]
            for slot in range(5, 16):
                if (bank, slot) in fixed:
                    continue
                mass = counts * (assigned == slot)
                if mass.any():
                    palettes[bank, slot] = np.rint((mass @ rgb) / mass.sum())
                elif residual.any():
                    # Reuse a redundant slot for a frequently misrepresented colour.
                    worst = residual.argmax()
                    palettes[bank, slot] = rgb[worst]
                    residual[worst] = 0
    return palettes


def pack_static_cells(
    pending: dict,
    palettes: np.ndarray,
    mapped: np.ndarray,
    displayed_indices: np.ndarray,
    weights: np.ndarray | None = None,
) -> bytearray:
    """Select extra colour variants where they buy the greatest error reduction.

    Candidates compete only among instances of the same native tile. Flips
    are normalized first, so a capacity limit cannot substitute another drawing.
    """
    from heapq import heappush, heappop

    capacity = MAX_STAGE_TILES
    heap = []
    groups = []
    for rows in pending.values():
        targets = np.stack([r[3] for r in rows]).astype(int)
        variants = np.unique(np.stack([r[4] for r in rows]), axis=0)
        cost = np.zeros((len(variants), len(rows), 4), dtype="i4")
        importance = (
            1
            if weights is None
            else np.stack(
                [
                    weights[y, x][
                        :: -1 if flip & 0x8000 else 1, :: -1 if flip & 0x4000 else 1
                    ]
                    for y, x, flip, _, _ in rows
                ]
            )[:, None, :, :, None]
        )
        for i, pattern in enumerate(variants):
            colours = palettes[:, pattern]
            cost[i] = (
                ((colours[None] - targets[:, None]) ** 2) * [2, 3, 1] * importance
            ).sum(axis=(2, 3, 4))
        errors = cost.min(axis=2)
        first = int(errors.sum(axis=1).argmin())
        groups.append([rows, variants, cost, errors, [first], errors[first].copy()])

    def enqueue(group_index):
        rows, variants, cost, errors, chosen, best = groups[group_index]
        gain = np.maximum(best - errors, 0).sum(axis=1)
        i = int(gain.argmax())
        if gain[i]:
            heappush(heap, (-int(gain[i]), group_index, i))

    for g in range(len(groups)):
        enqueue(g)
    if len(groups) > capacity:
        raise ValueError("native static tile inventory exceeds bank 1")
    for _ in range(capacity - len(groups)):
        if not heap:
            break
        _, g, i = heappop(heap)
        group = groups[g]
        group[4].append(i)
        group[5] = np.minimum(group[5], group[3][i])
        enqueue(g)
    packed = bytearray()
    dictionary = {}
    for rows, variants, cost, _, chosen, _ in groups:
        for j, (y, x, flip, _, _) in enumerate(rows):
            best_variant, pal = np.unravel_index(
                cost[chosen, j].argmin(), (len(chosen), 4)
            )
            pattern = variants[chosen[best_variant]]
            key = encode_tile(pattern)
            if key not in dictionary:
                dictionary[key] = FIRST_TILE + len(dictionary)
                packed.extend(key)
            mapped[y, x] = 0x2000 | flip | int(pal) << 9 | dictionary[key]
            actual = pattern
            if flip & 0x8000:
                actual = actual[::-1]
            if flip & 0x4000:
                actual = actual[:, ::-1]
            displayed_indices[y, x] = actual
    return packed


def stage_pattern_sources(
    original: bytes, desc: bytes, entries: np.ndarray
) -> np.ndarray:
    """Resolve pattern slots shared by opposite edges of the 36-column world.

    The camera dispatch at 4000:8949 uses three descriptor transfers for
    each side. Only six columns at either edge reference streamed patterns.
    Two identical VRAM indices may therefore denote different ROM drawings.
    """
    ids = (entries & 511).astype(int)
    threshold = word(desc, 27)
    sources = np.where(ids < threshold, ids, -1)
    table = 0x140000 + word(desc, 35)
    x = np.arange(entries.shape[1])
    for slot in range(6):
        dest, source, count = struct.unpack_from("<3H", original, table + 6 * slot)
        if (dest | source | count) & 15:
            raise ValueError("unaligned stage pattern transfer")
        side = x < 6 if slot < 3 else x >= entries.shape[1] - 6
        selected = side & (ids >= dest // 16) & (ids < (dest + count) // 16)
        if np.any(sources[selected] >= 0):
            raise ValueError("overlapping stage pattern sources")
        sources[selected] = ids[selected] + (source - dest) // 16
    if np.any(sources < 0):
        raise ValueError("stage cell has no source on its side of the map")
    return sources


def refine_scenery(
    reference: Image.Image,
    tones: np.ndarray,
    insets: list[dict],
    protected: list[dict],
    mapped: np.ndarray,
    displayed: np.ndarray,
    palettes: np.ndarray,
    packed: bytearray,
    native_tiles: np.ndarray | None = None,
    frames: dict[int, Image.Image] | None = None,
    *, strict: bool = False,
) -> None:
    """Paint local details without changing colours outside their bounds."""
    height, width = mapped.shape
    palettes = palettes.astype(np.int16, copy=False)
    banks = (mapped >> 9) & 3
    original = palettes[banks[:, :, None, None], displayed]
    target = original.transpose(0, 2, 1, 3, 4).reshape(*tones.shape, 3).copy()
    frames = frames or {}
    fit_shared = all(r.get("fit_shared") for r in insets)
    has_actor = any("frame" in region for region in insets)
    if strict:
        # Assemble the whole stage before fitting so a shared pattern can
        # improve multiple registered details without sacrificing any user.
        coverage = np.zeros(tones.shape, dtype="u1")
        for region in insets:
            x, y, right, bottom = region["ws"]
            sample = np.asarray(registered_sample(reference, frames, region, width * 8, height * 8))
            valid = sample[..., 3] > 0
            omit = {region["name"]}
            # A backdrop cannot claim foreground pixels from its seed layer.
            if not region.get("refit_background"):
                omit.update(region.get("occludes", ()))
                omit.update(region.get("refit_over", ()))
            for other in protected:
                if other["name"] in omit:
                    continue
                a, b, c, d = other["ws"]
                if a < right and b < bottom and c > x and d > y:
                    valid[max(0, b-y):d-y, max(0, a-x):c-x] = False
            target[y:bottom, x:right][valid] = sample[valid, :3]
            coverage[y:bottom, x:right][valid] = 2
    else:
        coverage, _ = spectator_colours(reference, frames, insets, tones, target)
        for region in protected:
            x, y, right, bottom = region["ws"]
            locked = coverage[y:bottom, x:right]
            if has_actor and "frame" in region:
                sprite = actor_sample(region, frames).getchannel("A")
                opaque = sprite.resize((right - x, bottom - y), Image.Resampling.NEAREST)
                locked[np.asarray(opaque) > 0] = 0
            else:
                locked[:] = 0
    active = (coverage > 1).reshape(height, 8, width, 8).transpose(0, 2, 1, 3)
    target = target.reshape(height, 8, width, 8, 3).transpose(0, 2, 1, 3, 4)
    fit_patterns(mapped, displayed, palettes, packed, target, active,
                 strict=strict, fit_shared=fit_shared)

    if native_tiles is not None:
        reuse_native_variants(mapped, displayed, palettes, packed, native_tiles, target, active)
    # Final scenery can reuse holes left by the earlier variant selections.
    # Only actor passes can increase the existing upload size.
    if has_actor or fit_shared or strict:
        limit = MAX_STAGE_TILES if has_actor and not strict else len(packed) // 32
        split_shared_tiles(mapped, displayed, palettes, packed, target, active, limit,
                           strict=strict)
    if strict and all(r.get("refit_background") for r in insets):
        # Splitting may leave two users of a pattern. Check both banks together
        # against the finished map so even a single prior improvement is safe.
        fit_patterns(mapped, displayed, palettes, packed, target, active,
                     strict=True, pairs=True)


def fit_patterns(
    mapped: np.ndarray,
    displayed: np.ndarray,
    palettes: np.ndarray,
    packed: bytearray,
    target: np.ndarray,
    active: np.ndarray,
    *,
    strict: bool,
    fit_shared: bool = False,
    pairs: bool = False,
) -> None:
    """Fit opaque slots in pattern coordinates, respecting every occurrence."""
    banks = (mapped >> 9) & 3
    original = palettes[banks[:, :, None, None], displayed]
    ids = mapped & 511
    selected = np.unique(ids[active.any(axis=(2, 3))])
    if pairs:
        counts = np.bincount(ids.ravel(), minlength=512)
        selected = selected[counts[selected] == 2]
    for tile in selected:
        ys, xs = np.nonzero(ids == tile)
        # Put all users of a shared pattern in pattern-space coordinates.
        groups = [
            (
                y, x,
                slice(None, None, -1 if mapped[y, x] & 0x8000 else 1),
                slice(None, None, -1 if mapped[y, x] & 0x4000 else 1),
            )
            for y, x in zip(ys, xs)
        ]
        base = displayed[groups[0]].copy()
        goal = np.stack([target[g] for g in groups])
        before = np.stack([original[g] for g in groups])
        paint = np.stack([active[g] for g in groups])
        # Try one palette change at a time on painted instances. The locked
        # pixel test below still applies to every user of the same pattern.
        rows = banks[ys, xs]
        alternatives = [rows]
        if pairs:
            # Keep the existing banks first so ties preserve the map.
            alternatives.extend(
                [a, b] for a in range(4) for b in range(4)
                if a != rows[0] or b != rows[1]
            )
        elif len(rows) == 1:
            alternatives.extend([r] for r in range(4) if r != rows[0])
        elif fit_shared:
            for instance in np.flatnonzero(paint.any(axis=(1, 2))):
                for row in range(4):
                    if row != rows[instance]:
                        choice = rows.copy()
                        choice[instance] = row
                        alternatives.append(choice)
        if strict:
            before = before * 17
        best = np.abs(before - goal)[paint].sum()
        for choice in alternatives:
            lut = palettes[choice, 1:][:, None, None, :, :]
            if strict:
                lut = lut * 17
            error = np.abs(lut - goal[..., None, :]).sum(axis=-1)
            different = (lut != before[..., None, :]).any(axis=-1)
            locked = (~paint[..., None]) & different
            if strict:
                old_error = np.abs(before - goal).sum(axis=-1)
                locked |= different & (error >= old_error[..., None])
            cost = np.where(paint[..., None], error, 0).sum(axis=0)
            cost[locked.any(axis=0)] = 1 << 30
            slots = cost.argmin(axis=-1)
            minimum = cost.min(axis=-1)
            loss = minimum.sum()
            if loss >= best:
                continue
            best = loss
            # Equal-error colours can occur in multiple opaque palette slots.
            same = np.take_along_axis(cost, (base - 1)[..., None], axis=-1)[..., 0]
            indices = np.where(same == minimum, base, slots + 1)
            start = (int(tile) - FIRST_TILE) * 32
            packed[start : start + 32] = encode_tile(indices)
            mapped[ys, xs] = (mapped[ys, xs] & 0xF9FF) | (np.array(choice) << 9)
            for y, x, flip_y, flip_x in groups:
                displayed[y, x] = indices[flip_y, flip_x]


def split_shared_tiles(
    mapped: np.ndarray, displayed: np.ndarray, palettes: np.ndarray,
    packed: bytearray, target: np.ndarray, active: np.ndarray, limit: int, *, strict: bool = False,
) -> None:
    """Use unreferenced slots for the largest reductions in colour error."""
    slots = mapped & 511
    counts = np.bincount(slots.ravel(), minlength=512)
    free = [i for i in range(FIRST_TILE, FIRST_TILE + limit) if not counts[i]]
    if not free and not strict:
        return
    if strict:
        # The final pass uses the unquantized Saturn sample in RGB888.
        palettes = palettes * 17
    candidates = []
    for y, x in np.argwhere(active.any(axis=(2, 3)) & (counts[slots] > 1)):
        entry = int(mapped[y, x])
        current = palettes[(entry >> 9) & 3, displayed[y, x]]
        goal = target[y, x]
        inside = active[y, x]
        lut = palettes[:, None, None, 1:, :]
        errors = np.abs(lut - goal[:, :, None]).sum(axis=-1)
        different = (lut != current[:, :, None]).any(axis=-1)
        invalid = (~inside[..., None]) & different
        previous = np.abs(current - goal).sum(axis=-1)
        if strict:
            invalid |= different & (errors >= previous[..., None])
        errors[invalid] = 1 << 20
        costs = errors.min(axis=-1).sum(axis=(1, 2))
        row = int(costs.argmin())
        baseline = int(previous.sum())
        if strict:
            # A shared pattern can keep its indices and use a different
            # bank on this occurrence alone. Charge a spare slot only for
            # the extra improvement beyond this zero-allocation choice.
            fixed = np.take_along_axis(errors, (displayed[y, x] - 1)[None, ..., None], axis=-1)
            bank_cost = fixed.sum(axis=(1, 2, 3))
            bank = int(bank_cost.argmin())
            if bank_cost[bank] < baseline:
                mapped[y, x] = (entry & 0xF9FF) | (bank << 9)
                baseline = int(bank_cost[bank])
            if not free:
                continue
        gain = int(baseline - costs[row])
        if gain > 0:
            indices = errors[row].argmin(axis=-1) + 1
            candidates.append((gain, y, x, row, indices))
    candidates.sort(key=lambda item: -item[0])
    for slot, (_, y, x, row, indices) in zip(free, candidates):
        entry = int(mapped[y, x])
        flip_y = -1 if entry & 0x8000 else 1
        flip_x = -1 if entry & 0x4000 else 1
        pattern = indices[::flip_y, ::flip_x]
        start = (slot - FIRST_TILE) * 32
        packed[start:start + 32] = encode_tile(pattern)
        mapped[y, x] = (entry & 0xF800) | (row << 9) | slot
        displayed[y, x] = indices


def reuse_native_variants(
    mapped: np.ndarray,
    displayed: np.ndarray,
    palettes: np.ndarray,
    packed: bytearray,
    native_tiles: np.ndarray,
    target: np.ndarray,
    active: np.ndarray,
) -> None:
    """Select an existing colour variant of the same handheld drawing per cell."""
    planes = np.frombuffer(packed, dtype="u1").reshape(-1, 8, 4, 1)
    bits = np.unpackbits(planes, axis=-1)
    patterns = (bits * np.array([1, 2, 4, 8])[:, None]).sum(axis=2).astype("u1")
    # Freeze membership before editing the map; the candidates do not depend on
    # traversal order. Different native sources may reuse a camera VRAM slot.
    slots = mapped & 511
    for y, x in np.argwhere(active.any(axis=(2, 3))):
        entry = int(mapped[y, x])
        allowed = np.unique(slots[native_tiles == native_tiles[y, x]])
        candidates = patterns[
            allowed - FIRST_TILE,
            :: -1 if entry & 0x8000 else 1,
            :: -1 if entry & 0x4000 else 1,
        ]
        colours = palettes[:, candidates]
        current = palettes[(entry >> 9) & 3, displayed[y, x]]
        goal = target[y, x]
        cost = np.abs(colours - goal).sum(axis=(-3, -2, -1))
        outside = ~active[y, x]
        invalid = ((colours != current).any(axis=-1) & outside).any(axis=(-2, -1))
        cost[invalid] = 1 << 30
        row, index = np.unravel_index(cost.argmin(), cost.shape)
        if cost[row, index] < np.abs(current - goal).sum():
            mapped[y, x] = (entry & 0xF800) | (int(row) << 9) | int(allowed[index])
            displayed[y, x] = candidates[index]


def compile_stage(
    original: bytes,
    number: int,
    spec: dict,
    reference: Image.Image,
    figures: tuple[list[dict], dict[int, Image.Image]] | None = None,
    insets: list[dict] | None = None,
    edges: list[dict] | None = None,
) -> tuple[int, np.ndarray, bytes, Image.Image]:
    address = 0x140000 + word(original, DESCRIPTORS + number * 2)
    desc = original[address : address + 38]
    if (
        desc[:3] != b"\x00\x00\xd0"
        or desc[5:8] != b"\x01\x00\xe0"
        or desc[29:34] != bytes.fromhex("0324001a00")
    ):
        raise ValueError(f"unrecognized stage {number} descriptor")
    offset = 0x1D0000 + word(desc, 3)
    tiles = 0x1E0000 + word(desc, 8)
    palette = 0x1E0000 + word(desc, 15)
    width, height = word(desc, 30), word(desc, 32)
    entries = np.frombuffer(original, "<u2", height * 64, offset).reshape(height, 64)[
        :, :width
    ]
    words = np.frombuffer(original, "<u2", 4, palette)
    tile_ids = stage_pattern_sources(original, desc, entries)
    raw = np.frombuffer(original, "u1", (int(tile_ids.max()) + 1) * 16, tiles)
    bits = np.unpackbits(raw.reshape(-1, 8, 2), axis=2).reshape(-1, 8, 2, 8)
    cells = (bits[:, :, 0] + 2 * bits[:, :, 1])[tile_ids]
    cells = np.where((entries & 0x8000)[:, :, None, None], cells[:, :, ::-1], cells)
    cells = np.where((entries & 0x4000)[:, :, None, None], cells[:, :, :, ::-1], cells)
    shades = words[(entries >> 9) & 15][:, :, None, None] >> (cells.astype(int) * 4) & 7
    tones = shades.transpose(0, 2, 1, 3).reshape(height * 8, width * 8)
    names, classes = material_map(spec, tones)
    ramps = np.array([[rgb444(c) for c in spec["materials"][n]] for n in names])
    # Preserve the contrast of the WS linework within each painted material.
    level = np.clip(np.rint((tones.astype(float) - 1) * 0.6), 0, 3).astype(int)
    fallback = (ramps[classes, level] * 17).astype("u1")
    pixels = registered_colours(reference, spec["landmarks"], tones, fallback)
    importance = np.ones(tones.shape, dtype="u1")
    fixed = {}
    if figures is not None:
        records, frames = figures
        importance, fixed = spectator_colours(reference, frames, records, tones, pixels)
    weights = importance.reshape(height, 8, width, 8).transpose(0, 2, 1, 3)
    target = pixels.reshape(height, 8, width, 8, 3).transpose(0, 2, 1, 3, 4)
    primary = np.array([ramps[names.index(bank[0])] for bank in spec["banks"]])
    init_classes = classes.reshape(height, 8, width, 8).transpose(0, 2, 1, 3)[
        :, :, 4, 4
    ]
    owner = [
        next(i for i, bank in enumerate(spec["banks"]) if name in bank)
        for name in names
    ]
    palettes = fit_palettes(
        target,
        primary,
        np.array(owner)[init_classes],
        weights.reshape(-1, 8, 8),
        fixed,
    )
    mapped = entries.copy()
    pending = {}
    displayed_indices = cells.copy()
    for y, x in np.ndindex(entries.shape):
        cell = target[y, x].astype(int)
        # RGB444 error over the visible tile, with a heavier green luminance weight.
        distances = np.sum(
            (cell[None, :, :, None, :] - palettes[:, None, None]) ** 2 * [2, 3, 1],
            axis=-1,
        )
        distances[..., 0] = 8192  # hardware index zero is transparent
        pal = int((distances.min(axis=-1) * weights[y, x]).sum(axis=(1, 2)).argmin())
        indices = distances[pal].argmin(axis=-1)
        flip = int(entries[y, x]) & 0xC000
        if flip & 0x8000:
            cell, indices = cell[::-1], indices[::-1]
        if flip & 0x4000:
            cell, indices = cell[:, ::-1], indices[:, ::-1]
        pending.setdefault(int(tile_ids[y, x]), []).append((y, x, flip, cell, indices))
    packed = pack_static_cells(pending, palettes, mapped, displayed_indices, weights)
    # Shared patterns can make a slot represent several originally distinct
    # colours. Refit those slots using the indices the packed map actually draws.
    banks = ((mapped >> 9) & 15)[:, :, None, None]
    for bank in range(4):
        for slot in range(5, 16):
            if (bank, slot) in fixed:
                continue
            mask = (banks == bank) & (displayed_indices == slot)
            samples = target[mask]
            if len(samples):
                palettes[bank, slot] = np.rint(
                    np.average(samples, axis=0, weights=weights[mask])
                )
    if insets or edges:
        protected = list(figures[0]) if figures else []
        # Fit later registrations against the finished earlier layers.
        layers = {}
        corrections = []
        for region in edges or ():
            # Preserve the previous palette/variant choices for shared tiles.
            # Refit the bounded sample only after every existing layer is fixed.
            if "seed_pad_bottom" in region:
                corrections.append(region)
                region = dict(region, pad_bottom=region["seed_pad_bottom"])
            key = (region.get("layer", 0), tuple(region.get("occludes", ())))
            layers.setdefault(key, []).append(region)
        passes = [(insets, None, ())]
        for key in sorted(layers, key=lambda item: item[0]):
            passes.append((layers[key], tile_ids, key[1]))
        for correction in corrections:
            # Subsequent layers were already locked out of this rectangle.
            excluded = [correction["name"]] + [
                r["name"] for r in edges if r.get("layer", 0) > correction.get("layer", 0)
            ]
            passes.append(([correction], tile_ids, excluded))
        for regions, native, occluded in passes:
            if regions:
                # A Saturn actor may cover a previous scenery rectangle, but only
                # its opaque pixels take part in this pass.
                locked = [r for r in protected if r["name"] not in occluded]
                refine_scenery(
                    reference, tones, regions, locked,
                    mapped, displayed_indices, palettes, packed, native,
                    figures[1] if figures else None,
                )
                protected.extend(regions)
        final_details = [r for r in edges or () if r.get("refit_rgb")]
        # Keep the established native variants and relief fit. Finish the
        # margins after the actors so they cannot take the actors' spare slots.
        margins = [r for r in edges or () if r.get("fit_shared")] + corrections
        # Actors come last. Their alpha masks override only the named backdrop
        # during this pass, leaving all original seed-layer choices intact.
        actors = [r for r in final_details if "frame" in r]
        scenery = [r for r in final_details if "frame" not in r]
        backdrops = [r for r in edges or () if r.get("refit_background")]
        for final in (scenery, margins, actors, backdrops):
            if final:
                refine_scenery(reference, tones, final, protected, mapped,
                               displayed_indices, palettes, packed,
                               frames=figures[1] if figures else None, strict=True)
        banks = ((mapped >> 9) & 15)[:, :, None, None]
    rendered = (palettes[banks, displayed_indices] * 17).astype("u1")
    # One table per effective brightness. The unmodified palette-zero port and
    # shade LUT supply the brightness key, including the game's dim/flash modes.
    nominal = [15, 13, 11, 9, 7, 5, 3, 0]
    normal = (
        sum(nominal[7 - (int(words[0]) >> shift & 7)] for shift in (0, 4, 8, 12)) // 4
    )
    lut = bytearray()
    for brightness in range(16):
        if brightness < normal:
            rgb = np.rint(palettes * brightness / normal)
        else:
            rgb = np.rint(
                palettes + (15 - palettes) * (brightness - normal) / (15 - normal)
            )
        rgb = rgb.astype("<u2")
        lut.extend(
            ((rgb[..., 0] << 8) | (rgb[..., 1] << 4) | rgb[..., 2])
            .astype("<u2")
            .tobytes()
        )
    payload = lut + struct.pack("<HH", len(packed) // 2, normal * 128) + packed
    preview = rendered.transpose(0, 2, 1, 3, 4).reshape(height * 8, width * 8, 3)
    return offset, mapped, payload, Image.fromarray(preview)


def reference_track() -> Path:
    default = (
        Path(ROOT) / "work/saturn-reference/disc/Pocket Fighter (Japan) (Track 01).bin"
    )
    return Path(os.environ.get("PF_SATURN_TRACK", default))


def compiled_stages(original: bytes, track: Path, edges: list):
    """Yield the same stage data for full builds and background-only rebuilds."""
    stages = json.loads(MATERIALS.read_text())
    if len(stages) != 8:
        raise ValueError("expected eight battle stages")
    sources = stage_files(track)
    spectators = json.loads(MATERIALS.with_name("spectators.json").read_text())
    details = json.loads(MATERIALS.with_name("details.json").read_text())
    insets = json.loads(MATERIALS.with_name("scenery-insets.json").read_text())
    if any(len(group) != len(stages) for group in (spectators, details, insets, edges)):
        raise ValueError("expected scenery and spectator lists for each stage")
    for number, spec in enumerate(stages):
        figures = details[number] + spectators[number]
        frames = stage_actors(
            sources[number],
            {f["frame"] for f in figures + edges[number] if "frame" in f},
        )
        yield compile_stage(
            original,
            number,
            spec,
            reference_image(sources[number], number),
            (figures, frames),
            insets[number],
            edges[number],
        )


def install(rom, assemble, far):
    edges = json.loads(MATERIALS.with_name("scenery-edges.json").read_text())
    stages = compiled_stages(rom.orig, reference_track(), edges)
    for number, (offset, mapped, payload, _) in enumerate(stages):
        address = (STAGE_BANK << 16) + number * BLOCK
        if rom.b[address : address + BLOCK] != b"\xff" * BLOCK:
            raise ValueError("stage data overlaps an allocated ROM bank")
        rom.b[address : address + len(payload)] = payload
        for row, entries in enumerate(mapped):
            start = rom.o4(offset + row * 128)
            rom.b[start : start + entries.nbytes] = entries.astype("<u2").tobytes()
    install_stage_hooks(rom, assemble, far)


def install_stage_hooks(rom, assemble, far):
    loader, _ = assemble("stage_load")
    lighting, _ = assemble("stage_light")
    rom.put_free(0x17FF63, lighting, "battle background brightness lookup")
    rom.put_free(0x16FF51, loader, "battle background tile upload")
    rom.patch(
        0x148787,
        "c70626110000",
        far(0x6000, 0xFF51) + b"\x90",
        "stage descriptor dispatch completed",
    )
