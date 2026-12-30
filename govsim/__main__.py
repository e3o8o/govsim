"""Run the whole prototype: fetch if asked, check the rule, replay, write the report."""

import sys

from . import fetch, replay, report


def main(argv):
    refresh = "--fetch" in argv
    if refresh or not (fetch.DATA / "actions.json").exists():
        fetch.fetch(refresh=refresh)
    recs = replay.records(fetch.load())
    mismatches = replay.check(recs)
    agreement = replay.cross_check(recs)
    rows = replay.replay(recs)
    path = report.write(recs, mismatches, agreement, rows)
    print(f"Checked {len(recs)} closed treasury withdrawals: "
          f"{len(recs) - len(mismatches)} match the coded rule.")
    print(f"Report written to {path}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
