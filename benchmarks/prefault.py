"""Select the experimental memory policy for a running guest's future recoveries."""
import argparse
import json
from pathlib import Path

RUN = Path("/run/virtax/vmm")


def policy(root, machine, action):
    matches = []
    for path in root.glob("*.lives"):
        try:
            state = json.loads(path.read_text())
        except FileNotFoundError:
            continue
        if state["machine"] == machine:
            matches.append((path.with_suffix(".prefault"), state))
    if len(matches) != 1:
        raise ValueError("provide the exact ID of one running machine")
    marker, state = matches[0]
    markers = {"on": marker, "overlap": marker.with_suffix(".overlap"), "balanced": marker.with_suffix(".balanced")}
    tag = f"nine-lives {machine}\n"
    for path in markers.values():
        if path.is_symlink():
            raise ValueError("unexpected marker symlink")
        if path.exists() and path.read_text() != tag:
            raise ValueError("marker belongs to another experiment")
    if action in markers:
        marker = markers[action]
        if any(p.exists() and p != marker for p in markers.values()):
            raise ValueError("turn the active policy off before switching")
        if action == "balanced" and state.get("balanced_supported") is not True:
            raise ValueError("current monitor lacks the balanced patch")
        if action == "overlap" and state.get("overlap_supported") is not True:
            raise ValueError("current monitor lacks the overlap patch")
        if "prefault_bytes" not in state:
            raise ValueError("current monitor lacks the experimental patch")
        if not marker.exists():
            with marker.open("x") as file:
                file.write(tag)
    elif action == "off":
        for path in markers.values():
            path.unlink(missing_ok=True)
    active = [name for name, p in markers.items() if p.is_file()]
    return dict(machine=machine, requested=bool(active), policies=active, life=state["life"],
                current_prefault_bytes=state.get("prefault_bytes"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("machine")
    parser.add_argument("action", choices=["on", "off", "status"])
    args = parser.parse_args()
    try:
        print(json.dumps(policy(RUN, args.machine, args.action)))
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
