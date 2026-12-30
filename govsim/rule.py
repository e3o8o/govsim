"""The ratification rule for a treasury withdrawal.

A treasury withdrawal is ratified when both hold:

- DReps: yes power divided by yes power plus no power is at least the
  DRep threshold. Power that abstains and power held by inactive DReps is
  left out. Active DReps that did not vote count as no.
- Constitutional Committee: yes votes divided by members that did not
  abstain is at least the committee threshold. Members that did not vote
  count as no.

Stake pool operators do not vote on treasury withdrawals.
"""

from fractions import Fraction

DREP_THRESHOLD = Fraction(67, 100)
COMMITTEE_THRESHOLD = Fraction(2, 3)
COMMITTEE_SIZE = 7


def drep_yes_share(yes_power, no_power):
    """Share of deciding DRep power that voted yes. Both powers in lovelace."""
    total = yes_power + no_power
    if total == 0:
        return Fraction(0)
    return Fraction(yes_power, total)


def committee_yes_share(yes_votes, abstain_votes, size=COMMITTEE_SIZE):
    """Share of committee members that voted yes, leaving out abstentions."""
    deciding = size - abstain_votes
    if deciding <= 0:
        return Fraction(0)
    return Fraction(yes_votes, deciding)


def ratifies(drep_share, committee_share,
             drep_threshold=DREP_THRESHOLD, committee_threshold=COMMITTEE_THRESHOLD):
    """True when both bodies reach their thresholds."""
    return drep_share >= drep_threshold and committee_share >= committee_threshold
