import json
import tempfile
import unittest
from pathlib import Path

from papi_core.sales import SalesError, build_sales_report, load_sales, validate_sales


def empty_registry():
    return {
        "project": "PAPI COMMERCE AI",
        "prospects": [],
        "opportunities": [],
        "offers": [],
        "pipeline": [],
        "interactions": [],
    }


def valid_registry_with_all_collections():
    data = empty_registry()
    data["prospects"] = [{
        "id": "prospect-01",
        "name": "Demo",
        "source": "https://example.org",
        "segment": "B2B",
        "country": "SN",
        "status": "qualified",
        "priority": "normal",
        "last_verified": "2026-12-01",
        "opt_out": False,
        "notes": "Public business information only",
    }]
    data["opportunities"] = [{
        "id": "opportunity-01",
        "activity": "PAPI SERVICES",
        "problem": "Document workflow",
        "estimated_value_xof": 10000,
        "estimated_cost_xof": 2000,
        "confidence_pct": 50,
        "risk": "low",
        "expected_days_to_revenue": 30,
        "status": "identified",
        "notes": "Internal assessment",
    }]
    data["offers"] = [{
        "id": "offer-01",
        "activity": "PAPI SERVICES",
        "name": "Document service",
        "price_xof": 10000,
        "direct_cost_xof": 2000,
        "availability": "on_request",
        "supplier_source": "internal",
        "terms": "Draft terms",
        "status": "draft",
    }]
    data["pipeline"] = [{
        "id": "deal-01",
        "prospect_id": "prospect-01",
        "offer_id": "offer-01",
        "status": "discovery",
        "amount_xof": 10000,
        "probability_pct": 25,
        "next_action": "internal_review",
    }]
    data["interactions"] = [{
        "id": "interaction-01",
        "prospect_id": "prospect-01",
        "type": "note",
        "external_action": False,
        "approval_status": "not_required",
        "evidence": "Internal note",
        "notes": "No personal data",
        "created_at": "2026-12-01T08:00:00Z",
    }]
    return data


class SalesTests(unittest.TestCase):
    def test_empty_registry_is_valid(self):
        self.assertEqual(validate_sales(empty_registry()), [])

    def test_documented_fields_are_allowed_for_every_collection(self):
        self.assertEqual(validate_sales(valid_registry_with_all_collections()), [])

    def test_unknown_fields_are_rejected_in_every_collection(self):
        data = valid_registry_with_all_collections()
        for collection in ("prospects", "opportunities", "offers", "pipeline", "interactions"):
            data[collection][0]["unreviewed_metadata"] = "must not be accepted"
        errors = validate_sales(data)
        self.assertEqual(sum("champ(s) non autorisé(s)" in error for error in errors), 5)

    def test_sensitive_key_aliases_are_rejected_recursively(self):
        data = valid_registry_with_all_collections()
        data["prospects"][0]["unreviewed_metadata"] = {
            "contact": {"email_address": "placeholder@example.org"}
        }
        data["offers"][0]["unreviewed_metadata"] = {"api-key": "placeholder"}
        errors = validate_sales(data)
        self.assertTrue(any("Champ sensible" in error for error in errors))

    def test_optional_fields_follow_documented_types_and_lengths(self):
        data = valid_registry_with_all_collections()
        data["prospects"][0]["notes"] = {"not": "a string"}
        data["opportunities"][0]["expected_days_to_revenue"] = True
        data["interactions"][0]["external_action"] = "false"
        errors = validate_sales(data)
        self.assertTrue(any("notes doit être une chaîne" in error for error in errors))
        self.assertTrue(any("expected_days_to_revenue" in error for error in errors))
        self.assertTrue(any("external_action doit être booléen" in error for error in errors))

    def test_non_finite_numbers_are_rejected_in_numeric_fields(self):
        numeric_fields = {
            "opportunities": ("estimated_value_xof", "estimated_cost_xof", "confidence_pct"),
            "offers": ("price_xof", "direct_cost_xof"),
            "pipeline": ("amount_xof", "probability_pct"),
        }
        for collection, fields in numeric_fields.items():
            for field in fields:
                for value in (float("nan"), float("inf"), float("-inf")):
                    with self.subTest(collection=collection, field=field, value=value):
                        data = valid_registry_with_all_collections()
                        data[collection][0][field] = value
                        errors = validate_sales(data)
                        self.assertTrue(any(field in error for error in errors), errors)

    def test_loader_rejects_nonstandard_json_numeric_constants(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                data = valid_registry_with_all_collections()
                data["opportunities"][0]["estimated_value_xof"] = value
                path = Path(directory) / "sales.json"
                path.write_text(json.dumps(data, allow_nan=True), encoding="utf-8")
                with self.assertRaises(SalesError):
                    load_sales(path)

    def test_opt_out_must_be_respected(self):
        data = empty_registry()
        data["prospects"] = [{
            "id": "prospect-01",
            "name": "Demo",
            "source": "https://example.org",
            "status": "new",
            "opt_out": True,
        }]
        self.assertTrue(any("opted_out" in error for error in validate_sales(data)))

    def test_pipeline_requires_existing_references(self):
        data = empty_registry()
        data["pipeline"] = [{
            "id": "deal-01",
            "prospect_id": "prospect-01",
            "offer_id": "offer-01",
            "status": "lead",
            "amount_xof": 10000,
            "probability_pct": 25,
        }]
        errors = validate_sales(data)
        self.assertTrue(any("prospect inconnu" in error for error in errors))
        self.assertTrue(any("offre inconnue" in error for error in errors))

    def test_sensitive_fields_are_rejected(self):
        data = empty_registry()
        data["prospects"] = [{
            "id": "prospect-01",
            "name": "Demo",
            "source": "public",
            "status": "new",
            "access_token": "placeholder",
        }]
        self.assertTrue(any("sensible" in error for error in validate_sales(data)))

    def test_external_action_requires_approval_and_evidence(self):
        data = empty_registry()
        data["prospects"] = [{
            "id": "prospect-01",
            "name": "Demo",
            "source": "public",
            "status": "new",
        }]
        data["interactions"] = [{
            "id": "interaction-01",
            "prospect_id": "prospect-01",
            "type": "sent_verified",
            "external_action": True,
        }]
        errors = validate_sales(data)
        self.assertTrue(any("approbation" in error for error in errors))
        self.assertTrue(any("preuve" in error for error in errors))

    def test_report_calculates_margin_and_weighted_pipeline(self):
        data = empty_registry()
        data["prospects"] = [{
            "id": "prospect-01",
            "name": "Demo",
            "source": "public",
            "status": "qualified",
        }]
        data["offers"] = [{
            "id": "offer-01",
            "name": "Service",
            "activity": "PAPI SERVICES",
            "price_xof": 10000,
            "direct_cost_xof": 2000,
            "status": "active",
        }]
        data["pipeline"] = [{
            "id": "deal-01",
            "prospect_id": "prospect-01",
            "offer_id": "offer-01",
            "status": "proposal",
            "amount_xof": 10000,
            "probability_pct": 50,
        }]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sales.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            report = build_sales_report(path)
        self.assertEqual(report["active_offer_margin_xof"], 8000)
        self.assertEqual(report["pipeline_weighted_value_xof"], 5000)
        self.assertEqual(report["verified_revenue_xof"], 0)
        self.assertFalse(report["external_actions_enabled"])

    def test_invalid_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sales.json"
            path.write_text("{broken", encoding="utf-8")
            with self.assertRaises(SalesError):
                load_sales(path)


if __name__ == "__main__":
    unittest.main()
