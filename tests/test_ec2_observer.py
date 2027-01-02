"""Check that the external observer refuses unverifiable host changes."""

import unittest
from unittest.mock import patch

from experiments.pg_chain import ec2


class Observer(unittest.TestCase):
    def test_inventory_matches_all_five_workers(self):
        ids = {node: f"i-{i:017x}" for i, node in enumerate(ec2.NODES)}
        found = {
            instance: ("running", f"192.0.2.{i}")
            for i, instance in enumerate(ids.values())
        }
        table = "\n".join(f"{node} worker {found[i][1]}" for node, i in ids.items())
        with (
            patch.object(ec2, "describe", return_value=found),
            patch.object(ec2, "vx", return_value=table),
            patch.object(ec2, "ssh", side_effect=lambda node, command: ids[node]),
        ):
            self.assertEqual(ec2.inventory(), ids)
            found[ids["pg2"]] = ("running", "192.0.2.78")
            with self.assertRaises(RuntimeError):
                ec2.inventory()
            ids["pg1"] = ids["pg2"]
            with self.assertRaises(RuntimeError):
                ec2.inventory()

    def test_reboot_does_not_count(self):
        ids = {"pg1": "i-0123456789abcdef0"}

        def state(value):
            return {ids["pg1"]: (value, None)}

        with (
            patch.object(ec2, "holder", return_value=[123]),
            patch.object(
                ec2,
                "describe",
                side_effect=[
                    state(s)
                    for s in (
                        "running",
                        "stopped",
                        "running",
                        "shutting-down",
                        "shutting-down",
                        "terminated",
                    )
                ],
            ),
        ):
            with self.assertRaises(RuntimeError):
                ec2.observe("pg1", ids)
            self.assertEqual(ec2.observe("pg1", ids)["instance"], ids["pg1"])
            self.assertFalse(ec2.terminated("pg1", ids))
            self.assertTrue(ec2.terminated("pg1", ids))
