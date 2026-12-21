"""Portable stage graphics contracts, using synthetic material and pixel arrays."""

import json
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile

import numpy as np
from PIL import Image

from check_stage_frame import region_coverage
from rebuild_t87 import compare_detail, decode_map, read_base
from release import make_ips
from saturn_stages import stage_actors
from stage_backgrounds import (
    FIRST_TILE,
    MATERIALS,
    PALETTE_BYTES,
    TILE_DATA,
    actor_sample,
    encode_tile,
    fit_palettes,
    pack_static_cells,
    refine_scenery,
    reuse_native_variants,
    registered_colours,
    spectator_colours,
    stage_pattern_sources,
)


class StageBackgroundTests(unittest.TestCase):
    def test_backdrop_pair_needs_both_banks_and_keeps_flips(self):
        mapped = np.array([[0x2040, 0xE040]], dtype="<u2")
        shown = np.ones((1, 2, 8, 8), dtype="u1")
        packed = bytearray(encode_tile(shown[0, 0]))
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[0, 2:] = [0, 15, 0]
        palettes[1, 2] = [15, 0, 0]
        palettes[2, 2] = [0, 0, 15]
        source = Image.new("RGBA", (16, 8), "black")
        source.putpixel((1, 2), (255, 0, 0, 255))
        source.putpixel((14, 5), (0, 0, 255, 255))
        regions = [
            {"name": name, "ws": box, "detail": box, "refit_background": True}
            for name, box in (("red", [1, 2, 2, 3]), ("blue", [14, 5, 15, 6]))
        ]
        refine_scenery(
            source, np.zeros((8, 16), dtype="u1"), regions, regions,
            mapped, shown, palettes, packed, strict=True,
        )
        self.assertEqual(mapped.tolist(), [[0x2240, 0xE440]])
        expected = np.ones((8, 8), dtype="u1")
        expected[2, 1] = 2
        np.testing.assert_array_equal(shown[0, 0], expected)
        np.testing.assert_array_equal(shown[0, 1], expected[::-1, ::-1])
        self.assertEqual(packed, encode_tile(expected))

    def test_shared_pattern_without_spare_uses_local_bank_only(self):
        mapped = np.array([[0xe040, 0x2040]], dtype="<u2")
        shown = np.ones((1, 2, 8, 8), dtype="u1")
        shown[0, 0, 2, 1] = shown[0, 1, 5, 6] = 2
        packed = bytearray(encode_tile(shown[0, 1]))
        original = bytes(packed)
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[1, 2] = [14, 0, 0]
        palettes[2, 2] = [15, 0, 0]
        palettes[2, 1] = [1, 0, 0]  # would tint the locked surround
        source = Image.new("RGBA", (16, 8), "black")
        source.putpixel((1, 2), (255, 0, 0, 255))
        region = {"name": "jacket", "ws": [1, 2, 2, 3], "detail": [1, 2, 2, 3]}
        refine_scenery(source, np.zeros((8, 16), dtype="u1"), [region], [region],
                       mapped, shown, palettes, packed, strict=True)
        self.assertEqual(mapped.tolist(), [[0xe240, 0x2040]])
        self.assertEqual(packed, original)
        np.testing.assert_array_equal(shown[0, 0], shown[0, 1, ::-1, ::-1])

    def test_strict_bank_choice_and_spare_tile(self):
        # A flipped tile needs red. The other occurrence must stay black.
        # The green guard rules out a closer red bank with no green slot.
        for shared, spare in ((False, False), (True, False), (True, True)):
            with self.subTest(shared=shared, spare=spare):
                width = 2 if shared else 1
                mapped = np.array([[0xe040, 0x2040][:width]], dtype="<u2")
                shown = np.ones((1, width, 8, 8), dtype="u1")
                shown[0, 0, 0, 0] = 3
                if shared:
                    shown[0, 1] = shown[0, 0, ::-1, ::-1]
                pattern = encode_tile(shown[0, 0, ::-1, ::-1])
                packed = bytearray(pattern + bytes(32 * int(spare)))
                palettes = np.zeros((4, 16, 3), dtype=np.int16)
                palettes[0, 3] = palettes[1, 3] = [0, 15, 0]
                palettes[1, 2] = [14, 0, 0]
                palettes[2, 2] = [15, 0, 0]
                original = palettes.copy()
                source = Image.new("RGBA", (8 * width, 8), "black")
                source.putpixel((1, 2), (255, 0, 0, 255))
                region = {"name": "coat", "ws": [1, 2, 2, 3], "detail": [1, 2, 2, 3]}
                refine_scenery(source, np.zeros((8, 8 * width), dtype="u1"), [region], [region],
                               mapped, shown, palettes, packed, strict=True)
                painted = not shared or spare
                self.assertEqual(int(mapped[0, 0]), 0xe240 + int(spare) if painted else 0xe040)
                self.assertEqual(shown[0, 0, 2, 1], 2 if painted else 1)
                self.assertEqual(shown[0, 0, 0, 0], 3)
                self.assertEqual(len(packed), 32 * (1 + spare))
                self.assertEqual(packed[-32:], encode_tile(shown[0, 0, ::-1, ::-1]))
                np.testing.assert_array_equal(original, palettes)
                if shared:
                    self.assertEqual(mapped[0, 1], 0x2040)
                    self.assertEqual(packed[:32], pattern)
                    self.assertEqual(shown[0, 1, 5, 6], 1)

    def test_shared_pixel_must_improve_both_occurrences(self):
        mapped = np.array([[0x2040, 0x6240]], dtype="<u2")
        shown = np.ones((1, 2, 8, 8), dtype="u1")
        packed = bytearray(encode_tile(shown[0, 0]))
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[0, 2] = [15, 0, 0]
        palettes[1, 2] = [0, 1, 0]
        source = Image.new("RGBA", (16, 8), "black")
        source.putpixel((1, 3), (255, 0, 0, 255))
        source.putpixel((2, 3), (255, 0, 0, 255))
        source.putpixel((13, 3), (0, 17, 0, 255))
        regions = [{"name": str(x), "ws": [x, 0, x + 8, 8], "detail": [x, 0, x + 8, 8]}
                   for x in (0, 8)]
        refine_scenery(source, np.zeros((8, 16), dtype="u1"), regions, regions,
                       mapped, shown, palettes, packed, strict=True)
        # At x=1 a red gain would introduce green at x=14, so reject it.
        self.assertEqual(shown[0, 0, 3, 1], 1)
        self.assertEqual(shown[0, 1, 3, 6], 1)
        self.assertEqual(shown[0, 0, 3, 2], 2)
        self.assertEqual(shown[0, 1, 3, 5], 2)
        self.assertEqual(mapped.tolist(), [[0x2040, 0x6240]])
        self.assertEqual(packed, encode_tile(shown[0, 0]))

    def test_detail_error_excludes_protected_and_transparent_pixels(self):
        saturn = Image.new("RGBA", (8, 2), (255, 0, 0, 255))
        saturn.paste((0, 0, 0, 0), (4, 0, 6, 2))
        region = {"ws": [1, 0, 4, 1], "detail": [1, 0, 4, 1]}
        before = Image.new("RGB", (4, 1), "blue")
        after = before.copy()
        after.putpixel((3, 0), (255, 0, 0))
        mask, errors, strip = compare_detail(
            saturn, region, before, after, [{"ws": [0, 0, 2, 1]}]
        )
        self.assertEqual(mask.tolist(), [[False, False, True]])
        self.assertEqual(errors, {"eligible": 1, "t86_mae": 170.0, "t87_mae": 0.0,
                                  "improved": 1, "worse": 0})
        self.assertEqual(strip.size, (9, 1))
        for x, colour in [(2, (255, 0, 0)), (5, (0, 0, 255)), (8, (255, 0, 0))]:
            self.assertEqual(strip.getpixel((x, 0)), colour)
        _, errors, _ = compare_detail(saturn, region, before, after, [region])
        self.assertIsNone(errors["t87_mae"])

    def test_actor_refit_obeys_transparency_and_foreground(self):
        frame = Image.new("RGBA", (4, 1), "red")
        frame.putpixel((2, 0), (255, 0, 0, 0))
        actor = dict(name="coat", frame=86, ws=[1, 0, 4, 1], crop=[1, 0, 4, 1],
                     flip_x=True, refit_rgb=True, refit_over=["snow"])
        fixed = [dict(name="snow", ws=[0, 0, 8, 8]), dict(name="guest", ws=[3, 0, 4, 1])]
        shown = np.ones((1, 1, 8, 8), dtype="u1")
        packed = bytearray(encode_tile(shown[0, 0]))
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[0, 2] = [15, 0, 0]
        before = Image.new("RGB", (8, 8), "black")
        refine_scenery(before, np.zeros((8, 8), dtype="u1"), [actor], fixed,
                       np.array([[0x2040]], dtype="<u2"), shown, palettes, packed,
                       frames={86: frame}, strict=True)
        self.assertEqual(np.argwhere(shown[0, 0] != 1).tolist(), [[0, 1]])
        after = Image.fromarray((palettes[0, shown[0, 0]] * 17).astype("u1"))
        mask, report, _ = compare_detail(before, actor, before, after, fixed, {86: frame})
        self.assertEqual(mask.tolist(), [[True, False, False]])
        self.assertEqual((report["improved"], report["worse"]), (1, 0))

    def test_backdrop_preserves_foreground_even_with_seed_override(self):
        ref = Image.new("RGBA", (8, 8), "red")
        background = dict(name="snow", ws=[0, 0, 8, 8], detail=[0, 0, 8, 8],
                          refit_background=True, occludes=["coat"])
        fixed = [dict(name="coat", ws=[2, 1, 7, 6])]
        shown = np.ones((1, 1, 8, 8), dtype="u1")
        packed = bytearray(encode_tile(shown[0, 0]))
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[0, 2] = [15, 0, 0]
        refine_scenery(ref, np.zeros((8, 8), dtype="u1"), [background], fixed,
                       np.array([[0x2040]], dtype="<u2"), shown, palettes, packed, strict=True)
        self.assertTrue((shown[0, 0, 1:6, 2:7] == 1).all())
        self.assertEqual(np.count_nonzero(shown == 2), 39)
        after = Image.fromarray((palettes[0, shown[0, 0]] * 17).astype("u1"))
        before = Image.new("RGB", (8, 8), "black")
        _, report, _ = compare_detail(ref, background, before, after, fixed)
        self.assertEqual((report["eligible"], report["improved"]), (39, 39))
        after.putpixel((0, 0), (0, 17, 0))
        with self.assertRaisesRegex(ValueError, "non-improving"):
            compare_detail(ref, background, before, after, fixed)

    def test_margin_refit_preserves_already_closer_pixels(self):
        source = Image.new("RGBA", (8, 8), "black")
        source.putpixel((0, 0), (255, 0, 0, 255))
        mapped = np.array([[0x2040]], dtype="<u2")
        shown = np.ones((1, 1, 8, 8), dtype="u1")
        shown[0, 0, 7, 7] = 3
        packed = bytearray(encode_tile(shown[0, 0]))
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[0, 2] = [14, 0, 0]
        palettes[0, 3] = [0, 15, 0]
        palettes[1, 2] = [15, 0, 0]
        palettes[1, 1:] += [0, 1, 0]
        margin = {"name": "sky", "ws": [0, 0, 8, 8], "detail": [0, 0, 8, 8], "fit_shared": True}
        locked = {"name": "tree", "ws": [7, 7, 8, 8]}
        refine_scenery(source, np.zeros((8, 8), dtype="u1"), [margin], [margin, locked],
                       mapped, shown, palettes, packed, strict=True)
        self.assertEqual(mapped[0, 0], 0x2040)
        self.assertEqual(shown[0, 0, 0, 0], 2)
        self.assertEqual(shown[0, 0, 7, 7], 3)
        self.assertEqual(np.count_nonzero(shown != 1), 2)

    def test_cartridge_readback_at_far_camera_edges(self):
        rom = bytearray(0x5000)
        cells = np.ndarray((26, 36), "<u2", rom, 0x4000, strides=(128, 2))
        cells.fill(0x2000 | FIRST_TILE)
        lut = 9 * 128
        struct.pack_into("<HH", rom, PALETTE_BYTES, 32, lut)
        struct.pack_into("<H", rom, lut + (3 * 16 + 13) * 2, 0xF52)
        tile = np.zeros((8, 8), dtype="u1")
        tile[0, 0] = 13
        rom[TILE_DATA + 32:TILE_DATA + 64] = encode_tile(tile)
        for i in range(4):
            cells[25, 32 + i] = 0x2600 | (i << 14) | (FIRST_TILE + 1)
        expected = np.zeros((208, 288, 3), dtype="u1")
        for y, x in [(200, 256), (200, 271), (207, 272), (207, 287)]:
            expected[y, x] = (255, 85, 34)
        np.testing.assert_array_equal(decode_map(rom, 0, 0x4000), expected)
        cells[25, 35] = 0x2000 | (FIRST_TILE + 2)
        with self.assertRaisesRegex(ValueError, "bank, palette or tile"):
            decode_map(rom, 0, 0x4000)

    def test_drive_lookup_checks_duplicates_and_download(self):
        from unittest.mock import Mock
        from t87_drive import fetch_exact
        import hashlib

        digest = hashlib.sha256(b"verified").hexdigest()
        service = Mock()
        api = service.files.return_value
        api.list.return_value.execute.side_effect = [
            {"files": [{"id": "wrong", "sha256Checksum": "other"}], "nextPageToken": "2"},
            {"files": [{"id": "match", "sha256Checksum": digest}]},
            {"files": [{"id": "bad", "sha256Checksum": digest}]},
        ]
        payloads = iter([b"verified", b"corrupt"])
        def download(stream, request, chunksize):
            stream.write(next(payloads))
            reader = Mock()
            reader.next_chunk.return_value = (None, True)
            return reader
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            found = fetch_exact(service, download, root, "sample.zip", digest)
            self.assertEqual(found.read_bytes(), b"verified")
            api.get_media.assert_called_once_with(fileId="match", supportsAllDrives=True)
            with self.assertRaisesRegex(ValueError, "checksum"):
                fetch_exact(service, download, root, "second.zip", digest)
            self.assertFalse((root / "second.zip").exists())

    def test_private_backup_original(self):
        import hashlib
        from unittest.mock import patch
        import t87_drive

        data = b"X" * 2**21
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "backup.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("orig/pf.ws", bytes(len(data)))
                archive.writestr("game.sav", data)
                archive.writestr("orig/../../renamed.WS", data)
            self.assertIsNone(t87_drive.original_from_backup(path, root))
            with patch.object(t87_drive, "ORIGINAL", hashlib.sha256(data).hexdigest()):
                result = t87_drive.original_from_backup(path, root)
                self.assertEqual(result.read_bytes(), data)
                self.assertEqual(set(root.iterdir()), {path, root / "verified-original.ws"})

    def test_reject_mixed_base_before_track(self):
        import hashlib
        from unittest.mock import patch
        import rebuild_t87 as build

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws, base = root / "orig.ws", root / "patched.ws"
            ws.write_bytes(b"ab")
            with patch.object(build, "ORIGINAL", hashlib.sha256(b"ab").hexdigest()), \
                 patch.object(build, "T57", hashlib.sha256(b"abcd").hexdigest()):
                for expected, data in (("t57", b"wxyz"), ("t87", b"abcd")):
                    base.write_bytes(data)
                    args = ["rebuild", str(ws), str(base), "missing.bin", str(root / "out"),
                            "--expect-base", expected]
                    with patch("sys.argv", args), patch("sys.stderr") as stderr:
                        with self.assertRaises(SystemExit):
                            build.main()
                        self.assertIn("selected mode and base do not match", str(stderr.write.call_args))

    def test_recovery_selects_original_patch_among_increments(self):
        original = b"abcd"
        expanded = b"1234abcd"
        patch = make_ips(original, expanded)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            review = root / "review.zip"
            with zipfile.ZipFile(review, "w") as archive:
                archive.writestr("originals/T77-to-T85.ips", b"increment")
                archive.writestr("patches/original-to-T85.ips", patch)
            self.assertEqual(read_base(review, original), expanded)
            for name, data in (("base.ws", expanded), ("base.ips", patch)):
                source = root / name
                source.write_bytes(data)
                self.assertEqual(read_base(source, original), expanded)
            with zipfile.ZipFile(review, "a") as archive:
                archive.writestr("patches/original-to-T84.ips", patch)
            with self.assertRaisesRegex(ValueError, "separately"):
                read_base(review, original)

    def test_paving_coverage_excludes_hidden_and_offscreen_pixels(self):
        checked = np.ones((144, 224), dtype=bool)
        paving = (256, 204, 288, 207)
        self.assertEqual(
            region_coverage(checked, 64, 60, paving),
            {"checked": 0, "in_view": 0, "total": 96},
        )
        checked[140, 192:200] = False
        self.assertEqual(
            region_coverage(checked, 64, 64, paving),
            {"checked": 88, "in_view": 96, "total": 96},
        )
        self.assertEqual(
            region_coverage(checked, 48, 64, paving),
            {"checked": 48, "in_view": 48, "total": 96},
        )

    def test_stage_crops_stay_inside_the_registered_map(self):
        # Saturn background crops use the same 36 by 26 tile grid as the WS map.
        files = ("details", "spectators", "scenery-insets", "scenery-edges")
        for name in files:
            stages = json.loads(MATERIALS.with_name(f"{name}.json").read_text())
            for stage, regions in enumerate(stages):
                for region in regions:
                    for key in ("ws", "detail", "background"):
                        if key not in region:
                            continue
                        with self.subTest(stage=stage, region=region["name"], key=key):
                            x, y, right, bottom = region[key]
                            self.assertTrue(0 <= x < right <= 288)
                            self.assertTrue(0 <= y < bottom <= 208)

    def test_opaque_and_high_bits_round_trip(self):
        tile = np.arange(64, dtype="u1").reshape(8, 8) % 16
        encoded = np.frombuffer(encode_tile(tile), dtype="u1").reshape(8, 4, 1)
        planes = np.unpackbits(encoded, axis=2)
        decoded = (planes * (1 << np.arange(4))[None, :, None]).sum(axis=1)
        np.testing.assert_array_equal(decoded, tile)

    def test_flipped_instances_share_a_tile_without_reversing_the_drawing(self):
        pattern = np.arange(64, dtype="u1").reshape(8, 8) % 15 + 1
        colours = np.repeat(np.arange(16)[:, None], 3, axis=1)
        palettes = np.repeat(colours[None], 4, axis=0)
        target = colours[pattern]
        pending = {9: [(0, 0, 0, target, pattern), (0, 1, 0x4000, target, pattern)]}
        mapped = np.zeros((1, 2), dtype="u2")
        display = np.zeros((1, 2, 8, 8), dtype="u1")
        self.assertEqual(len(pack_static_cells(pending, palettes, mapped, display)), 32)
        self.assertEqual(mapped[0, 0], 0x2040)
        self.assertEqual(mapped[0, 1], 0x6040)
        np.testing.assert_array_equal(display[0, 0], pattern)
        np.testing.assert_array_equal(display[0, 1], display[0, 0][:, ::-1])

    def test_static_fit_keeps_animation_slots_and_handles_a_single_colour(self):
        primary = np.arange(48).reshape(4, 4, 3) % 16
        target = np.full((2, 8, 8, 3), [12, 0, 7], dtype="u1")
        rows = fit_palettes(target, primary, np.array([0, 1]))
        np.testing.assert_array_equal(rows[:, :4], primary[:, ::-1])
        np.testing.assert_array_equal(rows[:, 4], primary[:, 3])
        self.assertTrue(np.any(np.all(rows[:, 5:] == [12, 0, 7], axis=2)))

    def test_camera_edges_reusing_a_slot_have_distinct_source_patterns(self):
        rom = bytearray(0x140000 + 36)
        desc = bytearray(38)
        struct.pack_into("<H", desc, 27, 12)
        struct.pack_into("<3H", rom, 0x140000, 12 * 16, 18 * 16, 16)
        struct.pack_into("<3H", rom, 0x140012, 12 * 16, 27 * 16, 16)
        entries = np.full((1, 36), 8, dtype="<u2")
        entries[0, [0, 35]] = [0x400C, 0x800C]
        expected = entries.astype(int)
        expected[0, [0, 35]] = [18, 27]
        np.testing.assert_array_equal(
            stage_pattern_sources(rom, desc, entries), expected
        )
        entries[0, 17] = 12
        with self.assertRaisesRegex(ValueError, "no source"):
            stage_pattern_sources(rom, desc, entries)

    def test_actor_cells_are_column_major_and_zero_is_transparent(self):
        layout = struct.pack(
            ">HBBhhHHIII", 3, 2, 2, 0, 0, 2, 0, 0x60000000, 0x1A000000, 0x1A000080
        )
        art = bytes([0x11]) * 128 + bytes([0x22]) * 128
        palette = struct.pack(">16H", 0, 31, 31 << 10, *([0] * 13))
        chunks = [(0x106, art), (0x107, layout), (0x108, palette)]
        data = struct.pack(">II", len(chunks), 0) + b"".join(
            struct.pack(">II", key, len(block)) for key, block in chunks
        )
        data = data.ljust(2048, b"\0") + b"".join(
            block.ljust(2048, b"\0") for _, block in chunks
        )
        frame = stage_actors(data, {0})[0]
        self.assertEqual(frame.getpixel((0, 16)), (255, 0, 0, 255))
        self.assertEqual(frame.getpixel((16, 0)), (0, 0, 255, 255))
        self.assertEqual(frame.getpixel((0, 0))[3], 0)

    def test_actor_component_crop_preserves_alpha_when_mirrored(self):
        frame = Image.new("RGBA", (4, 1))
        pixels = [(10, 0, 0, 255), (20, 0, 0, 0), (30, 0, 0, 255), (40, 0, 0, 255)]
        frame.putdata(pixels)
        figure = {"name": "paired guests", "frame": 3, "crop": [1, 0, 3, 1], "flip_x": True}
        result = actor_sample(figure, {3: frame})
        np.testing.assert_array_equal(np.asarray(result)[0], [pixels[2], pixels[1]])
        with self.assertRaisesRegex(ValueError, "paired guests"):
            actor_sample({**figure, "crop": [1, 0, 5, 1]}, {3: frame})

    def test_spectator_swatches_survive_a_dominant_background(self):
        target = np.full((16, 16, 3), 7, dtype="u1")
        image = Image.new("RGBA", (2, 2))
        image.putpixel((0, 0), (34, 68, 153, 255))
        figures = [
            {
                "name": "guest",
                "frame": 0,
                "ws": [2, 2, 4, 4],
                "row": 2,
                "swatches": ["249"],
            }
        ]
        weights, fixed = spectator_colours(
            image, {0: image}, figures, np.zeros((16, 16), "u1"), target
        )
        np.testing.assert_array_equal(target[2, 2], [2, 4, 9])
        np.testing.assert_array_equal(target[3, 3], [7, 7, 7])
        tiles = (
            target.reshape(2, 8, 2, 8, 3).transpose(0, 2, 1, 3, 4).reshape(4, 8, 8, 3)
        )
        mass = weights.reshape(2, 8, 2, 8).transpose(0, 2, 1, 3).reshape(4, 8, 8)
        rows = fit_palettes(tiles, np.zeros((4, 4, 3)), np.zeros(4), mass, fixed)
        np.testing.assert_array_equal(rows[2, 5], [2, 4, 9])

    def test_foreground_guest_accents_override_feathered_scenery(self):
        target = np.zeros((8, 8, 3), dtype="u1")
        tones = np.full((8, 8), 4, dtype="u1")
        blue = Image.new("RGBA", (8, 8), (0, 0, 255, 255))
        red = Image.new("RGBA", (2, 2), (255, 0, 0, 255))
        records = [
            {"name": "window", "ws": [0, 0, 8, 8], "detail": [0, 0, 8, 8]},
            {
                "name": "guest",
                "ws": [3, 3, 5, 5],
                "frame": 0,
                "row": 1,
                "swatches": ["DDD"],
                "accents": [["DDD", 1, 0, 2]],
            },
        ]
        weights, fixed = spectator_colours(blue, {0: red}, records, tones, target)
        np.testing.assert_array_equal(target[0, 0], [0, 0, 5])
        np.testing.assert_array_equal(target[2, 2], [0, 0, 15])
        np.testing.assert_array_equal(target[3, 3], [15, 0, 0])
        np.testing.assert_array_equal(target[4, 3:5], [fixed[1, 5]] * 2)
        self.assertGreater(weights[4, 3], weights[3, 3])
        records[1]["accents"][0][3] = 3
        with self.assertRaisesRegex(ValueError, "invalid colour accent"):
            spectator_colours(blue, {0: red}, records, tones, target)

    def test_registered_detail_can_retain_saturn_shading(self):
        source = Image.new("RGBA", (8, 8), (85, 102, 119, 255))
        tones = np.zeros((8, 8), dtype="u1")
        tones[4, 4] = 7
        region = {"name": "coat", "ws": [0, 0, 8, 8], "detail": [0, 0, 8, 8]}
        default = np.zeros((8, 8, 3), dtype="u1")
        matched = default.copy()
        spectator_colours(source, {}, [region], tones, default)
        spectator_colours(source, {}, [{**region, "relief_scale": 0}], tones, matched)
        np.testing.assert_array_equal(matched[4, 4], [5, 6, 7])
        self.assertTrue((default[4, 4] > matched[4, 4]).all())

    def test_scenery_fit_preserves_flipped_shared_tiles_and_protected_pixels(self):
        mapped = np.array([[0x2040, 0x6040, 0x2041]], dtype="<u2")
        displayed = np.ones((1, 3, 8, 8), dtype="u1")
        palettes = np.zeros((4, 16, 3), dtype="u1")
        palettes[:, 1:] = [0, 0, 15]
        palettes[0, 2] = [4, 0, 12]
        palettes[1, 2] = [15, 0, 0]
        packed = bytearray(encode_tile(displayed[0, 0]) * 2)
        tones = np.zeros((8, 24), dtype="u1")
        reference = Image.new("RGBA", (24, 8), (255, 0, 0, 255))
        regions = [
            {"name": "rail", "ws": [0, 0, 8, 8], "detail": [0, 0, 8, 8]},
            {"name": "gate", "ws": [16, 0, 24, 8], "detail": [16, 0, 24, 8]},
        ]
        refine_scenery(reference, tones, regions, [{"ws": [18, 2, 20, 4]}],
                      mapped, displayed, palettes, packed)
        np.testing.assert_array_equal(mapped, [[0x2040, 0x6040, 0x2241]])
        np.testing.assert_array_equal(displayed[0, :2], 1)
        np.testing.assert_array_equal(displayed[0, 2, 2:4, 2:4], 1)
        self.assertEqual(displayed[0, 2, 5, 5], 2)
        self.assertEqual(packed[:32], encode_tile(displayed[0, 0]))
        self.assertEqual(packed[32:], encode_tile(displayed[0, 2]))

    def test_joint_row_and_index_fit_keeps_shared_neighbour(self):
        # Slot 2 preserves the neighbour in row 0 and is red only in row 1.
        # Neither changing the row nor changing indices alone can paint red.
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[1, 2] = [15, 0, 0]
        mapped = np.array([[0x6040, 0x2040]], dtype="<u2")
        shown = np.ones((1, 2, 8, 8), dtype="u1")
        packed = bytearray(encode_tile(shown[0, 0]))
        sample = Image.new("RGBA", (16, 8), (255, 0, 0, 255))
        region = {"ws": [0, 0, 8, 8], "detail": [0, 0, 8, 8],
                  "name": "paint", "fit_shared": True}
        refine_scenery(
            sample, np.zeros((8, 16), dtype="u1"), [region], [], mapped, shown,
            palettes, packed, np.array([[7, 7]]),
        )
        self.assertEqual(mapped.tolist(), [[0x6240, 0x2040]])
        self.assertEqual(shown[0, 0, 4, 4], 2)
        np.testing.assert_array_equal(palettes[0, shown[0, 1]], 0)
        self.assertEqual(packed, encode_tile(shown[0, 0, :, ::-1]))

    def test_scenery_reuses_only_an_existing_hole(self):
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[:, 2] = [15, 0, 0]
        sample = Image.new("RGBA", (16, 8), (255, 0, 0, 255))
        region = {"ws": [0, 0, 8, 8], "detail": [0, 0, 8, 8],
                  "name": "paint", "fit_shared": True}
        for tiles in (1, 2):
            mapped = np.array([[0x6040, 0x2040]], dtype="<u2")
            shown = np.ones((1, 2, 8, 8), dtype="u1")
            packed = bytearray(encode_tile(shown[0, 0]) * tiles)
            refine_scenery(
                sample, np.zeros((8, 16), dtype="u1"), [region],
                [{"name": "lock", "ws": [0, 0, 2, 8]}], mapped, shown,
                palettes, packed, np.array([[7, 7]]),
            )
            self.assertEqual(len(packed), 32 * tiles)
            self.assertEqual(mapped.tolist(), [[0x6040 + tiles - 1, 0x2040]])
            self.assertEqual(shown[0, 0, 4, 4], tiles)
            np.testing.assert_array_equal(shown[0, 0, :, :2], 1)
            np.testing.assert_array_equal(shown[0, 1], 1)
            self.assertEqual(packed[-32:], encode_tile(shown[0, 0, :, ::-1]))

    def test_actor_splits_a_flipped_shared_tile_behind_a_transparent_guest(self):
        mapped = np.array([[0x6040, 0x2040]], dtype="<u2")
        displayed = np.ones((1, 2, 8, 8), dtype="u1")
        packed = bytearray(encode_tile(displayed[0, 0]))
        palettes = np.zeros((4, 16, 3), dtype="u1")
        palettes[:, 2] = [15, 0, 0]
        actor = Image.new("RGBA", (8, 8))
        for x in (1, 2):
            actor.putpixel((x, 3), (255, 0, 0, 255))
        guest = Image.new("RGBA", (8, 8))
        guest.putpixel((2, 3), (0, 0, 0, 255))
        region = {"name": "actor", "frame": 1, "ws": [0, 0, 8, 8]}
        protected = [{"name": "guest", "frame": 2, "ws": region["ws"]}]
        refine_scenery(
            actor, np.zeros((8, 16), dtype="u1"), [region], protected, mapped,
            displayed, palettes, packed, np.array([[7, 7]]), {1: actor, 2: guest},
        )
        self.assertEqual(mapped.tolist(), [[0x6041, 0x2040]])
        expected = np.ones((8, 8), dtype="u1")
        expected[3, 1] = 2
        np.testing.assert_array_equal(displayed[0, 0], expected)
        np.testing.assert_array_equal(displayed[0, 1], 1)
        self.assertEqual(packed[32:], encode_tile(expected[:, ::-1]))

    def test_variant_reuse_respects_native_source_flip_and_protected_pixels(self):
        patterns = np.ones((3, 8, 8), dtype="u1")
        patterns[1, 1, 2] = 2
        patterns[2] = 2
        packed = bytearray().join(encode_tile(pattern) for pattern in patterns)
        mapped = np.array([[0x6040, 0x2041, 0x2042, 0x6040]], dtype="<u2")
        displayed = patterns[[0, 1, 2, 0]][None].copy()
        palettes = np.zeros((4, 16, 3), dtype=np.int16)
        palettes[:, 2] = [15, 0, 0]
        target = np.broadcast_to([15, 0, 0], (1, 4, 8, 8, 3))
        active = np.ones((1, 4, 8, 8), dtype=bool)
        active[:, 1:3] = False
        active[0, 3, 1, 5] = False
        reuse_native_variants(
            mapped, displayed, palettes, packed, np.array([[7, 7, 8, 7]]),
            target, active,
        )
        np.testing.assert_array_equal(mapped, [[0x6041, 0x2041, 0x2042, 0x6040]])
        np.testing.assert_array_equal(displayed[0, 0], patterns[1, :, ::-1])
        np.testing.assert_array_equal(displayed[0, 3], patterns[0])

    def test_reference_tint_keeps_native_contrast(self):
        tones = np.ones((16, 16), dtype="u1") * 3
        tones[6:10, 6:10] = 1
        image = Image.new("RGBA", (16, 16), (90, 140, 200, 255))
        result = registered_colours(
            image, [[0, 0, 0, 0]], tones, np.zeros((16, 16, 3), "u1")
        )
        self.assertGreater(result[0, 0, 2], result[0, 0, 0])
        self.assertTrue((result[8, 8] < result[0, 0]).all())


if __name__ == "__main__":
    unittest.main()
