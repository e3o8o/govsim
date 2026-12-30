import unittest
from fractions import Fraction

from govsim import rule


class DRepShare(unittest.TestCase):
    def test_share_is_yes_over_yes_and_no(self):
        self.assertEqual(rule.drep_yes_share(67, 33), Fraction(67, 100))

    def test_no_deciding_power_gives_zero(self):
        self.assertEqual(rule.drep_yes_share(0, 0), 0)


class CommitteeShare(unittest.TestCase):
    def test_members_that_did_not_vote_count_as_no(self):
        self.assertEqual(rule.committee_yes_share(5, 0), Fraction(5, 7))

    def test_abstentions_are_left_out(self):
        self.assertEqual(rule.committee_yes_share(5, 2), 1)

    def test_all_abstain_gives_zero(self):
        self.assertEqual(rule.committee_yes_share(0, 7), 0)


class Ratifies(unittest.TestCase):
    def test_exact_thresholds_pass(self):
        self.assertTrue(rule.ratifies(Fraction(67, 100), Fraction(2, 3)))

    def test_just_under_the_drep_threshold_fails(self):
        self.assertFalse(rule.ratifies(Fraction(6699, 10000), Fraction(1)))

    def test_committee_can_stop_a_supported_action(self):
        self.assertFalse(rule.ratifies(Fraction(7031, 10000), Fraction(2, 7)))

    def test_other_drep_threshold(self):
        share = Fraction(70, 100)
        self.assertTrue(rule.ratifies(share, Fraction(1)))
        self.assertFalse(rule.ratifies(share, Fraction(1), drep_threshold=Fraction(75, 100)))


if __name__ == "__main__":
    unittest.main()
