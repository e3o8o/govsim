"""Fetch closed treasury withdrawals, their votes and DRep voting power.

Everything is stored under data/ so the replay runs without a network.
"""

import json
import time
from pathlib import Path

from . import koios

DATA = Path(__file__).resolve().parent.parent / "data"
ACTION_TYPE = "TreasuryWithdrawals"


def status_of(action):
    """Return how an action ended: ratified, expired, dropped or open."""
    if action["ratified_epoch"] is not None:
        return "ratified"
    if action["expired_epoch"] is not None:
        return "expired"
    if action["dropped_epoch"] is not None:
        return "dropped"
    return "open"


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=1, sort_keys=True) + "\n")


def _read(path):
    return json.loads(path.read_text())


def fetch_votes(action_id):
    """Return every vote cast on one action, oldest first.

    Koios's `vote_list` is used because its `proposal_votes` endpoint left
    out some votes when this was written (120 of 131 on one action).
    """
    return koios.get("vote_list", {
        "proposal_id": f"eq.{action_id}",
        "select": "voter_role,voter_id,vote,epoch_no,block_time",
        "order": "block_time.asc",
    })


def fetch(refresh=False, log=print):
    """Download the data the replay needs. Skip files that already exist."""
    actions_path = DATA / "actions.json"
    if refresh or not actions_path.exists():
        log("Fetching the list of governance actions")
        _write(actions_path, koios.get("proposal_list"))
        _write(DATA / "fetched.json", {"fetched_at_unix": int(time.time()), "source": koios.BASE})
    actions = _read(actions_path)

    closed = [
        a for a in actions
        if a["proposal_type"] == ACTION_TYPE and status_of(a) in ("ratified", "expired")
    ]
    epochs = set()
    for number, action in enumerate(closed, start=1):
        action_id = action["proposal_id"]
        summary_path = DATA / "summaries" / f"{action_id}.json"
        votes_path = DATA / "votes" / f"{action_id}.json"
        if refresh or not summary_path.exists():
            log(f"Fetching vote totals {number} of {len(closed)}")
            rows = koios.get("proposal_voting_summary", {"_proposal_id": action_id})
            _write(summary_path, rows[0])
        if refresh or not votes_path.exists():
            _write(votes_path, fetch_votes(action_id))
        epochs.add(_read(summary_path)["epoch_no"])

    for epoch in sorted(epochs):
        for wanted in (epoch - 1, epoch):
            power_path = DATA / "drep_power" / f"{wanted}.json"
            if refresh or not power_path.exists():
                log(f"Fetching DRep voting power for epoch {wanted}")
                rows = koios.get("drep_voting_power_history", {"_epoch_no": wanted})
                _write(power_path, {row["drep_id"]: row["amount"] for row in rows})
    return closed


def load():
    """Return the closed treasury withdrawals with their stored totals and votes."""
    actions = _read(DATA / "actions.json")
    loaded = []
    for action in actions:
        if action["proposal_type"] != ACTION_TYPE:
            continue
        status = status_of(action)
        if status not in ("ratified", "expired"):
            continue
        action_id = action["proposal_id"]
        loaded.append({
            "action": action,
            "status": status,
            "summary": _read(DATA / "summaries" / f"{action_id}.json"),
            "votes": _read(DATA / "votes" / f"{action_id}.json"),
        })
    return loaded


def drep_power(epoch):
    """Return each DRep's voting power in lovelace for one epoch."""
    return {drep: int(amount) for drep, amount in _read(DATA / "drep_power" / f"{epoch}.json").items()}
