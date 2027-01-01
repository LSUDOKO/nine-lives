from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import socket
import tempfile
import unittest

from prove.guest import ledger
from prove.replay import transfers


class Retry(unittest.TestCase):
    def test_both_ambiguous_outcomes_and_tampered_evidence(self):
        events = []
        def pause(number, action, phase):
            # Synthetic transitions test the verifier only.
            events.append(dict(number=number, action=action, phase=phase, life=number,
                               monitor=100+number, standstill_us=42))

        with tempfile.TemporaryDirectory() as folder, socket.create_server(("127.0.0.1", 0)) as server:
            path = Path(folder) / "ledger.db"
            with ThreadPoolExecutor(1) as pool:
                worker = pool.submit(ledger.serve, server, path, retries=True)
                result = ledger.observe(*server.getsockname(), pause)
                result["retries"] = ledger.retry_client(*server.getsockname(), pause, result)
                worker.result()
            self.assertEqual(ledger.snapshot(path)["balances"], [9099, 901])
        report = dict(server="a", observer="b", passed=True, result=result,
                      events=events[:6], retry_events=events[6:])
        self.assertEqual(transfers(report), 901)
        for i in range(4):
            for key in ("before", "receipts", "balances", "decisions", "life"):
                bad = deepcopy(report)
                row = bad["result"]["retries"][i]
                if key == "life":
                    bad["retry_events"][i]["life"] += 1
                elif key == "before":
                    row[key]["receipts"].pop()
                else:
                    row[key].pop()
                with self.subTest(i=i, key=key), self.assertRaises(ValueError):
                    transfers(bad)
