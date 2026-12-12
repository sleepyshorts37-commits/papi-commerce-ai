import json
import tempfile
import unittest
from pathlib import Path

from papi_core.evidence_history import append_observation, verify_history


def proof(**overrides):
    item = {
        "evidence_id": "evidence-01", "subject_id": "garmi-marketing",
        "claim_type": "payout_threshold", "claim_value": 5000,
        "source_url": "https://example.org/terms", "source_publisher": "Example",
        "source_kind": "official_terms", "observed_at": "2026-12-12T08:00:00Z",
        "verification_status": "source_confirmed",
    }
    item.update(overrides)
    return item


class EvidenceHistoryTests(unittest.TestCase):
    def test_appends_observations_without_overwriting(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.jsonl"
            append_observation(path, proof())
            append_observation(path, proof(evidence_id="evidence-02", claim_value=2000))
            history = verify_history(path)
            self.assertEqual(len(history), 2)
            self.assertEqual(history[0]["record"]["claim_value"], 5000)
            self.assertEqual(history[1]["record"]["claim_value"], 2000)
            self.assertEqual(history[1]["previous_hash"], history[0]["entry_hash"])

    def test_duplicate_observation_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.jsonl"
            append_observation(path, proof())
            with self.assertRaises(ValueError):
                append_observation(path, proof(claim_value=2000))

    def test_tampered_history_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.jsonl"
            append_observation(path, proof())
            entry = json.loads(path.read_text())
            entry["record"]["claim_value"] = 1
            path.write_text(json.dumps(entry) + "\\n")
            with self.assertRaises(ValueError):
                verify_history(path)

    def test_incomplete_trailing_line_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.jsonl"
            path.write_text("{")
            with self.assertRaises(ValueError):
                verify_history(path)


if __name__ == "__main__":
    unittest.main()
