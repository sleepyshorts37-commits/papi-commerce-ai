"""Validation locale stricte des preuves commerciales ; aucune collecte réseau."""
from __future__ import annotations

import ipaddress
import math
import re
from datetime import date, datetime
from typing import Any
from urllib.parse import urlsplit

EVIDENCE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,79}$")
CLAIM_TYPES = {
    "eligibility", "initial_cost", "commission", "fees", "payout_method",
    "payout_threshold", "payout_delay", "legal_identity", "product_compliance", "terms",
}
SOURCE_KINDS = {"official_terms", "official_help", "official_page", "regulator", "independent_secondary"}
STATUSES = {"unverified", "source_confirmed", "independently_corroborated", "contradicted", "expired", "rejected"}
SENSITIVE_KEYS = {"password", "token", "access_token", "secret", "otp", "pin", "cvv", "card_number"}
REQUIRED_FIELDS = {
    "evidence_id", "subject_id", "claim_type", "claim_value", "source_url",
    "source_publisher", "source_kind", "observed_at", "verification_status",
}
OPTIONAL_FIELDS = {"valid_until", "review_note"}


def _safe_value(value: Any) -> bool:
    if value is None or isinstance(value, (str, bool, int)):
        return True
    return isinstance(value, float) and math.isfinite(value)


def _contains_sensitive_key(value: Any) -> bool:
    if isinstance(value, dict):
        return any(str(key).casefold() in SENSITIVE_KEYS or _contains_sensitive_key(item)
                   for key, item in value.items())
    if isinstance(value, list):
        return any(_contains_sensitive_key(item) for item in value)
    return False


def validate_evidence(record: Any) -> list[str]:
    """Retourne des erreurs génériques sans réémettre les valeurs non fiables."""
    if not isinstance(record, dict):
        return ["La preuve doit être un objet."]
    errors: list[str] = []
    keys = set(record)
    if REQUIRED_FIELDS - keys:
        errors.append("Champs obligatoires manquants.")
    if keys - REQUIRED_FIELDS - OPTIONAL_FIELDS:
        errors.append("Champs non documentés interdits.")
    if _contains_sensitive_key(record):
        errors.append("Champ sensible interdit.")
    if not isinstance(record.get("evidence_id"), str) or not EVIDENCE_ID_RE.fullmatch(record.get("evidence_id", "")):
        errors.append("evidence_id invalide.")
    if not isinstance(record.get("subject_id"), str) or not EVIDENCE_ID_RE.fullmatch(record.get("subject_id", "")):
        errors.append("subject_id invalide.")
    if not isinstance(record.get("claim_type"), str) or record.get("claim_type") not in CLAIM_TYPES:
        errors.append("claim_type invalide.")
    if not _safe_value(record.get("claim_value")):
        errors.append("claim_value doit être une valeur JSON scalaire finie.")
    url = record.get("source_url")
    try:
        parsed = urlsplit(url) if isinstance(url, str) else None
        host = parsed.hostname.rstrip(".").casefold() if parsed and parsed.hostname else ""
        is_local = host in {"localhost", "localhost.localdomain"} or host.endswith(".localhost") or host.endswith(".local")
        try:
            is_local = is_local or (bool(host) and ipaddress.ip_address(host).is_global is False)
        except ValueError:
            pass
        if parsed is None or parsed.scheme != "https" or not host or parsed.username or parsed.password or is_local:
            errors.append("source_url doit être une URL HTTPS publique.")
    except ValueError:
        errors.append("source_url invalide.")
    if not isinstance(record.get("source_publisher"), str) or not record.get("source_publisher", "").strip():
        errors.append("source_publisher obligatoire.")
    if not isinstance(record.get("source_kind"), str) or record.get("source_kind") not in SOURCE_KINDS:
        errors.append("source_kind invalide.")
    observed = record.get("observed_at")
    try:
        parsed_date = datetime.fromisoformat(observed.replace("Z", "+00:00")) if isinstance(observed, str) else None
        if parsed_date is None or parsed_date.utcoffset() is None:
            errors.append("observed_at doit être une date ISO 8601 avec fuseau.")
    except ValueError:
        errors.append("observed_at invalide.")
    if "valid_until" in record:
        try:
            valid_until = date.fromisoformat(record["valid_until"])
            observed_dt = datetime.fromisoformat(observed.replace("Z", "+00:00")) if isinstance(observed, str) else None
            if observed_dt is not None and valid_until < observed_dt.date():
                errors.append("valid_until ne peut pas précéder observed_at.")
        except (TypeError, ValueError):
            errors.append("valid_until doit être une date ISO 8601.")
    if not isinstance(record.get("verification_status"), str) or record.get("verification_status") not in STATUSES:
        errors.append("verification_status invalide.")
    if "review_note" in record and not isinstance(record["review_note"], str):
        errors.append("review_note doit être textuel.")
    return errors


def aggregate_claim(required_claim: str, evidence: list[dict[str, Any]], *, as_of: date) -> str:
    """Agrégation fail-closed : toute contradiction ou expiration prévaut."""
    if required_claim not in CLAIM_TYPES:
        raise ValueError("Critère de preuve inconnu.")
    if not isinstance(evidence, list):
        raise ValueError("Liste de preuves invalide.")
    matching = [item for item in evidence if isinstance(item, dict) and item.get("claim_type") == required_claim]
    if not matching:
        return "missing"
    if any(validate_evidence(item) for item in matching):
        raise ValueError("Une preuve correspondante est invalide.")
    ids = [item["evidence_id"] for item in matching]
    if len(ids) != len(set(ids)):
        raise ValueError("Identifiants de preuve dupliqués.")
    statuses = {item.get("verification_status") for item in matching}
    values = {repr(item.get("claim_value")) for item in matching}
    if len(values) > 1:
        return "conflicting"
    if "contradicted" in statuses:
        return "conflicting"
    if any(item.get("valid_until") and date.fromisoformat(item["valid_until"]) < as_of for item in matching):
        return "expired"
    if "expired" in statuses:
        return "expired"
    if "rejected" in statuses:
        return "missing"
    if "unverified" in statuses:
        return "missing"
    if "source_confirmed" in statuses and "independently_corroborated" not in statuses:
        return "supported"
    if "independently_corroborated" in statuses:
        return "supported"
    return "missing"
