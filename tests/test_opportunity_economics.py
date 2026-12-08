import unittest
from decimal import Decimal

from papi_core.opportunity_economics import (
    OpportunityEconomicsError,
    calculate_opportunity_economics,
)


def sample(**overrides):
    data = {
        "gross_revenue_xof": 25000,
        "direct_cost_xof": 4000,
        "platform_fee_xof": 1000,
        "payout_fee_xof": 500,
        "fx_fee_xof": 0,
        "other_mandatory_cost_xof": 500,
        "hours": "4",
    }
    data.update(overrides)
    return data


class OpportunityEconomicsTests(unittest.TestCase):
    def test_calculates_net_and_hourly_rate(self):
        result = calculate_opportunity_economics(sample())
        self.assertEqual(result["total_cost_xof"], 6000)
        self.assertEqual(result["net_contribution_xof"], 19000)
        self.assertEqual(result["net_hourly_rate_xof"], "4750.00")
        self.assertTrue(result["is_profitable_before_unassessed_taxes"])
        self.assertFalse(result["external_actions_enabled"])

    def test_negative_contribution_is_preserved(self):
        result = calculate_opportunity_economics(sample(gross_revenue_xof=1000))
        self.assertEqual(result["net_contribution_xof"], -5000)
        self.assertFalse(result["is_profitable_before_unassessed_taxes"])

    def test_zero_revenue_is_valid(self):
        result = calculate_opportunity_economics(sample(gross_revenue_xof=0))
        self.assertEqual(result["net_contribution_xof"], -6000)

    def test_missing_cost_is_not_assumed_zero(self):
        data = sample()
        del data["payout_fee_xof"]
        with self.assertRaises(OpportunityEconomicsError):
            calculate_opportunity_economics(data)

    def test_rejects_boolean_money(self):
        with self.assertRaises(OpportunityEconomicsError):
            calculate_opportunity_economics(sample(platform_fee_xof=True))

    def test_rejects_fractional_xof(self):
        with self.assertRaises(OpportunityEconomicsError):
            calculate_opportunity_economics(sample(direct_cost_xof=1.5))

    def test_rejects_undocumented_cost_fields_without_echoing_key(self):
        sensitive_key = "private_contact_+221770000000"
        with self.assertRaises(OpportunityEconomicsError) as caught:
            calculate_opportunity_economics(sample(**{sensitive_key: 2500}))
        self.assertNotIn(sensitive_key, str(caught.exception))

    def test_rejects_non_string_field_names(self):
        data = sample()
        data[1] = "unexpected"
        with self.assertRaises(OpportunityEconomicsError):
            calculate_opportunity_economics(data)

    def test_rejects_negative_cost(self):
        with self.assertRaises(OpportunityEconomicsError):
            calculate_opportunity_economics(sample(fx_fee_xof=-1))

    def test_rejects_non_finite_hours(self):
        for hours in ("NaN", "Infinity", float("inf")):
            with self.subTest(hours=hours), self.assertRaises(OpportunityEconomicsError):
                calculate_opportunity_economics(sample(hours=hours))

    def test_rejects_zero_hours(self):
        with self.assertRaises(OpportunityEconomicsError):
            calculate_opportunity_economics(sample(hours=0))

    def test_decimal_hours_are_supported(self):
        result = calculate_opportunity_economics(sample(hours=Decimal("2.5")))
        self.assertEqual(result["net_hourly_rate_xof"], "7600.00")


if __name__ == "__main__":
    unittest.main()
