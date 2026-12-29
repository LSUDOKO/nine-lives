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
    if marker.is_symlink():
        raise ValueError("unexpected marker symlink")
    tag = f"nine-lives {machine}\n"
    if marker.exists() and marker.read_text() != tag:
        raise ValueError("marker belongs to another experiment")
    if action == "on":
        if "prefault_bytes" not in state:
            raise ValueError("current monitor lacks the experimental patch")
        if not marker.exists():
            with marker.open("x") as file:
                file.write(tag)
    elif action == "off":
        marker.unlink(missing_ok=True)
    return dict(machine=machine, requested=marker.is_file(), life=state["life"],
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
