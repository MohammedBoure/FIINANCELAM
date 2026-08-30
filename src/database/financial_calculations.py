"""Pure, tested financial calculations used by database-backed reports."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Mapping


CENT = Decimal("0.01")


def money(value) -> Decimal:
    """Normalize a financial value without binary-float rounding drift."""
    return Decimal(str(value or 0)).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_cash_closure(real_amount, virtual_amount) -> dict[str, float]:
    """Return the specified closure difference: real minus virtual."""
    real = money(real_amount)
    virtual = money(virtual_amount)
    difference = real - virtual
    return {
        "montant_reel": float(real),
        "montant_virtuel": float(virtual),
        "difference": float(difference),
        "net": float(difference),
    }


def calculate_coffre_summary(
    cash_row: Mapping[str, object] | None,
    coffre_row: Mapping[str, object] | None,
    partner_row: Mapping[str, object] | None,
    profitability_in=0,
) -> dict[str, float]:
    """Apply the approved operational coffre formula from paid source movements.

    CA LAM is represented separately from the net coffre.  Only paid partner
    payments and approved profitability movements are accepted by callers.
    """
    cash_row = cash_row or {}
    coffre_row = coffre_row or {}
    partner_row = partner_row or {}
    caisse_cv = money(cash_row.get("caisse_cv"))
    caisse_c = money(cash_row.get("caisse_c"))
    tpe = money(cash_row.get("tpe"))
    entrees_supp = money(coffre_row.get("entrees_supp"))
    sorties = money(coffre_row.get("sorties"))
    sous_traitants = money(partner_row.get("sous_traitants_payes"))
    conventions = money(partner_row.get("conventions_payees"))
    profit = money(profitability_in)

    ca_lam = caisse_cv + caisse_c + tpe
    coffre_net = caisse_cv + caisse_c + entrees_supp + profit + sous_traitants + conventions - sorties
    global_total = coffre_net + ca_lam + conventions + sous_traitants + entrees_supp
    values = {
        "caisse_cv": caisse_cv,
        "caisse_c": caisse_c,
        "tpe": tpe,
        "ca_lam": ca_lam,
        "ca_convention": conventions,
        "ca_st": sous_traitants,
        "ca_supp": entrees_supp,
        "mouvement_profitabilite": profit,
        "total_sorties": sorties,
        "coffre_net": coffre_net,
        "global": global_total,
    }
    return {name: float(amount) for name, amount in values.items()}


def calculate_profitability_metrics(
    chiffre_affaire_global,
    total_paie=0,
    depenses_internes=0,
    achats_fournisseurs=0,
    inflows_profitabilite=0,
    outflows_profitabilite=0,
) -> dict[str, float]:
    """Calculate complete P&L charges, margins, real profitability and carryovers with Decimal precision."""
    ca_global = money(chiffre_affaire_global)
    paie = money(total_paie)
    dep_int = money(depenses_internes)
    achats = money(achats_fournisseurs)
    inflows = money(inflows_profitabilite)
    outflows = money(outflows_profitabilite)

    total_charges = paie + dep_int + achats
    profit_base = ca_global - total_charges
    profit_reel = profit_base + inflows
    reste_profit = profit_reel - outflows

    marge_pct = (
        (profit_base / ca_global * Decimal("100")).quantize(CENT, rounding=ROUND_HALF_UP)
        if ca_global > 0
        else Decimal("0.00")
    )
    reste_pct = (
        (reste_profit / ca_global * Decimal("100")).quantize(CENT, rounding=ROUND_HALF_UP)
        if ca_global > 0
        else Decimal("0.00")
    )

    values = {
        "chiffre_affaire_global": float(ca_global),
        "total_paie": float(paie),
        "depenses_internes": float(dep_int),
        "achats_fournisseurs": float(achats),
        "total_charges": float(total_charges),
        "profitabilite_base": float(profit_base),
        "profitabilite_entrees": float(inflows),
        "profitabilite_reelle": float(profit_reel),
        "profitabilite_sorties": float(outflows),
        "reste_profitabilite": float(reste_profit),
        "marge_pct": float(marge_pct),
        "reste_pct": float(reste_pct),
    }
    return values


def calculate_comprehensive_statistics(
    cash_data: Mapping[str, object] | None = None,
    coffre_data: Mapping[str, object] | None = None,
    partner_data: Mapping[str, object] | None = None,
    hr_data: Mapping[str, object] | None = None,
    fournisseur_data: Mapping[str, object] | None = None,
    inflows_profitabilite=0,
    outflows_profitabilite=0,
    strategic_coffre_balance=0,
) -> dict[str, float]:
    """Compute the unified, complete 4-quadrant financial statistics model."""
    cash_data = cash_data or {}
    coffre_data = coffre_data or {}
    partner_data = partner_data or {}
    hr_data = hr_data or {}
    fournisseur_data = fournisseur_data or {}

    coffre_summary = calculate_coffre_summary(
        cash_data, coffre_data, partner_data, profitability_in=inflows_profitabilite
    )

    ca_lam = coffre_summary["ca_lam"]
    ca_conv = coffre_summary["ca_convention"]
    ca_st = coffre_summary["ca_st"]
    ca_supp = coffre_summary["ca_supp"]
    ca_global = ca_lam + ca_conv + ca_st + ca_supp

    total_paie = hr_data.get("total_paie", 0.0)
    dep_int = cash_data.get("depenses", 0.0)
    achats = fournisseur_data.get("total_commandes", fournisseur_data.get("total_achats", 0.0))

    prof_metrics = calculate_profitability_metrics(
        chiffre_affaire_global=ca_global,
        total_paie=total_paie,
        depenses_internes=dep_int,
        achats_fournisseurs=achats,
        inflows_profitabilite=inflows_profitabilite,
        outflows_profitabilite=outflows_profitabilite,
    )

    strat_balance = float(money(strategic_coffre_balance))

    return {
        # Quadrant 1: Coffre & CA
        "coffre_strategique": strat_balance,
        "coffre_net_reel": coffre_summary["coffre_net"],
        "ca_lam": coffre_summary["ca_lam"],
        "ca_convention": coffre_summary["ca_convention"],
        "ca_st": coffre_summary["ca_st"],
        "ca_supp": coffre_summary["ca_supp"],
        "ca_global": ca_global,
        # Quadrant 2: Charges & Profitability
        "total_paie": prof_metrics["total_paie"],
        "depenses_internes": prof_metrics["depenses_internes"],
        "achats_fournisseurs": prof_metrics["achats_fournisseurs"],
        "total_charges": prof_metrics["total_charges"],
        "profitabilite_base": prof_metrics["profitabilite_base"],
        "marge_pct": prof_metrics["marge_pct"],
        # Quadrant 3: Real Profitability (Inflows)
        "profitabilite_entrees": prof_metrics["profitabilite_entrees"],
        "profitabilite_reelle": prof_metrics["profitabilite_reelle"],
        # Quadrant 4: Profitability Movements (Outflows)
        "profitabilite_sorties": prof_metrics["profitabilite_sorties"],
        "reste_profitabilite": prof_metrics["reste_profitabilite"],
        "reste_pct": prof_metrics["reste_pct"],
    }

