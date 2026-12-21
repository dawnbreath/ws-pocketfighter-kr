"""Offline integration exercise with generated graphics and blank cartridge memory.

Requires the T86 git parent and xdelta3. Never accepts user-supplied game data.
"""

import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import numpy as np
from PIL import Image

import rebuild_t87 as build
import stage_backgrounds as stages
from release import apply_ips


def synthetic_input():
    rng = np.random.default_rng(87)
    data = bytearray(2**21)
    data[0x1E0000:0x1E1000] = rng.bytes(4096)
    struct.pack_into("<4H", data, 0x1E1000, *([0x7531] * 4))
    for i in range(8):
        address = 0x1000 + 64 * i
        struct.pack_into("<H", data, stages.DESCRIPTORS + i * 2, address)
        desc = memoryview(data)[0x140000 + address:0x140000 + address + 38]
        desc[:3] = bytes.fromhex("0000d0")
        desc[5:8] = bytes.fromhex("0100e0")
        desc[29:34] = bytes.fromhex("0324001a00")
        struct.pack_into("<H", desc, 3, i * 4096)
        struct.pack_into("<H", desc, 15, 0x1000)
        struct.pack_into("<H", desc, 27, 256)
        cells = np.ndarray((26, 36), "<u2", data, 0x1D0000 + i * 4096, strides=(128, 2))
        cells[:] = rng.integers(0, 256, cells.shape) | (rng.integers(0, 4, cells.shape) << 14)
    y, x = np.mgrid[:384, :640]
    rgb = np.stack((x % 256, y % 256, (x ^ y) % 256), axis=2).astype("u1")
    return bytes(data), Image.fromarray(rgb).convert("RGBA")


class RoundTrip(unittest.TestCase):
    def test_preview_uses_legacy_banks(self):
        from build import Rom
        flags = ("CONTEXT", "SHARDED", "FULLTILE", "BPP4", "HYBRID", "CTAB", "FPAL")
        plain, hooked = build.preview_code(flags)
        self.assertNotEqual(plain, hooked)
        self.assertIn(bytes.fromhex("9a63ff0070"), hooked)
        self.assertNotIn(bytes.fromhex("9a63ff0070"), plain)
        original = bytearray(b"\xff" * 2**21)
        original[0x148787:0x14878D] = bytes.fromhex("c70626110000")
        old = Rom(bytes(original))
        for bank in (13, *range(16, 32)):
            start = bank << 16
            old.b[start:start+len(plain)] = plain
            old.b[start+0x2200] = bank
        source = old.finish()
        with patch.object(build, "T57", hashlib.sha256(source).hexdigest()):
            result = build.prepare_layout(bytes(original), source)
        for bank in (13, *range(16, 32)):
            start = bank << 16
            self.assertEqual(result[start:start+len(hooked)], hooked)
            self.assertEqual(result[start+2048:start+65536], source[start+2048:start+65536])
        print("T57 preview", len(plain), len(hooked), "17 colour banks")

    def test_pre_stage_upgrade(self):
        import asm
        from build import Rom, far
        original = bytearray(b"\xff" * 2**21)
        original[0x148787:0x14878D] = bytes.fromhex("c70626110000")
        flags = dict.fromkeys(("PREFIX_INDEX", "CONTEXT", "SHARDED", "FULLTILE",
                               "BPP4", "HYBRID", "CTAB", "FPAL"), "1")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def historical(rev, stage):
                for name in ("col.asm", "colour_layout.inc"):
                    (root / name).write_bytes(subprocess.check_output(
                        ["git", "show", f"{rev}:src/{name}"]))
                with patch.object(asm, "SRC", str(root) + "/"):
                    return asm.assemble("col", dict(flags, STAGE_BG="1") if stage else flags)[0]
            plain = historical("80a87a1bd5421705c2cbfecc4e55bf425415bfcf", False)
            colour = historical(build.T86_COMMIT, True)
        old, expected = Rom(bytes(original)), Rom(bytes(original))
        for bank in (13, *range(16, 32)):
            start = bank << 16
            for rom, code in ((old, plain), (expected, colour)):
                rom.b[start:start+len(code)] = code
                rom.b[start+0x2200] = bank
        stages.install_stage_hooks(expected, asm.assemble, far)
        source = old.finish()
        with patch.object(build, "T76", hashlib.sha256(source).hexdigest()):
            self.assertEqual(build.prepare_layout(bytes(original), source), expected.finish())
        self.assertIs(build.prepare_layout(bytes(original), source), source)
        print("T76 recovery matched T86 assembly in 17 banks")

    def test_eight_maps_and_patch_sources(self):
        original, reference = synthetic_input()
        source = bytes(len(original)) + original
        edges = json.loads(stages.MATERIALS.with_name("scenery-edges.json").read_text())
        old = [[dict(r) for r in group if r.get("layer") != 7] for group in edges]
        for group in old:
            for r in group:
                r.pop("refit_rgb", None)
                r.pop("refit_over", None)
                r.pop("refit_background", None)
        paving = next(r for r in old[4] if r["name"] == "right street paving")
        paving.pop("seed_pad_bottom", None)
        paving["detail"] = [196, 175, 285, 209]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            track, ws, base, out = (root / n for n in ("test.bin", "test.ws", "base.ws", "out"))
            track.write_bytes(b"synthetic")
            ws.write_bytes(original)
            base.write_bytes(source)
            with (
                patch.object(stages, "stage_files", return_value=list(range(8))),
                patch.object(build, "stage_files", return_value=list(range(8))),
                patch.object(stages, "stage_actors", side_effect=lambda _, ids: dict.fromkeys(ids, reference)),
                patch.object(stages, "reference_image", return_value=reference),
                patch.object(build, "stage_actors", side_effect=lambda _, ids: dict.fromkeys(ids, reference)),
                patch.object(build, "reference_image", return_value=reference),
            ):
                control, _ = build.rebuild(original, source, track, old)
                baseline = [[{k: v for k, v in r.items() if k != "fit_shared"}
                             for r in group] for group in edges]
                _, prior = build.rebuild(original, None, track, baseline)
                with (
                    patch.object(build, "ORIGINAL", hashlib.sha256(original).hexdigest()),
                    patch.object(build, "TRACK", hashlib.sha256(track.read_bytes()).hexdigest()),
                    patch.object(build, "T86", hashlib.sha256(control).hexdigest()),
                    patch.object(sys, "argv", ["rebuild", *map(str, (ws, base, track, out))]),
                ):
                    # Compare the final RGB pass with the actual intermediate
                    # rendering, including the original shared-pattern fit.
                    fit = stages.refine_scenery
                    checks = []
                    pair_gains = []

                    def check_pairs(mapped, shown, palettes, packed, target, active, **kw):
                        def pixels():
                            banks = ((mapped >> 9) & 3)[:, :, None, None]
                            return palettes[banks, shown].astype(np.int16) * 17

                        if kw.get("pairs"):
                            before = pixels()
                            entries = mapped.copy()
                            size = len(packed)
                        fit_patterns(mapped, shown, palettes, packed, target, active, **kw)
                        if kw.get("pairs"):
                            after = pixels()
                            changed = (before != after).any(axis=-1)
                            gain = (np.abs(before - target).sum(axis=-1)
                                    - np.abs(after - target).sum(axis=-1))
                            self.assertFalse((changed & ~active).any())
                            self.assertTrue((gain[changed] > 0).all())
                            self.assertEqual(len(packed), size)
                            np.testing.assert_array_equal(entries & 0xF9FF, mapped & 0xF9FF)
                            pair_gains.append((int(changed.sum()), int(gain.sum())))

                    fit_patterns = stages.fit_patterns
                    def measure(ref, tones, regions, fixed, mapped, shown, palettes, *args, **kw):
                        def render():
                            banks = ((mapped >> 9) & 3)[:, :, None, None]
                            rgb = palettes[banks, shown].astype(np.int16) * 17
                            return rgb.transpose(0, 2, 1, 3, 4).reshape(*tones.shape, 3)
                        final = kw.get("strict")
                        if final:
                            before = render()
                        fit(ref, tones, regions, fixed, mapped, shown, palettes, *args, **kw)
                        if not final:
                            return
                        after = render()
                        if regions[0].get("refit_background"):
                            # Independent of the compiler's per-crop mask, count
                            # every covering rectangle. A backdrop may only
                            # repaint pixels covered by its own rectangle alone.
                            hits = np.zeros(tones.shape, dtype=int)
                            for other in fixed:
                                a, b, c, d = other["ws"]
                                hits[b:d, a:c] += 1
                            permitted = np.zeros(tones.shape, dtype=bool)
                            for item in regions:
                                a, b, c, d = item["ws"]
                                permitted[b:d, a:c] = hits[b:d, a:c] == 1
                            np.testing.assert_array_equal(before[~permitted], after[~permitted])
                        for r in regions:
                            x, y, right, bottom = r["ws"]
                            sample = stages.registered_sample(ref, kw.get("frames") or {}, r, tones.shape[1], tones.shape[0])
                            goal = np.asarray(sample, dtype=np.int16)[..., :3]
                            left = before[y:bottom, x:right]
                            right_rgb = after[y:bottom, x:right]
                            changed = (left != right_rgb).any(axis=2)
                            gain = np.abs(left - goal).sum(axis=2) - np.abs(right_rgb - goal).sum(axis=2)
                            self.assertTrue((gain[changed] > 0).all(), r["name"])
                            checks.append((r["name"], int(changed.sum()), int(gain.sum())))
                    with (
                        patch("builtins.print"),
                        patch.object(stages, "refine_scenery", measure),
                        patch.object(stages, "fit_patterns", check_pairs),
                    ):
                        build.main()
                    print("Additional pair changes and RGB gains", pair_gains)
                    self.assertEqual(len(pair_gains), 8)
                    self.assertGreater(sum(n for n, _ in pair_gains), 0)
                    self.assertEqual(len(set(name for name, _, _ in checks)), 157)
                    margins = {r["name"] for group in edges for r in group
                               if r.get("fit_shared") or "seed_pad_bottom" in r}
                    improved = [(n, count, gain) for n, count, gain in checks if n in margins]
                    self.assertEqual(len(improved), 18)
                    actor_names = {r["name"] for group in edges for r in group if "frame" in r}
                    actor_changes = [row for row in checks if row[0] in actor_names]
                    self.assertEqual(len(actor_changes), 12)
                    self.assertGreater(sum(row[1] for row in actor_changes), 0)
                    backgrounds = {r["name"] for group in edges for r in group if r.get("refit_background")}
                    extra = [row for row in checks if row[0] in backgrounds]
                    self.assertEqual(len(extra), 100)
                    self.assertGreater(sum(row[1] for row in extra), 0)
                    print("Backdrop changes", sum(n > 0 for _, n, _ in extra),
                          sum(n for _, n, _ in extra), sum(g for _, _, g in extra))
                    print("Final actor changes", actor_changes)
                    print("Final margin changes", improved)
                    self.assertGreater(sum(count for _, count, _ in improved), 0)
                    # Exercise the legacy packaging path using a generated Korean-
                    # layout fixture. Only the fixture hash is substituted.
                    from build import Rom
                    from release import make_ips
                    legacy = Rom(original)
                    legacy.b[0x348787:0x34878D] = bytes.fromhex("c70626110000")
                    for off in (0x36FF51, 0x37FF63):
                        legacy.b[off:off+140] = b"\xff" * 140
                    code, _ = build.preview_code(("CONTEXT", "SHARDED", "FULLTILE",
                                                  "BPP4", "HYBRID", "CTAB", "FPAL"))
                    for bank in (13, *range(16, 32)):
                        addr = bank << 16
                        legacy.b[addr:addr + len(code)] = code
                        legacy.b[addr + 0x2200] = bank
                    fixture = legacy.finish()
                    archive = root / "legacy.zip"
                    with zipfile.ZipFile(archive, "w") as z:
                        z.writestr("original-to-older.ips", make_ips(original, source))
                        z.writestr("damaged.ips", b"PATCH")
                        z.writestr("t57/translation.ips", make_ips(original, fixture))
                        z.writestr("states/untouched.mcs", b"fixture")
                    preview = root / "preview"
                    sys.argv = ["rebuild", str(ws), str(archive), str(track), str(preview)]
                    with patch.object(build, "T57_BACKUP", hashlib.sha256(archive.read_bytes()).hexdigest()):
                        with self.assertRaisesRegex(ValueError, "no patch"):
                            build.read_base(archive, original)
                        with patch.object(build, "T57", hashlib.sha256(fixture).hexdigest()):
                            build.main()
                    output = (preview / "T57-stage-preview.ws").read_bytes()
                    self.assertFalse((preview / "T87.ws").exists())
                    self.assertFalse((preview / "from-T86").exists())
                    self.assertFalse(list(preview.rglob("*.mcs")))
                    package = preview / "T57-stage-preview"
                    for prefix, start in (("from-T57", fixture), ("from-original", original)):
                        self.assertEqual(apply_ips(start, (package / prefix / "patch.ips").read_bytes()), output)
                    for pair in out.glob("ST*-T86-T87.png"):
                        self.assertEqual(pair.read_bytes(), (preview / pair.name).read_bytes())
                    print("T57 preview round trip and all eight paired maps passed")
                    if "WS_LCD_PROBE" in os.environ:
                        maps = root / "maps"
                        sys.argv = ["rebuild", str(ws), str(track), str(maps),
                                    "--lcd-probe", os.environ["WS_LCD_PROBE"]]
                        build.main()
                        self.assertFalse(any(p.suffix not in {".json", ".png"}
                                             for p in maps.rglob("*") if p.is_file()))
                        report = json.loads((maps / "isolated-lcd.json").read_text())
                        self.assertEqual((report["lcd_frames"], report["restored"]), (64, 64))
                        counts = json.loads((maps / "changed-pixels.json").read_text())
                        self.assertEqual(sum(report["changed_by_stage"].values()), sum(counts.values()))
                        for pair in out.glob("ST*-T86-T87.png"):
                            self.assertEqual(pair.read_bytes(), (maps / pair.name).read_bytes())
            if "WS_LCD_PROBE" in os.environ:
                from stage_lcd import cartridge, compare_boot
                probe = Path(os.environ["WS_LCD_PROBE"])
                fixture = (out / "T87.ws").read_bytes()
                def demo(stage):
                    return bytes(len(fixture) - 65536) + cartridge(fixture, stage, 0, 0)
                # Different bytes in a bank outside the display code.
                other = b"X" + demo(0)[1:]
                compare_boot(probe, demo(0), other, out)
                replay = json.loads((out / "boot-replay.json").read_text())
                self.assertEqual((replay["saved_after"], replay["replay_frames"]), (120, 60))
                # Keep both cold boots identical, substituting only the state.
                # This must fail even on an otherwise static display.
                capture = subprocess.check_output
                wrong = capture([probe, "--checkpoint"], input=demo(1), timeout=45)
                def substitute(cmd, *, input, timeout):
                    if cmd[-1] == "--checkpoint":
                        raw = capture(cmd, input=input, timeout=timeout)
                        boundary = 180 * 144 * 224 * 2
                        return raw[:boundary] + wrong[boundary:]
                    return capture(cmd, input=input, timeout=timeout)
                with patch.object(subprocess, "check_output", substitute), \
                     self.assertRaisesRegex(ValueError, "transferred boot state differs"):
                    compare_boot(probe, demo(0), other, root / "wrong-state")
                with self.assertRaisesRegex(ValueError, "cold boot differs"):
                    compare_boot(probe, demo(0), demo(1), out)
            target = (out / "T87.ws").read_bytes()
            self.assertEqual(len(target), len(source))
            self.assertEqual(sum(target[:-2]) % 65536, int.from_bytes(target[-2:], "little"))
            self.assertEqual(len(list(out.glob("ST*-T86-T87.png"))), 8)
            reports = json.loads((out / "saturn-errors.json").read_text())
            self.assertEqual(len(reports), 157)
            self.assertEqual(sum(r["eligible"] for r in reports.values()), 42598 + 8693 + 203639)
            previous = current = 0
            for number, group in enumerate(edges):
                start = (stages.STAGE_BANK << 16) + number * stages.BLOCK
                end = start + stages.TILE_DATA
                self.assertEqual(control[start:end], target[start:end])
                for region in group:
                    if region.get("refit_background"):
                        row = reports[region["name"]]
                        self.assertEqual(row["worse"], 0)
                        self.assertLessEqual(row["t87_mae"], row["t86_mae"])
                    if region.get("refit_rgb"):
                        row = reports[region["name"]]
                        self.assertLessEqual(row["t87_mae"], row["t86_mae"])
                        print("strict fit", region["name"], row["eligible"], row["t86_mae"], row["t87_mae"])
                    if not region.get("fit_shared"):
                        continue
                    report = reports[region["name"]]
                    goal = stages.registered_sample(reference, {}, region, 288, 208)
                    rgb = np.asarray(goal, dtype=np.int16)[..., :3]
                    before = np.asarray(prior[number].crop(region["ws"]))
                    previous += int(np.abs(before - rgb).sum())
                    self.assertLessEqual(report["t87_mae"], np.abs(before - rgb).mean(),
                                         region["name"])
                    current += round(report["t87_mae"] * report["eligible"] * 3)
            print(f"shared tile fit: generated RGB error {previous} -> {current}")
            self.assertLess(current, previous)
            for report in reports.values():
                self.assertTrue((out / report["image"]).is_file())
            for name, data in [("from-T86", control), ("from-original", original)]:
                self.assertEqual(apply_ips(data, (out / name / "patch.ips").read_bytes()), target)
                self.assertTrue((out / name / "patch.xdelta").is_file())
            delta = out / "from-original/patch.xdelta"
            self.assertEqual(build.read_base(delta, original), target)
            archive = root / "private.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.write(out / "from-T86/patch.ips", "from-T86/patch.ips")
                z.write(delta, "from-original/patch.xdelta")
            self.assertEqual(build.read_base(archive, original), target)
            with zipfile.ZipFile(archive, "a") as z:
                z.write(out / "from-original/patch.ips", "from-original/patch.ips")
            self.assertEqual(build.read_base(archive, original), target)
            print("T76 recovery input formats: xdelta and mixed review ZIP passed")


if __name__ == "__main__":
    unittest.main()
