"""Exercise the demo's actual parser without provisioning a server."""
from pathlib import Path
import subprocess
import sys
import unittest


class DemoRelease(unittest.TestCase):
    def test_help_release(self):
        script = (Path(__file__).resolve().parents[1] / "try").read_text()
        parser = script.split("out/virtax-vmm --help | python3 -c '", 1)[1].split("')", 1)[0]
        for version in ["0.1.25.", "0.1.30", "0.1.30-rc1", "0.1.30.1", "unknown",
                        "0.1.25.\nfor virtax 0.1.30."]:
            with self.subTest(version=version):
                result = subprocess.run([sys.executable, "-c", parser], text=True,
                                        input=f"Nine Lives, for virtax {version}\n",
                                        capture_output=True)
                if version in ("0.1.25.", "0.1.30"):
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(result.stdout.strip(), version.rstrip("."))
                else:
                    self.assertNotEqual(result.returncode, 0)
