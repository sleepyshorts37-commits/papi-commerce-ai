import unittest
from datetime import date
from papi_core.commercial_evidence import aggregate_claim, validate_evidence


def proof(**overrides):
    item = {
        "evidence_id": "evidence-01", "subject_id": "garmi-marketing",
        "claim_type": "payout_threshold", "claim_value": 5000,
        "source_url": "https://example.org/terms", "source_publisher": "Example",
        "source_kind": "official_terms", "observed_at": "2026-12-10T10:00:00Z",
        "verification_status": "source_confirmed",
    }
    item.update(overrides)
    return item


class CommercialEvidenceTests(unittest.TestCase):
    def test_valid_proof(self):
        self.assertEqual(validate_evidence(proof()), [])

    def test_http_and_unknown_fields_are_rejected(self):
        errors = validate_evidence(proof(source_url="http://example.org", private_note="x"))
        self.assertIn("source_url doit être une URL HTTPS publique.", errors)
        self.assertIn("Champs non documentés interdits.", errors)

    def test_naive_timestamp_is_rejected(self):
        self.assertTrue(any("fuseau" in error for error in validate_evidence(proof(observed_at="2026-12-10T10:00:00"))))

    def test_non_finite_claim_value_is_rejected(self):
        self.assertIn("claim_value doit être une valeur JSON scalaire finie.", validate_evidence(proof(claim_value=float("nan"))))

    def test_secret_like_key_is_rejected_without_echo(self):
        errors = validate_evidence(proof(claim_value={"access_token": "not-a-real-token"}))
        self.assertIn("Champ sensible interdit.", errors)
        self.assertNotIn("access_token", " ".join(errors))

    def test_conflicting_claims_remain_conflicting(self):
        items = [proof(), proof(evidence_id="evidence-02", claim_value=2000, verification_status="contradicted")]
        self.assertEqual(aggregate_claim("payout_threshold", items, as_of=date(2026, 12, 10)), "conflicting")

    def test_different_claim_values_conflict_even_without_manual_flag(self):
        items = [proof(), proof(evidence_id="evidence-02", claim_value=2000)]
        self.assertEqual(aggregate_claim("payout_threshold", items, as_of=date(2026, 12, 10)), "conflicting")

    def test_private_and_local_urls_are_rejected(self):
        for url in ("https://localhost/terms", "https://127.0.0.1/terms", "https://192.168.1.10/terms"):
            self.assertTrue(validate_evidence(proof(source_url=url)))

    def test_unhashable_control_fields_return_validation_errors(self):
        errors = validate_evidence(proof(claim_type=[], verification_status={}))
        self.assertTrue(errors)

    def test_duplicate_evidence_ids_are_rejected_by_aggregator(self):
        with self.assertRaises(ValueError):
            aggregate_claim("payout_threshold", [proof(), proof(claim_value=2000)], as_of=date(2026, 12, 10))

    def test_valid_until_cannot_precede_observation(self):
        errors = validate_evidence(proof(valid_until="2026-12-09"))
        self.assertTrue(any("précéder" in error for error in errors))

    def test_missing_claim_is_not_zero_or_supported(self):
        self.assertEqual(aggregate_claim("commission", [], as_of=date(2026, 12, 10)), "missing")

    def test_expired_proof_is_not_current(self):
        expired = proof(observed_at="2026-12-08T10:00:00Z", valid_until="2026-12-09")
        self.assertEqual(validate_evidence(expired), [])
        self.assertEqual(aggregate_claim("payout_threshold", [expired], as_of=date(2026, 12, 10)), "expired")


if __name__ == "__main__":
    unittest.main()
