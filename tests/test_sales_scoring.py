import copy
import unittest

from papi_core.sales_scoring import (
    HUMAN_CHECKS_REQUIRED,
    SalesScoringError,
    rank_opportunities,
    score_opportunity,
)


def opportunity(**overrides):
    item = {
        "id": "opportunity-01",
        "activity": "PAPI SERVICES",
        "problem": "Document workflow",
        "estimated_value_xof": 100000,
        "estimated_cost_xof": 20000,
        "confidence_pct": 60,
        "expected_days_to_revenue": 30,
        "risk": "Manual review required",
        "status": "identified",
    }
    item.update(overrides)
    return item


class SalesScoringTests(unittest.TestCase):
    def test_score_uses_documented_margin_time_and_confidence_weights(self):
        result = score_opportunity(opportunity())
        self.assertEqual(result["components"], {
            "margin_pct": 80.0,
            "time_pct": 50.0,
            "confidence_pct": 60.0,
        })
        self.assertEqual(result["score"], 67.5)
        self.assertEqual(result["estimated_margin_xof"], 80000)
        self.assertEqual(result["recommendation"], "review_next")

    def test_rank_is_deterministic_and_breaks_ties_by_id(self):
        first = opportunity(id="opportunity-b")
        second = opportunity(id="opportunity-a")
        result = rank_opportunities([first, second])
        self.assertEqual([item["id"] for item in result["items"]], [
            "opportunity-a", "opportunity-b"
        ])
        self.assertEqual([item["rank"] for item in result["items"]], [1, 2])

    def test_non_positive_margin_is_not_rankable(self):
        result = score_opportunity(opportunity(estimated_cost_xof=100000))
        self.assertFalse(result["rankable"])
        self.assertIsNone(result["rank"])
        self.assertEqual(result["recommendation"], "blocked_non_positive_margin")

    def test_terminal_status_is_not_rankable(self):
        for status in ("rejected", "won", "lost"):
            with self.subTest(status=status):
                result = score_opportunity(opportunity(status=status))
                self.assertFalse(result["rankable"])
                self.assertEqual(result["recommendation"], "closed_or_rejected")

    def test_non_finite_and_boolean_numeric_values_are_rejected(self):
        for field in ("estimated_value_xof", "estimated_cost_xof", "confidence_pct"):
            for value in (float("nan"), float("inf"), float("-inf"), True):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(SalesScoringError):
                        score_opportunity(opportunity(**{field: value}))

    def test_fractional_or_negative_xof_amounts_are_rejected(self):
        for field in ("estimated_value_xof", "estimated_cost_xof"):
            for value in (10.5, -1):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(SalesScoringError):
                        score_opportunity(opportunity(**{field: value}))

    def test_unhashable_activity_and_status_values_are_rejected(self):
        for field in ("activity", "status"):
            for value in ([], {}):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(SalesScoringError):
                        score_opportunity(opportunity(**{field: value}))

    def test_large_integer_margin_is_preserved_exactly(self):
        value = 10 ** 40 + 100
        result = score_opportunity(opportunity(
            estimated_value_xof=value,
            estimated_cost_xof=10 ** 40,
        ))
        self.assertEqual(result["estimated_margin_xof"], 100)

    def test_confidence_must_be_between_zero_and_one_hundred(self):
        for value in (-0.1, 100.1):
            with self.subTest(value=value):
                with self.assertRaises(SalesScoringError):
                    score_opportunity(opportunity(confidence_pct=value))

    def test_expected_days_must_be_a_non_negative_integer(self):
        for value in (True, -1, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(SalesScoringError):
                    score_opportunity(opportunity(expected_days_to_revenue=value))

    def test_invalid_status_activity_and_duplicate_ids_are_rejected(self):
        with self.assertRaises(SalesScoringError):
            score_opportunity(opportunity(status="unknown"))
        with self.assertRaises(SalesScoringError):
            score_opportunity(opportunity(activity="UNKNOWN"))
        with self.assertRaises(SalesScoringError):
            rank_opportunities([opportunity(), opportunity()])

    def test_risk_is_not_scored_and_always_requires_human_review(self):
        result = score_opportunity(opportunity(risk=""))
        self.assertFalse(result["risk_note_present"])
        self.assertTrue(result["risk_review_required"])
        self.assertTrue(result["human_review_required"])
        self.assertEqual(result["human_checks_required"], list(HUMAN_CHECKS_REQUIRED))
        with self.assertRaises(TypeError):
            HUMAN_CHECKS_REQUIRED[0] = "bypass"

    def test_result_never_authorizes_actions_or_changes_input(self):
        source = opportunity()
        before = copy.deepcopy(source)
        result = score_opportunity(source)
        self.assertEqual(source, before)
        self.assertFalse(result["decision_authority"])
        self.assertFalse(result["external_actions_enabled"])

    def test_empty_list_is_a_valid_read_only_report(self):
        result = rank_opportunities([])
        self.assertEqual(result["items"], [])
        self.assertEqual(result["mode"], "read_only_advisory")
        self.assertFalse(result["decision_authority"])
        self.assertFalse(result["external_actions_enabled"])

    def test_non_list_and_oversized_batches_are_rejected(self):
        with self.assertRaises(SalesScoringError):
            rank_opportunities({})
        with self.assertRaises(SalesScoringError):
            rank_opportunities([opportunity(id=f"opportunity-{index}") for index in range(1001)])


if __name__ == "__main__":
    unittest.main()
