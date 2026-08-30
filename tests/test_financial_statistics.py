import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "database"))
from financial_calculations import (
    calculate_coffre_summary,
    calculate_profitability_metrics,
    calculate_comprehensive_statistics,
)
from financial_statistics_manager import FinancialStatisticsManager


class FakeDatabase:
    def __init__(self):
        self.commands = []
        self.snapshots = {}

    def fetch_one(self, query, params=None):
        if "Accounting_Periods WHERE annee" in query:
            return {"id_period": 10, "annee": params[0], "mois": params[1], "status": "OPEN"}
        if "Mouvement_Caisse" in query:
            return {"caisse_cv": 10000.0, "caisse_c": 5000.0, "tpe": 2000.0, "depenses": 1000.0, "total_cv": 50000.0, "total_c": 20000.0}
        if "Mouvement_Coffre" in query:
            if "type_operation = 'SORTIE'" in query and "ENTREES_SUPP" not in query:
                return {"total_out": 15000.0}
            return {"entrees_supp": 8000.0, "sorties": 3000.0, "total_in": 30000.0, "total_out": 15000.0}
        if "Paiements_Partenaires" in query:
            return {"conventions_payees": 4000.0, "sous_traitants_payes": 6000.0, "total_partners": 25000.0}
        if "Fiches_Paie" in query:
            return {"total_paie": 7000.0}
        if "Depenses_Achats" in query:
            return {"total_commandes": 2000.0}
        if "Profitability_Movements" in query and "total_profit_in" in query:
            return {"total_profit_in": 12000.0}
        if "Monthly_Financial_Snapshots" in query:
            if params:
                return self.snapshots.get((params[0], params[1]))
            return None
        return {}

    def fetch_all(self, query, params=None):
        if "Profitability_Movements" in query and "dst.mois = %s" in query:
            return [
                {"id_movement": 1, "amount": 5000.0, "designation": "REÇU DE JUILLET 2026", "source_mois": 7, "source_annee": 2026, "status": "APPROVED"}
            ]
        if "Profitability_Movements" in query and "src.mois = %s" in query:
            return [
                {"id_movement": 2, "amount": 2000.0, "designation": "VERS SEPTEMBRE 2026", "dest_mois": 9, "dest_annee": 2026, "status": "APPROVED"}
            ]
        return []

    def execute(self, query, params=None):
        self.commands.append((query, params))
        if "Monthly_Financial_Snapshots" in query:
            period_id, year, month = params[0], params[1], params[2]
            self.snapshots[(year, month)] = {"id_snapshot": 1, "period_id": period_id, "annee": year, "mois": month}
            return True, 1
        return True, 1


class FinancialStatisticsTests(unittest.TestCase):
    def test_pure_profitability_metrics(self):
        metrics = calculate_profitability_metrics(
            chiffre_affaire_global=20000.0,
            total_paie=5000.0,
            depenses_internes=1000.0,
            achats_fournisseurs=4000.0,
            inflows_profitabilite=3000.0,
            outflows_profitabilite=2000.0,
        )
        self.assertEqual(metrics["total_charges"], 10000.0)
        self.assertEqual(metrics["profitabilite_base"], 10000.0)
        self.assertEqual(metrics["marge_pct"], 50.0)
        self.assertEqual(metrics["profitabilite_reelle"], 13000.0)
        self.assertEqual(metrics["reste_profitabilite"], 11000.0)
        self.assertEqual(metrics["reste_pct"], 55.0)

    def test_zero_turnover_margin_protection(self):
        metrics = calculate_profitability_metrics(
            chiffre_affaire_global=0.0,
            total_paie=3000.0,
            depenses_internes=500.0,
            achats_fournisseurs=0.0,
        )
        self.assertEqual(metrics["marge_pct"], 0.0)
        self.assertEqual(metrics["reste_pct"], 0.0)
        self.assertEqual(metrics["profitabilite_base"], -3500.0)

    def test_comprehensive_statistics_manager(self):
        db = FakeDatabase()
        mgr = FinancialStatisticsManager(db)
        stats = mgr.get_monthly_statistics(8, 2026)

        self.assertIn("coffre", stats)
        self.assertIn("profitabilite", stats)
        self.assertIn("entrees", stats)
        self.assertIn("sorties", stats)
        self.assertIn("summary", stats)

        s = stats["summary"]
        # CA LAM = 10000 + 5000 + 2000 = 17000
        self.assertEqual(s["ca_lam"], 17000.0)
        # CA Global = 17000 + 4000 (conv) + 6000 (st) + 8000 (supp) = 35000
        self.assertEqual(s["ca_global"], 35000.0)
        # Total Charges = 7000 (paie) + 1000 (dep_int) + 2000 (achats) = 10000
        self.assertEqual(s["total_charges"], 10000.0)
        # Base Profit = 35000 - 10000 = 25000
        self.assertEqual(s["profitabilite_base"], 25000.0)
        # Inflows = 5000 -> Real Profit = 25000 + 5000 = 30000
        self.assertEqual(s["profitabilite_reelle"], 30000.0)
        # Outflows = 2000 -> Reste = 30000 - 2000 = 28000
        self.assertEqual(s["reste_profitabilite"], 28000.0)

    def test_snapshot_lifecycle(self):
        db = FakeDatabase()
        mgr = FinancialStatisticsManager(db)
        success = mgr.create_or_update_snapshot(8, 2026, actor_username="admin")
        self.assertTrue(success)
        snapshot = mgr.get_snapshot(8, 2026)
        self.assertIsNotNone(snapshot)
        self.assertEqual(snapshot["annee"], 2026)
        self.assertEqual(snapshot["mois"], 8)


if __name__ == "__main__":
    unittest.main()
