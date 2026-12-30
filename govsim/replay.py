"""Check the coded rule against real outcomes, then replay other thresholds."""

from fractions import Fraction

from . import fetch, rule

THRESHOLDS = [Fraction(percent, 100) for percent in range(51, 81)]
LOVELACE_PER_ADA = 1_000_000


def records(loaded):
    """Turn stored actions into the values the rule needs."""
    result = []
    for item in loaded:
        action, summary = item["action"], item["summary"]
        closed_epoch = action["ratified_epoch"] or action["expired_epoch"]
        result.append({
            "id": action["proposal_id"],
            "tx": action["proposal_tx_hash"],
            "status": item["status"],
            "proposed_epoch": action["proposed_epoch"],
            "closed_epoch": closed_epoch,
            "last_voting_epoch": action["expiration"],
            "counted_epoch": summary["epoch_no"],
            "ada": sum(int(w["amount"]) for w in action["withdrawal"]) // LOVELACE_PER_ADA,
            "drep_yes_power": int(summary["drep_yes_vote_power"]),
            "drep_share": rule.drep_yes_share(
                int(summary["drep_yes_vote_power"]), int(summary["drep_no_vote_power"])),
            "committee_share": rule.committee_yes_share(
                summary["committee_yes_votes_cast"], summary["committee_abstain_votes_cast"]),
            "votes": item["votes"],
        })
    return result


def check(recs):
    """Return the actions whose real outcome the coded rule does not give."""
    return [
        r for r in recs
        if rule.ratifies(r["drep_share"], r["committee_share"]) != (r["status"] == "ratified")
    ]


def yes_power_from_votes(rec, epoch):
    """Add up the voting power of every DRep that voted yes, at one epoch."""
    power = fetch.drep_power(epoch)
    latest = {}
    for vote in sorted(rec["votes"], key=lambda v: v["block_time"]):
        if vote["voter_role"] == "DRep":
            latest[vote["voter_id"]] = vote["vote"]
    return sum(power.get(drep, 0) for drep, vote in latest.items() if vote == "Yes")


def cross_check(recs, tolerance=Fraction(1, 1000)):
    """Compare yes power rebuilt from single votes with the stored total.

    Returns, for each epoch offset tried, how many actions agree within the
    tolerance. Offset 0 is the epoch the totals were counted in; -1 is the
    epoch before it.
    """
    agree = {}
    for offset in (-1, 0):
        count = 0
        for r in recs:
            rebuilt = yes_power_from_votes(r, r["counted_epoch"] + offset)
            stored = r["drep_yes_power"]
            if stored == 0:
                count += rebuilt == 0
            elif abs(Fraction(rebuilt - stored, stored)) <= tolerance:
                count += 1
        agree[offset] = count
    return agree


def replay(recs, thresholds=THRESHOLDS):
    """For each DRep threshold, count the outcomes that would differ.

    Votes are held fixed. A ratified action closes as soon as it passes, so
    its share is the share when it closed. `open_longer` counts the ratified
    actions under the threshold that still had voting epochs left.
    """
    rows = []
    for threshold in thresholds:
        under = [
            r for r in recs
            if r["status"] == "ratified"
            and not rule.ratifies(r["drep_share"], r["committee_share"], drep_threshold=threshold)
        ]
        over = [
            r for r in recs
            if r["status"] == "expired"
            and rule.ratifies(r["drep_share"], r["committee_share"], drep_threshold=threshold)
        ]
        rows.append({
            "threshold": threshold,
            "ratified_under": len(under),
            "ratified_under_ada": sum(r["ada"] for r in under),
            "open_longer": sum(r["last_voting_epoch"] > r["closed_epoch"] for r in under),
            "ratified_under_groups": len({r["tx"] for r in under}),
            "expired_over": len(over),
            "expired_over_ada": sum(r["ada"] for r in over),
        })
    return rows
