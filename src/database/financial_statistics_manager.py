"""Comprehensive Financial Statistics Manager for FINANCELAM."""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Mapping

try:
    from .financial_calculations import (
        calculate_comprehensive_statistics,
        calculate_coffre_summary,
        calculate_profitability_metrics,
        money,
    )
    from .governance_manager import GovernanceManager
except ImportError:
    from financial_calculations import (
        calculate_comprehensive_statistics,
        calculate_coffre_summary,
        calculate_profitability_metrics,
        money,
    )
    from governance_manager import GovernanceManager


class FinancialStatisticsManager:
    """Backend repository and analytical manager for unified financial & coffre statistics."""

    def __init__(self, db_instance):
        self.db = db_instance
        self.governance = GovernanceManager(db_instance)

    def get_strategic_coffre_balance(self, up_to_month: int | None = None, up_to_year: int | None = None) -> float:
        """Compute the cumulative net safe (Coffre Stratégique) across all historical months."""
        query_cash = """
            SELECT 
                IFNULL(SUM(caisse_cv), 0) AS total_cv,
                IFNULL(SUM(caisse_c), 0) AS total_c
            FROM Mouvement_Caisse
        """
        query_coffre_in = """
            SELECT IFNULL(SUM(montant), 0) AS total_in
            FROM Mouvement_Coffre
            WHERE type_operation = 'ENTREE' AND categorie_operation = 'ENTREES_SUPP' AND est_paye = 1
        """
        query_coffre_out = """
            SELECT IFNULL(SUM(montant), 0) AS total_out
            FROM Mouvement_Coffre
            WHERE type_operation = 'SORTIE'
        """
        query_partners = """
            SELECT IFNULL(SUM(montant_verse), 0) AS total_partners
            FROM Paiements_Partenaires
        """
        query_profit_in = """
            SELECT IFNULL(SUM(amount), 0) AS total_profit_in
            FROM Profitability_Movements
            WHERE status = 'APPROVED'
        """

        params = []
        date_cond_caisse = ""
        date_cond_coffre = ""
        date_cond_pp = ""

        if up_to_year and up_to_month:
            date_cond_caisse = " WHERE (YEAR(date_mouvement) < %s) OR (YEAR(date_mouvement) = %s AND MONTH(date_mouvement) <= %s)"
            date_cond_coffre = " AND ((YEAR(date_transaction) < %s) OR (YEAR(date_transaction) = %s AND MONTH(date_transaction) <= %s))"
            date_cond_pp = " WHERE (YEAR(date_paiement) < %s) OR (YEAR(date_paiement) = %s AND MONTH(date_paiement) <= %s)"
            params = [up_to_year, up_to_year, up_to_month]

            row_cash = self.db.fetch_one(query_cash + date_cond_caisse, params) or {}
            row_in = self.db.fetch_one(query_coffre_in + date_cond_coffre, params) or {}
            row_out = self.db.fetch_one(query_coffre_out + date_cond_coffre, params) or {}
            row_ptn = self.db.fetch_one(query_partners + date_cond_pp, params) or {}
            row_prof = self.db.fetch_one(query_profit_in, []) or {}
        else:
            row_cash = self.db.fetch_one(query_cash, []) or {}
            row_in = self.db.fetch_one(query_coffre_in, []) or {}
            row_out = self.db.fetch_one(query_coffre_out, []) or {}
            row_ptn = self.db.fetch_one(query_partners, []) or {}
            row_prof = self.db.fetch_one(query_profit_in, []) or {}

        cv = money(row_cash.get('total_cv', 0))
        c = money(row_cash.get('total_c', 0))
        cin = money(row_in.get('total_in', 0))
        cout = money(row_out.get('total_out', 0))
        ptn = money(row_ptn.get('total_partners', 0))
        p_in = money(row_prof.get('total_profit_in', 0))

        net_strategic = cv + c + cin + ptn + p_in - cout
        return float(net_strategic)

    def get_monthly_statistics(self, month: int | None, year: int | None) -> dict[str, Any]:
        """Retrieve the complete, integrated 4-quadrant statistics model for a given period."""
        if not month or not year:
            strat = self.get_strategic_coffre_balance()
            return {
                "period": {"mois": None, "annee": None, "id_period": None, "status": "ALL"},
                "coffre": {
                    "strategic": strat, "net_reel": strat, "ca_lam": 0.0,
                    "ca_convention": 0.0, "ca_st": 0.0, "ca_supp": 0.0, "ca_global": 0.0
                },
                "profitabilite": {
                    "total_paie": 0.0, "depenses_internes": 0.0, "achats_fournisseurs": 0.0,
                    "total_charges": 0.0, "profitabilite_base": 0.0, "marge_pct": 0.0
                },
                "entrees": {"items": [], "total_inflows": 0.0, "profitabilite_reelle": 0.0},
                "sorties": {"items": [], "total_outflows": 0.0, "reste_profitabilite": 0.0, "reste_pct": 0.0},
                "summary": calculate_comprehensive_statistics(strategic_coffre_balance=strat)
            }

        from datetime import date
        period = self.governance.get_or_create_period(date(year, month, 1), actor_username="system")
        period_id = period.get("id_period") if period else None
        period_status = period.get("status", "OPEN") if period else "OPEN"

        # 1. Cash Register Totals
        q_cash = """
            SELECT 
                IFNULL(SUM(caisse_cv), 0) AS caisse_cv,
                IFNULL(SUM(caisse_c), 0) AS caisse_c,
                IFNULL(SUM(tpe), 0) AS tpe,
                IFNULL(SUM(depenses), 0) AS depenses
            FROM Mouvement_Caisse
            WHERE YEAR(date_mouvement) = %s AND MONTH(date_mouvement) = %s
        """
        cash_row = self.db.fetch_one(q_cash, (year, month)) or {}

        # 2. Safe Box Totals
        q_coffre = """
            SELECT 
                IFNULL(SUM(CASE WHEN type_operation = 'ENTREE' AND categorie_operation = 'ENTREES_SUPP' AND est_paye = 1 THEN montant ELSE 0 END), 0) AS entrees_supp,
                IFNULL(SUM(CASE WHEN type_operation = 'SORTIE' THEN montant ELSE 0 END), 0) AS sorties
            FROM Mouvement_Coffre
            WHERE YEAR(date_transaction) = %s AND MONTH(date_transaction) = %s
        """
        coffre_row = self.db.fetch_one(q_coffre, (year, month)) or {}

        # 3. Partner Operations Totals
        q_partners = """
            SELECT 
                IFNULL(SUM(CASE WHEN prt.type_partenaire = 'CONVENTION' THEN pp.montant_verse ELSE 0 END), 0) AS conventions_payees,
                IFNULL(SUM(CASE WHEN prt.type_partenaire = 'SOUS_TRAITANT' THEN pp.montant_verse ELSE 0 END), 0) AS sous_traitants_payes
            FROM Paiements_Partenaires pp
            JOIN Operations_Partenaires op ON pp.id_operation = op.id_operation
            JOIN Partenaires prt ON op.id_partenaire = prt.id_partenaire
            WHERE YEAR(pp.date_paiement) = %s AND MONTH(pp.date_paiement) = %s
        """
        partner_row = self.db.fetch_one(q_partners, (year, month)) or {}

        # 4. Payroll Total
        q_hr = """
            SELECT IFNULL(SUM(net_a_payer), 0) AS total_paie
            FROM Fiches_Paie
            WHERE annee = %s AND mois = %s
        """
        hr_row = self.db.fetch_one(q_hr, (year, month)) or {}

        # 5. Supplier Purchases Total
        q_fournisseurs = """
            SELECT IFNULL(SUM(montant_total), 0) AS total_commandes
            FROM Depenses_Achats
            WHERE YEAR(date_facture) = %s AND MONTH(date_facture) = %s
        """
        fournisseur_row = self.db.fetch_one(q_fournisseurs, (year, month)) or {}

        # 6. Profitability Inflows & Outflows
        q_inflows = """
            SELECT 
                pm.id_movement,
                pm.amount,
                pm.designation,
                src.mois AS source_mois,
                src.annee AS source_annee,
                pm.status
            FROM Profitability_Movements pm
            JOIN Accounting_Periods src ON pm.source_period_id = src.id_period
            JOIN Accounting_Periods dst ON pm.destination_period_id = dst.id_period
            WHERE dst.mois = %s AND dst.annee = %s AND pm.status = 'APPROVED'
            ORDER BY pm.id_movement ASC
        """
        inflows = self.db.fetch_all(q_inflows, (month, year)) or []
        total_inflows = sum(float(m['amount']) for m in inflows)

        q_outflows = """
            SELECT 
                pm.id_movement,
                pm.amount,
                pm.designation,
                dst.mois AS dest_mois,
                dst.annee AS dest_annee,
                pm.status
            FROM Profitability_Movements pm
            JOIN Accounting_Periods src ON pm.source_period_id = src.id_period
            JOIN Accounting_Periods dst ON pm.destination_period_id = dst.id_period
            WHERE src.mois = %s AND src.annee = %s AND pm.status != 'VOID'
            ORDER BY pm.id_movement ASC
        """
        outflows = self.db.fetch_all(q_outflows, (month, year)) or []
        total_outflows = sum(float(m['amount']) for m in outflows)

        # Strategic Safe Cumulative
        strategic_balance = self.get_strategic_coffre_balance(up_to_month=month, up_to_year=year)

        summary = calculate_comprehensive_statistics(
            cash_data=cash_row,
            coffre_data=coffre_row,
            partner_data=partner_row,
            hr_data=hr_row,
            fournisseur_data=fournisseur_row,
            inflows_profitabilite=total_inflows,
            outflows_profitabilite=total_outflows,
            strategic_coffre_balance=strategic_balance,
        )

        return {
            "period": {
                "mois": month,
                "annee": year,
                "id_period": period_id,
                "status": period_status
            },
            "coffre": {
                "strategic": summary["coffre_strategique"],
                "net_reel": summary["coffre_net_reel"],
                "ca_lam": summary["ca_lam"],
                "ca_convention": summary["ca_convention"],
                "ca_st": summary["ca_st"],
                "ca_supp": summary["ca_supp"],
                "ca_global": summary["ca_global"]
            },
            "profitabilite": {
                "total_paie": summary["total_paie"],
                "depenses_internes": summary["depenses_internes"],
                "achats_fournisseurs": summary["achats_fournisseurs"],
                "total_charges": summary["total_charges"],
                "profitabilite_base": summary["profitabilite_base"],
                "marge_pct": summary["marge_pct"]
            },
            "entrees": {
                "items": inflows,
                "total_inflows": summary["profitabilite_entrees"],
                "profitabilite_reelle": summary["profitabilite_reelle"]
            },
            "sorties": {
                "items": outflows,
                "total_outflows": summary["profitabilite_sorties"],
                "reste_profitabilite": summary["reste_profitabilite"],
                "reste_pct": summary["reste_pct"]
            },
            "summary": summary
        }

    def get_annual_overview(self, year: int) -> list[dict[str, Any]]:
        """Retrieve the 12-month financial breakdown series for executive charts and annual reviews."""
        results = []
        for m in range(1, 13):
            stats = self.get_monthly_statistics(m, year)
            results.append(stats)
        return results

    def create_or_update_snapshot(self, month: int, year: int, actor_username: str = "system") -> bool:
        """Persist an immutable financial snapshot of a monthly period."""
        stats = self.get_monthly_statistics(month, year)
        period_info = stats["period"]
        period_id = period_info.get("id_period")
        if not period_id:
            return False

        s = stats["summary"]
        is_locked = 1 if period_info.get("status") == "CLOSED" else 0

        query = """
            INSERT INTO Monthly_Financial_Snapshots (
                period_id, annee, mois, coffre_strategique, coffre_net_reel,
                ca_lam, ca_convention, ca_st, ca_entrees_supp, ca_global,
                total_paie, depenses_internes, achats_fournisseurs, total_charges,
                profitabilite_base, profitabilite_entrees, profitabilite_reelle,
                profitabilite_sorties, reste_profitabilite, marge_pct, reste_pct,
                is_locked, created_by
            ) VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s
            )
            ON DUPLICATE KEY UPDATE
                coffre_strategique = VALUES(coffre_strategique),
                coffre_net_reel = VALUES(coffre_net_reel),
                ca_lam = VALUES(ca_lam),
                ca_convention = VALUES(ca_convention),
                ca_st = VALUES(ca_st),
                ca_entrees_supp = VALUES(ca_entrees_supp),
                ca_global = VALUES(ca_global),
                total_paie = VALUES(total_paie),
                depenses_internes = VALUES(depenses_internes),
                achats_fournisseurs = VALUES(achats_fournisseurs),
                total_charges = VALUES(total_charges),
                profitabilite_base = VALUES(profitabilite_base),
                profitabilite_entrees = VALUES(profitabilite_entrees),
                profitabilite_reelle = VALUES(profitabilite_reelle),
                profitabilite_sorties = VALUES(profitabilite_sorties),
                reste_profitabilite = VALUES(reste_profitabilite),
                marge_pct = VALUES(marge_pct),
                reste_pct = VALUES(reste_pct),
                is_locked = VALUES(is_locked)
        """
        params = (
            period_id, year, month, s["coffre_strategique"], s["coffre_net_reel"],
            s["ca_lam"], s["ca_convention"], s["ca_st"], s["ca_supp"], s["ca_global"],
            s["total_paie"], s["depenses_internes"], s["achats_fournisseurs"], s["total_charges"],
            s["profitabilite_base"], s["profitabilite_entrees"], s["profitabilite_reelle"],
            s["profitabilite_sorties"], s["reste_profitabilite"], s["marge_pct"], s["reste_pct"],
            is_locked, actor_username
        )
        success, _ = self.db.execute(query, params)
        return success

    def get_snapshot(self, month: int, year: int) -> dict[str, Any] | None:
        """Retrieve stored period snapshot if existing."""
        query = """
            SELECT * FROM Monthly_Financial_Snapshots
            WHERE annee = %s AND mois = %s
        """
        return self.db.fetch_one(query, (year, month))
