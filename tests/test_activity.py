import unittest

from govsim import activity, replay

EPOCH = activity.EPOCH_SECONDS


def at(epoch, offset=0):
    """A block time inside an epoch."""
    return activity.EPOCH_208_START + (epoch - 208) * EPOCH + 1000 + offset


def action(proposed, expiration, enacted=None, dropped=None):
    return {
        "block_time": at(proposed),
        "proposed_epoch": proposed,
        "expiration": expiration,
        "enacted_epoch": enacted,
        "dropped_epoch": dropped,
    }


# One action is open from epoch 500 to 600, so no epoch in the tests is dormant.
ALWAYS_OPEN = [action(500, 602)]


class EpochOf(unittest.TestCase):
    def test_epoch_208_starts_at_its_start_time(self):
        self.assertEqual(activity.epoch_of(activity.EPOCH_208_START), 208)
        self.assertEqual(activity.epoch_of(activity.EPOCH_208_START - 1), 207)


class ActiveDReps(unittest.TestCase):
    def test_a_drep_is_active_for_twenty_epochs_after_it_registers(self):
        active = activity.active_dreps([["a", "registered", at(510)]], [], ALWAYS_OPEN, 540)
        self.assertIn("a", active[530])
        self.assertNotIn("a", active[531])

    def test_a_vote_restarts_the_twenty_epochs(self):
        updates = [["a", "registered", at(510)]]
        votes = [["a", "x", "Yes", at(525)]]
        active = activity.active_dreps(updates, votes, ALWAYS_OPEN, 550)
        self.assertIn("a", active[545])
        self.assertNotIn("a", active[546])

    def test_a_vote_makes_an_inactive_drep_active_in_the_same_epoch(self):
        updates = [["a", "registered", at(510)]]
        votes = [["a", "x", "No", at(540)]]
        active = activity.active_dreps(updates, votes, ALWAYS_OPEN, 541)
        self.assertNotIn("a", active[539])
        self.assertIn("a", active[540])

    def test_a_retired_drep_counts_in_the_epoch_it_retires(self):
        updates = [["a", "registered", at(510)], ["a", "deregistered", at(515)]]
        active = activity.active_dreps(updates, [], ALWAYS_OPEN, 516)
        self.assertIn("a", active[515])
        self.assertNotIn("a", active[516])

    def test_dormant_epochs_do_not_count_against_a_drep(self):
        # Nothing is open in epochs 512 to 514. A new action arrives in 515.
        actions = [action(500, 513), action(515, 602)]
        active = activity.active_dreps([["a", "registered", at(510)]], [], actions, 540)
        self.assertIn("a", active[533])
        self.assertNotIn("a", active[534])


class RebuiltPowers(unittest.TestCase):
    def vote(self, drep, choice, time=0):
        return {"voter_role": "DRep", "voter_id": drep, "vote": choice, "block_time": time}

    def test_no_power_counts_no_votes_silent_active_dreps_and_no_confidence(self):
        power = {"drep1a": 10, "drep1b": 20, "drep1c": 30, "drep1d": 40,
                 "drep1e": 50, "drep_always_no_confidence": 5, "drep_always_abstain": 1000}
        votes = [self.vote("drep1a", "Yes"), self.vote("drep1b", "No"), self.vote("drep1c", "Abstain")]
        active = {"drep1a", "drep1b", "drep1c", "drep1d"}
        yes, no = replay.rebuilt_powers(votes, power, active)
        self.assertEqual(yes, 10)
        self.assertEqual(no, 20 + 40 + 5)

    def test_the_last_vote_of_a_drep_counts(self):
        power = {"drep1a": 10}
        votes = [self.vote("drep1a", "No", 1), self.vote("drep1a", "Yes", 2)]
        self.assertEqual(replay.rebuilt_powers(votes, power, {"drep1a"}), (10, 0))


if __name__ == "__main__":
    unittest.main()
