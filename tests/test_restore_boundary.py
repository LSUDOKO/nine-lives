"""A clean patch application can choose the wrong identical phase transition."""
from pathlib import Path
import sys
import unittest


def verify(source):
    transition = "crate::lives::settled();"
    if source.count(transition) != 1:
        raise ValueError("expected exactly one completed handoff")
    restore = source.split("async fn restore(", 1)[1].split("async fn ", 1)[0]
    sequence = [
        "let mut holding = lock(&shared.holding);",
        "let restored = shared.restore(",
        "return Err(status);",
        "held.phase = if paused",
        "shared.publish(&holding);",
        transition,
        "Ok(Response::new(reply))",
    ]
    for event in sequence:
        before, hit, restore = restore.partition(event)
        if not hit or "drop(holding)" in before:
            raise ValueError("missing or out-of-order restore event: " + event)


class RestoreBoundary(unittest.TestCase):
    def test_no_settle_in_start_or_error_path(self):
        body = """let mut holding = lock(&shared.holding);
        let restored = shared.restore(...);
        if let Err(status) = restored { return Err(status); }
        held.phase = if paused { ... };
        shared.publish(&holding);
        crate::lives::settled();
        Ok(Response::new(reply))"""
        prefix = "async fn start() {} async fn restore("
        verify(prefix + body)
        moved = body.replace("crate::lives::settled();", "")
        for candidate in ("crate::lives::settled();" + prefix + moved,
                          prefix + "crate::lives::settled();" + moved,
                          prefix + body.replace("shared.publish", "drop(holding); shared.publish")):
            with self.assertRaises(ValueError):
                verify(candidate)


if __name__ == "__main__":
    verify(Path(sys.argv[1]).read_text())
