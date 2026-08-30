import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "database"))
from dashboard_manager import DashboardManager


class FakeDatabase:
    def fetch_all(self, query, params=None):
        if "FROM Mouvement_Caisse" in query:
            return [
                {"mois": 1, "caisse_cv_total": 84800.0, "nb_operations": 20},
                {"mois": 2, "caisse_cv_total": 96000.0, "nb_operations": 26},
            ]
        if "FROM Paiements_Partenaires" in query:
            return [
                {"mois": 1, "type_partenaire": "CONVENTION", "total_verse": 50550.0, "nb_paiements": 5},
                {"mois": 2, "type_partenaire": "CONVENTION", "total_verse": 88000.0, "nb_paiements": 10},
                {"mois": 1, "type_partenaire": "SOUS_TRAITANT", "total_verse": 140000.0, "nb_paiements": 3},
                {"mois": 2, "type_partenaire": "SOUS_TRAITANT", "total_verse": 150000.0, "nb_paiements": 8},
            ]
        if "FROM Mouvement_Coffre" in query:
            return [
                {"mois": 1, "total_supp": 24000.0},
                {"mois": 2, "total_supp": 33000.0},
            ]
        if "FROM Fiches_Paie" in query:
            return [
                {"mois": 1, "total_paie": 90000.0},
                {"mois": 2, "total_paie": 90000.0},
            ]
        if "FROM Details_Depenses_Caisse" in query:
            return [
                {"mois": 1, "total_dep_int": 13720.0},
                {"mois": 2, "total_dep_int": 8580.0},
            ]
        if "FROM Depenses_Achats" in query:
            return [
                {"mois": 1, "montant_total": 24000.0, "nom_cat": "CONSOMMABLES", "nom_fournisseur": "", "observation": "REACTIFS"},
                {"mois": 2, "montant_total": 26000.0, "nom_cat": "CONSOMMABLES", "nom_fournisseur": "", "observation": "REACTIFS"},
                {"mois": 1, "montant_total": 34000.0, "nom_cat": "", "nom_fournisseur": "LABO EXTERNE", "observation": "SOUS-TRAITANCE"},
                {"mois": 2, "montant_total": 58900.0, "nom_cat": "", "nom_fournisseur": "LABO EXTERNE", "observation": "SOUS-TRAITANCE"},
                {"mois": 2, "montant_total": 50000.0, "nom_cat": "", "nom_fournisseur": "FOURNISSEUR MATERIEL", "observation": "INVESTISSEMENT"},
            ]
        if "FROM Profitability_Movements" in query:
            return []
        return []


class DashboardManagerTests(unittest.TestCase):
    def test_annual_bilan_matrix(self):
        db = FakeDatabase()
        mgr = DashboardManager(db)
        bilan = mgr.get_annual_bilan(2026)

        self.assertEqual(bilan["year"], 2026)
        self.assertEqual(len(bilan["months"]), 12)

        # Month 1 (Janvier)
        m1 = bilan["months"][0]
        # CA = 84800 (cv) + 50550 (conv) + 140000 (st) + 24000 (supp) = 299350
        self.assertEqual(m1["chiffre_affaire"], 299350.0)
        # Prelevements = 20 + 5 + 3 = 28
        self.assertEqual(m1["total_prelevements"], 28)
        # Depenses M1 = 90000 (paie) + 13720 (dep_int) + 24000 (reactifs) + 34000 (st) = 161720
        self.assertEqual(m1["total_depenses"], 161720.0)

        # Month 2 (Fevrier)
        m2 = bilan["months"][1]
        # CA = 96000 + 88000 + 150000 + 33000 = 367000
        self.assertEqual(m2["chiffre_affaire"], 367000.0)
        # Prelevements = 26 + 10 + 8 = 44
        self.assertEqual(m2["total_prelevements"], 44)

        # Annual Totals
        tot = bilan["totals"]
        self.assertEqual(tot["chiffre_affaire"], 299350.0 + 367000.0)
        self.assertEqual(tot["total_prelevements"], 28 + 44)


if __name__ == "__main__":
    unittest.main()
