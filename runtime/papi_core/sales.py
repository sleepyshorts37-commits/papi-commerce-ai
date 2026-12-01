"""Registre commercial local : validation et rapports, sans prospection externe."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SALES_FILE = ROOT / "data" / "sales.json"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,79}$")
STATUSES = {
    "prospect": {"new", "qualified", "contact_prepared", "contacted", "replied", "customer", "lost", "opted_out"},
    "opportunity": {"identified", "assessing", "approved_for_pilot", "rejected", "won", "lost"},
    "offer": {"draft", "active", "paused", "retired"},
    "deal": {"lead", "discovery", "proposal", "negotiation", "won", "lost"},
    "interaction": {"note", "draft_prepared", "approval_requested", "approved", "sent_verified", "response_logged"},
}
ACTIVITIES = {
    "PAPI MARKET",
    "PAPI DROPSHIPPING",
    "PAPI AFFILIATION",
    "PAPI FREELANCE",
    "PAPI SERVICES",
    "PAPI BUSINESS PARTNERS",
}
COLLECTION_FIELDS = {
    "prospects": {
        "id", "name", "source", "segment", "country", "status",
        "priority", "last_verified", "opt_out", "notes",
    },
    "opportunities": {
        "id", "activity", "problem", "estimated_value_xof", "estimated_cost_xof",
        "confidence_pct", "risk", "expected_days_to_revenue", "status", "notes",
    },
    "offers": {
        "id", "activity", "name", "price_xof", "direct_cost_xof",
        "availability", "supplier_source", "terms", "status",
    },
    "pipeline": {
        "id", "prospect_id", "offer_id", "status", "amount_xof",
        "probability_pct", "next_action",
    },
    "interactions": {
        "id", "prospect_id", "type", "external_action",
        "approval_status", "evidence", "notes", "created_at",
    },
}
# Keys are compared after removing punctuation and case distinctions. This is
# a structural guardrail, not semantic inspection of free-text values.
SENSITIVE_KEYS = {
    "password", "passwd", "token", "accesstoken", "refreshtoken",
    "clientsecret", "secret", "secretkey", "apikey", "privatekey",
    "otp", "pin", "cvv", "cardnumber", "cardholder", "authorization",
    "cookie", "session", "credential", "credentials",
    "email", "emailaddress", "contactemail", "privateemail",
    "phone", "phonenumber", "contactphone", "privatephone",
    "telephone", "mobile", "address", "street", "postalcode",
    "iban", "bankaccount", "accountnumber", "ssn", "nationalid",
    "dateofbirth", "dob",
}


STRING_FIELD_LIMITS = {
    "prospects": {
        "name": 200, "source": 2048, "segment": 120, "country": 100,
        "priority": 32, "last_verified": 64, "notes": 1000,
    },
    "opportunities": {"problem": 1000, "risk": 500, "notes": 1000},
    "offers": {
        "name": 200, "availability": 200, "supplier_source": 2048, "terms": 2000,
    },
    "pipeline": {"next_action": 500},
    "interactions": {
        "approval_status": 40, "evidence": 2048, "notes": 1000, "created_at": 64,
    },
}


class SalesError(ValueError):
    """Données commerciales invalides."""


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_id(value: Any) -> bool:
    return isinstance(value, str) and bool(ID_RE.fullmatch(value))


def _is_finite_number(value: Any) -> bool:
    """Accept JSON numeric values, but never booleans or non-finite floats."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and (not isinstance(value, float) or math.isfinite(value))
    )


def _normalized_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value).casefold())


def _contains_sensitive_key(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            _normalized_key(key) in SENSITIVE_KEYS or _contains_sensitive_key(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_contains_sensitive_key(item) for item in value)
    return False


def validate_sales(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    collections = ("prospects", "opportunities", "offers", "pipeline", "interactions")
    if not isinstance(data, dict):
        return ["Le registre commercial doit être un objet."]
    if data.get("project") != "PAPI COMMERCE AI":
        errors.append("project doit être PAPI COMMERCE AI.")
    if set(data) - {"project", *collections}:
        errors.append("Le registre contient des sections inconnues.")
    if _contains_sensitive_key(data):
        errors.append("Champ sensible interdit dans le registre.")

    seen = {name: set() for name in collections}
    for name in collections:
        records = data.get(name)
        if not isinstance(records, list):
            errors.append(f"{name} doit être une liste.")
            continue
        for index, item in enumerate(records):
            label = f"{name}[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{label} doit être un objet.")
                continue

            if set(item) - COLLECTION_FIELDS[name]:
                errors.append(f"{label}: champ(s) non autorisé(s).")
            for field, maximum in STRING_FIELD_LIMITS[name].items():
                if field in item and (
                    not isinstance(item[field], str) or len(item[field]) > maximum
                ):
                    errors.append(f"{label}: {field} doit être une chaîne de longueur valide.")
            if name == "opportunities" and "expected_days_to_revenue" in item:
                days = item["expected_days_to_revenue"]
                if isinstance(days, bool) or not isinstance(days, int) or days < 0:
                    errors.append(f"{label}: expected_days_to_revenue doit être un entier positif ou nul.")
            if name == "interactions" and "external_action" in item:
                if not isinstance(item["external_action"], bool):
                    errors.append(f"{label}: external_action doit être booléen.")

            record_id = item.get("id")
            if not _valid_id(record_id):
                errors.append(f"{label}: identifiant invalide.")
            elif record_id in seen[name]:
                errors.append(f"{label}: identifiant dupliqué.")
            else:
                seen[name].add(record_id)

            if name == "prospects":
                if not _nonempty(item.get("name")) or not _nonempty(item.get("source")):
                    errors.append(f"{label}: name et source publique obligatoires.")
                if item.get("status") not in STATUSES["prospect"]:
                    errors.append(f"{label}: statut prospect invalide.")
                if not isinstance(item.get("opt_out", False), bool):
                    errors.append(f"{label}: opt_out doit être booléen.")
                if item.get("opt_out") and item.get("status") != "opted_out":
                    errors.append(f"{label}: opt_out impose le statut opted_out.")

            elif name == "opportunities":
                if item.get("activity") not in ACTIVITIES or not _nonempty(item.get("problem")):
                    errors.append(f"{label}: activité ou problème invalide.")
                if item.get("status") not in STATUSES["opportunity"]:
                    errors.append(f"{label}: statut opportunité invalide.")
                for field in ("estimated_value_xof", "estimated_cost_xof", "confidence_pct"):
                    value = item.get(field)
                    if not _is_finite_number(value) or value < 0:
                        errors.append(f"{label}: {field} doit être positif ou nul.")
                confidence = item.get("confidence_pct")
                if _is_finite_number(confidence) and confidence > 100:
                    errors.append(f"{label}: confidence_pct ne peut dépasser 100.")

            elif name == "offers":
                if item.get("activity") not in ACTIVITIES or not _nonempty(item.get("name")):
                    errors.append(f"{label}: activité ou nom d'offre invalide.")
                if item.get("status") not in STATUSES["offer"]:
                    errors.append(f"{label}: statut offre invalide.")
                for field in ("price_xof", "direct_cost_xof"):
                    value = item.get(field)
                    if not _is_finite_number(value) or value < 0:
                        errors.append(f"{label}: {field} doit être positif ou nul.")

            elif name == "pipeline":
                if not _valid_id(item.get("prospect_id")) or not _valid_id(item.get("offer_id")):
                    errors.append(f"{label}: prospect_id et offer_id invalides.")
                if item.get("status") not in STATUSES["deal"]:
                    errors.append(f"{label}: étape de vente invalide.")
                amount = item.get("amount_xof")
                probability = item.get("probability_pct")
                if not _is_finite_number(amount) or amount < 0:
                    errors.append(f"{label}: amount_xof invalide.")
                if not _is_finite_number(probability) or not 0 <= probability <= 100:
                    errors.append(f"{label}: probability_pct doit être entre 0 et 100.")

            elif name == "interactions":
                if not _valid_id(item.get("prospect_id")) or item.get("type") not in STATUSES["interaction"]:
                    errors.append(f"{label}: prospect_id ou type invalide.")
                if item.get("external_action") is True and item.get("approval_status") != "approved":
                    errors.append(f"{label}: action externe sans approbation explicite.")
                if item.get("type") == "sent_verified" and not item.get("evidence"):
                    errors.append(f"{label}: une interaction envoyée exige une preuve.")

    prospects = seen["prospects"]
    offers = seen["offers"]
    for index, deal in enumerate(data.get("pipeline", []) if isinstance(data.get("pipeline"), list) else []):
        if isinstance(deal, dict):
            if deal.get("prospect_id") not in prospects:
                errors.append(f"pipeline[{index}]: prospect inconnu.")
            if deal.get("offer_id") not in offers:
                errors.append(f"pipeline[{index}]: offre inconnue.")
    for index, note in enumerate(data.get("interactions", []) if isinstance(data.get("interactions"), list) else []):
        if isinstance(note, dict) and note.get("prospect_id") not in prospects:
            errors.append(f"interactions[{index}]: prospect inconnu.")
    return errors


def _reject_nonstandard_json_constant(_: str) -> None:
    """Reject JavaScript-style NaN/Infinity tokens accepted by Python's decoder."""
    raise ValueError("Constante numérique JSON non standard.")


def load_sales(path: Path = SALES_FILE) -> dict[str, Any]:
    try:
        data = json.loads(
            Path(path).read_text(encoding="utf-8"),
            parse_constant=_reject_nonstandard_json_constant,
        )
    except (OSError, ValueError) as exc:
        raise SalesError("Impossible de lire le registre commercial.") from exc
    errors = validate_sales(data)
    if errors:
        raise SalesError("; ".join(errors))
    return data


def build_sales_report(path: Path = SALES_FILE) -> dict[str, Any]:
    data = load_sales(path)
    active = [offer for offer in data["offers"] if offer["status"] == "active"]
    return {
        "mode": "read_only_local",
        "prospects_total": len(data["prospects"]),
        "prospects_opted_out": sum(bool(prospect.get("opt_out")) for prospect in data["prospects"]),
        "opportunities_total": len(data["opportunities"]),
        "offers_active": len(active),
        "active_offer_margin_xof": sum(offer["price_xof"] - offer["direct_cost_xof"] for offer in active),
        "pipeline_total": len(data["pipeline"]),
        "pipeline_weighted_value_xof": round(
            sum(
                deal["amount_xof"] * deal["probability_pct"] / 100
                for deal in data["pipeline"]
                if deal["status"] not in {"won", "lost"}
            ),
            2,
        ),
        "interactions_total": len(data["interactions"]),
        "verified_revenue_xof": 0,
        "revenue_note": "Aucun revenu reconnu ici ; comptabilité et vérification des paiements séparées.",
        "external_actions_enabled": False,
    }
