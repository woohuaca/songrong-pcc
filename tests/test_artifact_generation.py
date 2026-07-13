from pathlib import Path
import json
import os
import shutil
import struct
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "red_skills/songrong-parent-child-communication"
SCRIPT = SKILL / "scripts/generate_artifacts.mjs"
EXAMPLE = ROOT / "examples/artifact-input-9-learning.json"
NODE = Path(os.environ.get("SONGRONG_NODE", shutil.which("node") or ""))
NODE_MODULES = Path(os.environ.get("SONGRONG_NODE_MODULES", ""))
CHROME = Path(
    os.environ.get(
        "SONGRONG_CHROME",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    )
)


def png_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise AssertionError(f"Not a PNG: {path}")
    return struct.unpack(">II", data[16:24])


class ArtifactGeneratorTests(unittest.TestCase):
    def test_generator_and_example_are_bundled(self):
        self.assertTrue(SCRIPT.is_file())
        self.assertTrue(EXAMPLE.is_file())

    @unittest.skipUnless(
        NODE.is_file() and NODE_MODULES.is_dir() and CHROME.is_file(),
        "workspace rendering runtime is unavailable",
    )
    def test_generates_and_validates_complete_attachment_set(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            completed = subprocess.run(
                [
                    str(NODE),
                    str(SCRIPT),
                    "--input",
                    str(EXAMPLE),
                    "--output",
                    str(output),
                    "--node-modules",
                    str(NODE_MODULES),
                    "--chrome",
                    str(CHROME),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(0, completed.returncode, completed.stderr)

            cards = sorted(output.glob("card-*.png"))
            self.assertEqual(7, len(cards))
            self.assertTrue(all(png_dimensions(card) == (1080, 1440) for card in cards))

            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual("passed", manifest["status"])
            self.assertEqual("songrong-symbiosis-path", manifest["visual_system"])
            self.assertEqual(4, manifest["pdf_pages"])
            self.assertEqual([], manifest["layout_issues"])
            self.assertEqual([], manifest["missing_text"])

            pdf = output / manifest["files"]["print_pdf"]
            workbook = output / manifest["files"]["schedule_xlsx"]
            self.assertTrue(pdf.is_file())
            self.assertGreater(pdf.stat().st_size, 10_000)
            self.assertTrue(workbook.is_file())
            self.assertEqual(b"PK", workbook.read_bytes()[:2])
            self.assertEqual([], list(output.glob("*.inspect.ndjson")))


if __name__ == "__main__":
    unittest.main()
