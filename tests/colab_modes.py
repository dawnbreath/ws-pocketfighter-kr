"""Exercise the published notebook with local git, fake Colab and generated data."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

from PIL import Image


class ColabTests(unittest.TestCase):
    def test_modes(self):
        cells = json.loads(Path("tools/T87.ipynb").read_text())["cells"]
        form, script = ("".join(c["source"]) for c in cells if c["cell_type"] == "code")
        for mode, expected, name in (
            ("T57 드라이브 시험판", "t57", "T57-paired-backdrops-preview.zip"),
            ("T76~T86 직접 선택", "t87", "T87-paired-backdrops-review.zip"),
            ("배경 비교만", None, "T87-paired-backdrops-maps.zip"),
        ):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                self.assertIn(mode, form)
                self.exercise(Path(tmp), script, mode, expected, name)

    def exercise(self, tmp, script, mode, expected, name):
        real_run = subprocess.run
        real_lookup = runpy.run_path
        data = bytes(2**21)
        track = tmp / "Pocket Fighter (Japan) (Track 01).bin"
        track.touch()

        def upload(target_dir):
            self.assertNotEqual(expected, "t57")
            folder = Path(target_dir)
            (folder / "original.ws").write_bytes(data)
            if expected:
                (folder / "base.ips").touch()

        def lookup(path):
            api = real_lookup(path)
            api["original_from_backup"].__globals__["ORIGINAL"] = hashlib.sha256(data).hexdigest()

            def fetch(service, reader, root, filename, digest):
                self.assertEqual(digest, api["T57_BACKUP"])
                with zipfile.ZipFile(root / filename, "w") as z:
                    z.writestr("orig/pf.ws", data)
                    z.writestr("test.sav", b"private")
                return root / filename

            api["fetch_exact"] = fetch
            return api

        def run(args, **kwargs):
            if args[0] == "git":
                local = [Path.cwd().as_uri() if str(a).startswith("https://") else a for a in args]
                return real_run(local, **kwargs)
            if args[1] == "tools/rebuild_t87.py":
                self.assertEqual(args[2].read_bytes(), data)
                self.assertEqual(args[3 + bool(expected)], track)
                if expected:
                    self.assertEqual(args[args.index("--expect-base") + 1], expected)
                else:
                    self.assertNotIn("--expect-base", args)
                out = args[4 + bool(expected)]
                out.mkdir()
                if expected:
                    dest = out / "T57-stage-preview" if expected == "t57" else out
                    dest.mkdir(exist_ok=True)
                    (dest / "sample.ips").touch()
                    (out / "boot-replay.json").write_text(json.dumps(dict(saved_after=120, replay_frames=60)))
                for private in ("test.ws", "test.sav", "test.bin"):
                    (out / private).touch()
                Image.new("RGB", (6, 2)).save(out / "detail.png")
                report = dict(eligible=1, improved=1, worse=0, t86_mae=5, t87_mae=3, image="detail.png")
                (out / "saturn-errors.json").write_text(json.dumps({"test": report}))
                (out / "changed-pixels.json").write_text('{"test":1}')
                lcd = dict(lcd_frames=64, restored=64, changed_by_stage={f"ST{i:02}": 1 for i in range(8)})
                (out / "isolated-lcd.json").write_text(json.dumps(lcd))
            return subprocess.CompletedProcess(args, 0)

        modules = {key: Mock() for key in ("google", "google.auth", "google.colab",
                   "googleapiclient", "googleapiclient.discovery", "googleapiclient.http",
                   "IPython", "IPython.display")}
        modules["google"].auth.default.return_value = (None, None)
        files = modules["google.colab"].files
        files.upload.side_effect = upload
        with patch.dict("sys.modules", modules), patch("subprocess.run", run), \
             patch("runpy.run_path", lookup), patch("builtins.print"):
            exec(compile(script.replace("/content", str(tmp)), "T87.ipynb", "exec"), {"mode": mode})
        files.download.assert_called_once()
        self.assertEqual(files.upload.call_count, int(expected != "t57"))
        bundle = Path(files.download.call_args.args[0])
        self.assertEqual(bundle.name, name)
        with zipfile.ZipFile(bundle) as archive:
            self.assertIn("test,1,1,5,3,1,0", archive.read("T87-review-ko.csv").decode("utf-8-sig"))
            self.assertFalse(any(p.endswith((".ws", ".sav", ".bin")) for p in archive.namelist()))
            self.assertEqual("boot-replay.json" in archive.namelist(), bool(expected))
            self.assertEqual(any(p.endswith(".ips") for p in archive.namelist()), bool(expected))


if __name__ == "__main__":
    unittest.main()
