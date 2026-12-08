"""Calculs économiques déterministes pour une opportunité, sans action externe."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

MONEY_FIELDS = (
    "gross_revenue_xof",
    "direct_cost_xof",
    "platform_fee_xof",
    "payout_fee_xof",
    "fx_fee_xof",
    "other_mandatory_cost_xof",
)


class OpportunityEconomicsError(ValueError):
    """Entrée économique absente ou invalide."""


def _xof(data: dict[str, Any], field: str) -> int:
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise OpportunityEconomicsError(f"{field} doit être un entier XOF positif ou nul.")
    return value


def _hours(data: dict[str, Any]) -> Decimal:
    value = data.get("hours")
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise OpportunityEconomicsError("hours doit être un nombre strictement positif.")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise OpportunityEconomicsError("hours doit être un nombre décimal valide.") from None
    if not result.is_finite() or result <= 0:
        raise OpportunityEconomicsError("hours doit être fini et strictement positif.")
    return result


def calculate_opportunity_economics(data: dict[str, Any]) -> dict[str, Any]:
    """Calcule une contribution nette estimée et un taux horaire, sans notation."""
    if not isinstance(data, dict):
        raise OpportunityEconomicsError("L'opportunité doit être un objet.")
    allowed_fields = set(MONEY_FIELDS) | {"hours"}
    if any(not isinstance(field, str) for field in data):
        raise OpportunityEconomicsError("Les noms de champs doivent être des chaînes documentées.")
    unknown = set(data) - allowed_fields
    if unknown:
        # Do not echo untrusted keys: they may contain personal or secret material.
        raise OpportunityEconomicsError("Champs économiques non documentés.")
    missing = [field for field in (*MONEY_FIELDS, "hours") if field not in data]
    if missing:
        raise OpportunityEconomicsError("Champs requis manquants : " + ", ".join(missing))
    amounts = {field: _xof(data, field) for field in MONEY_FIELDS}
    hours = _hours(data)
    total_cost = sum(amounts[field] for field in MONEY_FIELDS[1:])
    net = amounts["gross_revenue_xof"] - total_cost
    hourly = Decimal(net) / hours
    return {
        "currency": "XOF",
        "gross_revenue_xof": amounts["gross_revenue_xof"],
        "total_cost_xof": total_cost,
        "net_contribution_xof": net,
        "hours": str(hours),
        "net_hourly_rate_xof": str(hourly.quantize(Decimal("0.01"))),
        "is_profitable_before_unassessed_taxes": net > 0,
        "unassessed_taxes_excluded": True,
        "external_actions_enabled": False,
        "assumptions": [
            "Tous les montants sont déjà exprimés en XOF.",
            "Les revenus sont admissibles uniquement s'ils sont contractuellement validés.",
            "Les taxes non évaluées ne sont pas supposées nulles.",
            "Le résultat est une estimation, pas un revenu encaissé.",
        ],
    }
