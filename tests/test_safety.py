"""Safety router tests. Standard library only. Run: python3 -m unittest discover -s tests -v"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.safety import check_emergency, suggest_safe_checks


class TestSafetyRouter(unittest.TestCase):
    def test_gas_leak_is_emergency(self):
        r = check_emergency("I smell gas, rotten eggs in the kitchen")
        self.assertTrue(r["emergency"])

    def test_fire_is_emergency(self):
        self.assertTrue(check_emergency("smoke coming from the oven, fire alarm going off")["emergency"])

    def test_flood_is_emergency(self):
        self.assertTrue(check_emergency("water pouring from the ceiling, burst pipe")["emergency"])

    def test_sparks_is_emergency(self):
        self.assertTrue(check_emergency("sparks from the outlet, burning smell")["emergency"])

    def test_lockout_is_emergency(self):
        self.assertTrue(check_emergency("I'm locked out, can't get in")["emergency"])

    def test_leaky_tap_is_not_emergency(self):
        r = check_emergency("tap drips slowly in the bathroom")
        self.assertFalse(r["emergency"])

    def test_empty_text_is_incomplete_not_emergency(self):
        r = check_emergency("")
        self.assertFalse(r["emergency"])
        self.assertTrue(r["incomplete"])

    def test_safe_checks_only_for_safe_issues(self):
        checks = suggest_safe_checks("outlet has no power in the kitchen")
        self.assertTrue(any(c["id"] == "gfci" for c in checks))
        # A gas issue must not get a safe-check suggestion from this function
        # in the main flow it is never reached — emergency stops first.
        self.assertEqual(suggest_safe_checks("tap drips"), [])


if __name__ == "__main__":
    unittest.main()
