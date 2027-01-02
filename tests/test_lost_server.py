import json, subprocess, sys, unittest
from pathlib import Path

root = Path(__file__).parent.parent
sys.path.insert(0, str(root / "experiments/lost_server"))
import summary

evidence = root / "evidence/2027-01-02-lost-server"


class LostServer(unittest.TestCase):
    def test_every_turn_of_the_final_series_says_enough_to_be_believed(self):
        said, count = summary.turns(evidence / "final.jsonl"), 0
        for turn in said:
            count += turn["asked"]
            self.assertTrue(turn["ok"] and turn["same_connection"] and turn["same_process"], turn["turn"])
            self.assertEqual((turn["wrong"], turn["disk"]["bad"], turn["disk"]["sqlite"]), (0, 0, "ok"))
            self.assertEqual((turn["disk"]["lines"], turn["disk"]["rows"]), (count, count // 10))
            if turn["kind"] in ("reset", "panic", "cut"):
                self.assertNotEqual(turn["ran_on"], turn["runs_on"])
        self.assertEqual({turn["kind"] for turn in said}, set(summary.KINDS))

    def test_the_pages_say_what_the_series_showed(self):
        total = summary.totals(summary.turns(evidence / "final.jsonl"))
        for page in ("README.md", "docs/lost-server.md"):
            text = (root / page).read_text()
            self.assertIn(f"{total['good']} of {total['turns']}", text)
            self.assertIn(f"{total['asked']:,}", text)

    def test_a_disk_that_lost_a_line_is_seen(self):
        # verify.py is run in a machine on /var/account: here on a file of its own.
        import hashlib, sqlite3, tempfile
        with tempfile.TemporaryDirectory() as place:
            chain, lines = hashlib.sha256(), []
            for n in range(1, 31):
                chain.update(b"w%d\n" % n)
                lines.append(f"{n} w{n} {chain.hexdigest()}\n")
            base = sqlite3.connect(f"{place}/account.db")
            base.execute("CREATE TABLE said (count INTEGER PRIMARY KEY, hash TEXT)")
            base.commit()
            code = (root / "experiments/lost_server/verify.py").read_text().replace("/var/account", f"{place}/account").replace('open("/proc/sys/vm/drop_caches", "w").write("3")', "")
            for kept, bad in ((lines, False), (lines[:9] + ["\0" * 40 + "\n"] + lines[10:], True), (lines[:9] + lines[10:], True)):
                Path(f"{place}/account").write_text("".join(kept))
                done = subprocess.run([sys.executable, "-c", code], text=True, capture_output=True, check=True)
                self.assertEqual(json.loads(done.stdout)["bad"] > 0, bad)


if __name__ == "__main__":
    unittest.main()
