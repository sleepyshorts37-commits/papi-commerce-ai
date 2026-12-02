"""Classement consultatif local des opportunités, sans décision ni action externe."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from typing import Any

from .sales import ACTIVITIES, ID_RE, STATUSES

MAX_OPPORTUNITIES = 1000
TERMINAL_STATUSES = {"rejected", "won", "lost"}
SCORING_VERSION = "heuristic-v1"
WEIGHTS = {
    "margin": Decimal("0.50"),
    "time": Decimal("0.25"),
    "confidence": Decimal("0.25"),
}
HUMAN_CHECKS_REQUIRED = [
    "senegal_eligibility",
    "zero_upfront_cost",
    "payment_method_availability",
    "platform_terms_and_commission",
    "tax_and_contract_review",
    "risk_assessment",
]


class SalesScoringError(ValueError):
    """Entrée d'opportunité non exploitable pour le classement consultatif."""


def _finite_nonnegative_number(value: Any, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SalesScoringError(f"{field} doit être un nombre fini positif ou nul.")
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise SalesScoringError(f"{field} doit être un nombre fini positif ou nul.") from exc
    if not number.is_finite() or number < 0:
        raise SalesScoringError(f"{field} doit être un nombre fini positif ou nul.")
    return number


def _xof_amount(value: Any, field: str) -> int:
    number = _finite_nonnegative_number(value, field)
    if number != number.to_integral_value():
        raise SalesScoringError(f"{field} doit être exprimé en XOF entiers.")
    return int(number)


def _validate_opportunity(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise SalesScoringError("Chaque opportunité doit être un objet.")
    opportunity_id = item.get("id")
    if not isinstance(opportunity_id, str) or not ID_RE.fullmatch(opportunity_id):
        raise SalesScoringError("Identifiant d'opportunité invalide.")
    activity = item.get("activity")
    if not isinstance(activity, str) or activity not in ACTIVITIES:
        raise SalesScoringError("Activité commerciale inconnue.")
    if not isinstance(item.get("problem"), str) or not item["problem"].strip():
        raise SalesScoringError("Le besoin observé est obligatoire.")
    status = item.get("status")
    if not isinstance(status, str) or status not in STATUSES["opportunity"]:
        raise SalesScoringError("Statut d'opportunité invalide.")

    value_xof = _xof_amount(item.get("estimated_value_xof"), "estimated_value_xof")
    cost_xof = _xof_amount(item.get("estimated_cost_xof"), "estimated_cost_xof")
    confidence = _finite_nonnegative_number(item.get("confidence_pct"), "confidence_pct")
    if confidence > 100:
        raise SalesScoringError("confidence_pct doit être compris entre 0 et 100.")

    days = item.get("expected_days_to_revenue")
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise SalesScoringError("expected_days_to_revenue doit être un entier positif ou nul.")

    risk = item.get("risk")
    if risk is not None and (not isinstance(risk, str) or len(risk) > 500):
        raise SalesScoringError("risk doit être une chaîne de 500 caractères maximum.")

    return {
        "id": opportunity_id,
        "activity": activity,
        "status": status,
        "estimated_value_xof": value_xof,
        "estimated_cost_xof": cost_xof,
        "confidence_pct": confidence,
        "expected_days_to_revenue": days,
        "risk_note_present": isinstance(risk, str) and bool(risk.strip()),
    }


def _rounded_score(number: Decimal) -> float:
    return float(number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def score_opportunity(item: Any) -> dict[str, Any]:
    """Score une opportunité validée sans la modifier ni l'approuver."""
    opportunity = _validate_opportunity(item)
    value = Decimal(opportunity["estimated_value_xof"])
    confidence = opportunity["confidence_pct"]
    days = Decimal(opportunity["expected_days_to_revenue"])
    margin_xof = opportunity["estimated_value_xof"] - opportunity["estimated_cost_xof"]
    margin = Decimal(margin_xof)

    with localcontext() as context:
        context.prec = 28
        if value <= 0 or margin_xof <= 0:
            margin_score = Decimal(0)
        else:
            margin_score = min(Decimal(100), (margin / value) * Decimal(100))
        time_score = (Decimal(100) * Decimal(30)) / (Decimal(30) + days)
        total = (
            margin_score * WEIGHTS["margin"]
            + time_score * WEIGHTS["time"]
            + confidence * WEIGHTS["confidence"]
        )

    terminal = opportunity["status"] in TERMINAL_STATUSES
    rankable = not terminal and margin_xof > 0
    if terminal:
        recommendation = "closed_or_rejected"
        priority = "not_ranked"
    elif margin_xof <= 0:
        recommendation = "blocked_non_positive_margin"
        priority = "not_ranked"
    elif total >= 70:
        recommendation = "review_first"
        priority = "high"
    elif total >= 40:
        recommendation = "review_next"
        priority = "medium"
    else:
        recommendation = "review_later"
        priority = "low"

    return {
        "id": opportunity["id"],
        "activity": opportunity["activity"],
        "status": opportunity["status"],
        "rank": None,
        "score": _rounded_score(total),
        "priority": priority,
        "recommendation": recommendation,
        "estimated_margin_xof": margin_xof,
        "components": {
            "margin_pct": _rounded_score(margin_score),
            "time_pct": _rounded_score(time_score),
            "confidence_pct": _rounded_score(confidence),
        },
        "risk_note_present": opportunity["risk_note_present"],
        "risk_review_required": True,
        "human_checks_required": list(HUMAN_CHECKS_REQUIRED),
        "human_review_required": True,
        "decision_authority": False,
        "external_actions_enabled": False,
        "rankable": rankable,
    }


def rank_opportunities(opportunities: Any) -> dict[str, Any]:
    """Classe au plus 1 000 opportunités en lecture seule, avec départage stable."""
    if not isinstance(opportunities, list):
        raise SalesScoringError("Les opportunités doivent être fournies sous forme de liste.")
    if len(opportunities) > MAX_OPPORTUNITIES:
        raise SalesScoringError(f"Le classement est limité à {MAX_OPPORTUNITIES} opportunités.")

    items = [score_opportunity(item) for item in opportunities]
    identifiers = [item["id"] for item in items]
    if len(identifiers) != len(set(identifiers)):
        raise SalesScoringError("Les identifiants d'opportunité doivent être uniques.")

    items.sort(key=lambda item: (not item["rankable"], -item["score"], item["id"]))
    rank = 0
    for item in items:
        if item["rankable"]:
            rank += 1
            item["rank"] = rank

    return {
        "mode": "read_only_advisory",
        "scoring_version": SCORING_VERSION,
        "scoring_weights": {"margin": 0.50, "time": 0.25, "confidence": 0.25},
        "time_reference_days": 30,
        "decision_authority": False,
        "external_actions_enabled": False,
        "human_review_required": True,
        "human_checks_required": list(HUMAN_CHECKS_REQUIRED),
        "items": items,
        "limitations": [
            "Le score est une heuristique de tri, pas une prévision de revenu ni une décision d'investissement.",
            "Le risque n'est pas quantifié ; une revue humaine reste obligatoire.",
            "L'éligibilité au Sénégal, les coûts initiaux, les moyens de paiement, les commissions et les conditions contractuelles ne sont pas présents dans le modèle.",
            "Aucune opportunité réelle n'est recherchée, vérifiée, contactée ou approuvée par cette fonction.",
        ],
    }


__all__ = ["SalesScoringError", "score_opportunity", "rank_opportunities"]
