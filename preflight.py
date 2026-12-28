"""Inspect TinyTask+ JSON recordings without playing or printing their contents."""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

LIMIT = 16 * 1024 * 1024
LENGTH = {"m": 4, "s": 6, "d": 5, "u": 5, "kd": 3, "ku": 3}


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def inspect_macro(data):
    events = data.get("events") if isinstance(data, dict) else data
    if not isinstance(events, list) or not events:
        raise ValueError
    counts = Counter()
    held = set()
    last = 0
    for row in events:
        if not isinstance(row, list) or len(row) < 2:
            raise ValueError
        time, kind, *args = row
        if (not number(time) or time < last or not isinstance(kind, str)
                or LENGTH.get(kind) != len(row)):
            raise ValueError
        last = time
        if kind in ("kd", "ku"):
            key = args[0]
            if not isinstance(key, dict) or not any(
                isinstance(key.get(k), str) and key[k] for k in ("n", "c")
            ) and type(key.get("vk")) is not int:
                raise ValueError
            counts["keyboard"] += 1
            control = ("key", json.dumps(key, sort_keys=True))
        else:
            if not all(number(x) for x in (args if kind == "s" else args[:2])):
                raise ValueError
            counts["pointer"] += 1
            if kind in ("m", "s"):
                continue
            if not isinstance(args[2], str) or not args[2]:
                raise ValueError
            control = ("button", args[2])
        if kind in ("d", "kd"):
            held.add(control)  # key repeat can produce several downs
        elif control in held:
            held.remove(control)
        else:
            counts["unmatched"] += 1
    return dict(events=len(events), seconds=round(last, 3),
                keyboard_events=counts["keyboard"], pointer_events=counts["pointer"],
                unmatched_releases=counts["unmatched"], held_at_end=len(held),
                window_metadata=isinstance(data, dict) and "window" in data)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    args = parser.parse_args(argv)
    try:
        with args.recording.open("rb") as source:
            raw = source.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError
        result = inspect_macro(json.loads(raw))
    except (OSError, ValueError, OverflowError, RecursionError):
        print("Unreadable, unsupported or invalid recording (16 MiB maximum).", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result))
    else:
        for name, value in result.items():
            print(f"{name.replace('_', ' ')}: {value}")
        if result["keyboard_events"]:
            print("Review for typed secrets before sharing.")
        print("Pointer locations and timing may also be sensitive.")
    return int(bool(result["held_at_end"] or result["unmatched_releases"]
                    or result["keyboard_events"] or result["window_metadata"]))


def check_batch(paths):
    """Run every staged file and keep the highest exit status."""
    status = 0
    for index, path in enumerate(paths, 1):
        print(f"Recording {index} of {len(paths)}", flush=True)
        status = max(status, main(["--", path]))
    return status


if __name__ == "__main__":
    if sys.argv[1:3] == ["--batch", "--"]:
        sys.exit(check_batch(sys.argv[3:]))
    sys.exit(main())
