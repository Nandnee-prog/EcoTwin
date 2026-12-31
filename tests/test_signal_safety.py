"""Tests for signal transition safety and SUMO tlLogic auditing."""

from __future__ import annotations

import unittest

from rl.config import DEFAULT_JUNCTION_CONFIGS
from rl.signal_safety import SafeSignalTransitionManager, audit_junction_safety


class TestSignalSafety(unittest.TestCase):
    def test_a1_detects_link_index_6_always_green(self) -> None:
        report = audit_junction_safety(DEFAULT_JUNCTION_CONFIGS["A1"])
        self.assertIn(6, report.always_green_link_indices)
        self.assertFalse(report.is_fully_verified)

    def test_b0_and_c1_detect_always_green_links(self) -> None:
        self.assertIn(3, audit_junction_safety(DEFAULT_JUNCTION_CONFIGS["B0"]).always_green_link_indices)
        self.assertIn(0, audit_junction_safety(DEFAULT_JUNCTION_CONFIGS["C1"]).always_green_link_indices)

    def test_b1_has_no_always_green_links(self) -> None:
        report = audit_junction_safety(DEFAULT_JUNCTION_CONFIGS["B1"])
        self.assertTrue(report.is_fully_verified)

    def test_yellow_clearance_and_min_green_enforced(self) -> None:
        mgr = SafeSignalTransitionManager(DEFAULT_JUNCTION_CONFIGS["A1"])
        mgr.reset(initial_action=0)
        self.assertEqual(mgr.current_phase, 0)

        # Immediately requesting switch before min_green=5s must be blocked
        phase, started = mgr.request_action(1)
        self.assertFalse(started)
        self.assertEqual(phase, 0)
        self.assertEqual(mgr.switches_blocked_min_green, 1)

        # Advance 5s to satisfy min green, then request switch -> must enter yellow phase 1
        mgr.advance_time(5.0)
        phase, started = mgr.request_action(1)
        self.assertTrue(started)
        self.assertEqual(phase, 1)
        self.assertTrue(mgr.is_in_yellow)

        # After 2s yellow is still active; after 3s it completes to green phase 2
        mgr.advance_time(2.0)
        self.assertEqual(mgr.current_phase, 1)
        mgr.advance_time(1.0)
        self.assertEqual(mgr.current_phase, 2)
        self.assertFalse(mgr.is_in_yellow)
        self.assertEqual(mgr.switches_completed, 1)

    def test_cannot_directly_request_yellow_phase(self) -> None:
        mgr = SafeSignalTransitionManager(DEFAULT_JUNCTION_CONFIGS["A1"])
        mgr.reset()
        with self.assertRaises(ValueError):
            mgr.request_action(2)


if __name__ == "__main__":
    unittest.main()
