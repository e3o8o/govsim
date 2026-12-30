"""Work out which DReps were active in each epoch.

A DRep stays active for DREP_ACTIVITY epochs after it registers, updates
its registration, or votes. Epochs with no governance action to vote on
are dormant and do not count against that time.

The ledger keeps one expiry epoch per DRep and one counter of dormant
epochs. This module replays the certificates, votes and actions in time
order to rebuild both.

Two details were set by comparing the result with Koios's vote totals,
because they are not visible in the data itself:

- An action stops keeping DReps awake VOTING_ENDS_BEFORE_EXPIRATION
  epochs before the `expiration` epoch that Koios reports.
- The active set for an epoch is taken at the end of that epoch. A DRep
  that retired during the epoch still counts in it, because its voting
  power is still in that epoch's distribution.
"""

EPOCH_208_START = 1596059091
EPOCH_SECONDS = 432000
DREP_ACTIVITY = 20
VOTING_ENDS_BEFORE_EXPIRATION = 2


def epoch_of(block_time):
    """Return the mainnet epoch a block time falls in."""
    return 208 + (block_time - EPOCH_208_START) // EPOCH_SECONDS


def open_epochs(actions):
    """Return the epochs in which at least one action keeps DReps awake."""
    result = set()
    for action in actions:
        last = action["expiration"] - VOTING_ENDS_BEFORE_EXPIRATION
        for closing in (action["enacted_epoch"], action["dropped_epoch"]):
            if closing is not None:
                last = min(last, closing - 1)
        result.update(range(action["proposed_epoch"], last + 1))
    return result


def active_dreps(updates, votes, actions, last_epoch):
    """Return {epoch: set of DRep ids active at the end of that epoch}.

    `updates` rows are [drep_id, action, block_time] and `votes` rows are
    [drep_id, action_id, vote, block_time]. `actions` is every governance
    action of every type.
    """
    events = [(time, 0, drep, kind) for drep, kind, time in updates]
    events += [(row[3], 1, row[0], "voted") for row in votes]
    events += [(action["block_time"], 2, None, "proposed") for action in actions]
    events.sort(key=lambda event: (event[0], event[1]))

    open_set = open_epochs(actions)
    expiry = {}
    dormant = 0
    result = {}
    position = 0
    start = epoch_of(events[0][0])

    for epoch in range(start, last_epoch + 1):
        if epoch > start and (epoch - 1) not in open_set:
            dormant += 1
        retired = {}
        while position < len(events) and epoch_of(events[position][0]) == epoch:
            _time, _order, drep, kind = events[position]
            position += 1
            if kind == "proposed":
                # A new action ends a dormant stretch: every DRep gets that time back.
                expiry = {d: until + dormant for d, until in expiry.items()}
                retired = {d: until + dormant for d, until in retired.items()}
                dormant = 0
            elif kind == "deregistered":
                if drep in expiry:
                    retired[drep] = expiry.pop(drep)
            elif kind in ("registered", "updated") or drep in expiry:
                expiry[drep] = epoch + DREP_ACTIVITY - dormant
        counted = dict(retired)
        counted.update(expiry)
        result[epoch] = {d for d, until in counted.items() if until + dormant >= epoch}
    return result
