"""Check the coded rule against real outcomes, then replay other thresholds."""

from fractions import Fraction

from . import activity, fetch, rule

THRESHOLDS = [Fraction(percent, 100) for percent in range(51, 81)]
LOVELACE_PER_ADA = 1_000_000
NO_CONFIDENCE = "drep_always_no_confidence"


def latest_drep_votes(votes):
    """Return each DRep's last vote on one action."""
    latest = {}
    for vote in sorted(votes, key=lambda v: v["block_time"]):
        if vote["voter_role"] == "DRep":
            latest[vote["voter_id"]] = vote["vote"]
    return latest


def rebuilt_powers(votes, power, active):
    """Rebuild one action's DRep yes power and no power from single votes.

    Yes power is the power of every DRep whose last vote is yes. No power is
    the no-confidence option plus every active DRep whose last vote is no or
    that did not vote. DReps that abstained and inactive DReps are left out.
    """
    latest = latest_drep_votes(votes)
    yes = sum(power.get(drep, 0) for drep, vote in latest.items() if vote == "Yes")
    no = power.get(NO_CONFIDENCE, 0) + sum(
        amount for drep, amount in power.items()
        if drep.startswith("drep1") and drep in active
        and latest.get(drep) not in ("Yes", "Abstain")
    )
    return yes, no


def records(loaded):
    """Turn stored actions into the values the rule needs."""
    last_epoch = max(item["summary"]["epoch_no"] for item in loaded)
    active = activity.active_dreps(
        fetch.drep_updates(), fetch.drep_votes(), fetch.all_actions(), last_epoch)
    result = []
    for item in loaded:
        action, summary = item["action"], item["summary"]
        counted_epoch = summary["epoch_no"]
        yes, no = rebuilt_powers(
            item["votes"], fetch.drep_power(counted_epoch), active[counted_epoch])
        result.append({
            "id": action["proposal_id"],
            "tx": action["proposal_tx_hash"],
            "status": item["status"],
            "proposed_epoch": action["proposed_epoch"],
            "closed_epoch": action["ratified_epoch"] or action["expired_epoch"],
            "last_voting_epoch": action["expiration"],
            "counted_epoch": counted_epoch,
            "ada": sum(int(w["amount"]) for w in action["withdrawal"]) // LOVELACE_PER_ADA,
            "drep_yes_power": yes,
            "drep_no_power": no,
            "drep_share": rule.drep_yes_share(yes, no),
            "koios_yes_power": int(summary["drep_yes_vote_power"]),
            "koios_no_power": int(summary["drep_no_vote_power"]),
            "committee_share": rule.committee_yes_share(
                summary["committee_yes_votes_cast"], summary["committee_abstain_votes_cast"]),
        })
    return result


def check(recs):
    """Return the actions whose real outcome the coded rule does not give."""
    return [
        r for r in recs
        if rule.ratifies(r["drep_share"], r["committee_share"]) != (r["status"] == "ratified")
    ]


def _agrees(rebuilt, stored, tolerance):
    if stored == 0:
        return rebuilt == 0
    return abs(Fraction(rebuilt - stored, stored)) <= tolerance


def cross_check(recs, tolerance=Fraction(1, 1000)):
    """Compare the rebuilt powers and shares with Koios's own totals."""
    gaps = [
        abs(r["drep_share"] - rule.drep_yes_share(r["koios_yes_power"], r["koios_no_power"]))
        for r in recs
    ]
    no_gaps = [
        abs(Fraction(r["drep_no_power"] - r["koios_no_power"], r["koios_no_power"]))
        for r in recs if r["koios_no_power"]
    ]
    return {
        "yes": sum(_agrees(r["drep_yes_power"], r["koios_yes_power"], tolerance) for r in recs),
        "no": sum(_agrees(r["drep_no_power"], r["koios_no_power"], tolerance) for r in recs),
        "largest_no_gap": max(no_gaps),
        "largest_share_gap": max(gaps),
    }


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
