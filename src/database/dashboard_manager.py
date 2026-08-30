"""Dashboard Manager providing aggregated executive metrics and annual financial balance."""

from __future__ import annotations
import calendar
from datetime import date
from decimal import Decimal
from typing import Any


class DashboardManager:
    """Provides high-level KPI aggregations and annual financial bilan models."""

    def __init__(self, db_instance):
        self.db = db_instance

    def get_monthly_profitability(self):
        query = """
            SELECT annee, mois, chiffre_affaire_total, total_depenses, total_paie, profitabilite_nette 
            FROM Vue_Profitabilite_Mensuelle
            ORDER BY annee DESC, mois DESC
            LIMIT 12
        """
        return self.db.fetch_all(query) or []

    def get_annual_bilan(self, year: int) -> dict[str, Any]:
        """Aggregate the complete 12-month Bilan Annuel including revenue, samplings, expense categories, profitability, and chart datasets."""
        months_data = []

        # Category lists
        EXPENSE_KEYS = [
            ("reactifs_consommable", "RÉACTIFS & CONSOMMABLE"),
            ("sous_traitances", "SOUS-TRAITANCES"),
            ("impots", "IMPÔTS"),
            ("informatique_bureautique", "INFORMATIQUE & BUREAUTIQUE"),
            ("vehicule_service", "VÉHICULE DE SERVICE"),
            ("location", "LOCATION"),
            ("energie_labo", "ÉNERGIE LABO"),
            ("depenses_internes", "DÉPENSES INTERNES"),
            ("salaires", "SALAIRES"),
            ("transport_sous_traitants", "TRANSPORT SOUS-TRAITANTS"),
            ("autres_depenses", "AUTRES DÉPENSES"),
            ("investissement", "INVESTISSEMENT"),
        ]

        # 1. Fetch Revenue By Month
        q_caisse = """
            SELECT 
                MONTH(date_mouvement) AS mois,
                IFNULL(SUM(caisse_cv + caisse_c + tpe), 0) AS caisse_cv_total,
                COUNT(*) AS nb_operations
            FROM Mouvement_Caisse
            WHERE YEAR(date_mouvement) = %s
            GROUP BY MONTH(date_mouvement)
        """
        caisse_rows = {r['mois']: r for r in (self.db.fetch_all(q_caisse, (year,)) or [])}

        q_partners = """
            SELECT 
                MONTH(pp.date_paiement) AS mois,
                prt.type_partenaire,
                IFNULL(SUM(pp.montant_verse), 0) AS total_verse,
                COUNT(pp.id_paiement) AS nb_paiements
            FROM Paiements_Partenaires pp
            JOIN Operations_Partenaires op ON pp.id_operation = op.id_operation
            JOIN Partenaires prt ON op.id_partenaire = prt.id_partenaire
            WHERE YEAR(pp.date_paiement) = %s
            GROUP BY MONTH(pp.date_paiement), prt.type_partenaire
        """
        partner_rows = self.db.fetch_all(q_partners, (year,)) or []
        conv_by_m = {}
        st_by_m = {}
        conv_cnt_by_m = {}
        st_cnt_by_m = {}
        for r in partner_rows:
            m = r['mois']
            t = r['type_partenaire']
            amt = float(r['total_verse'])
            cnt = int(r['nb_paiements'])
            if t == 'CONVENTION':
                conv_by_m[m] = conv_by_m.get(m, 0.0) + amt
                conv_cnt_by_m[m] = conv_cnt_by_m.get(m, 0) + cnt
            elif t == 'SOUS_TRAITANT':
                st_by_m[m] = st_by_m.get(m, 0.0) + amt
                st_cnt_by_m[m] = st_cnt_by_m.get(m, 0) + cnt

        q_supp = """
            SELECT 
                MONTH(date_transaction) AS mois,
                IFNULL(SUM(montant), 0) AS total_supp
            FROM Mouvement_Coffre
            WHERE YEAR(date_transaction) = %s AND type_operation = 'ENTREE' AND categorie_operation = 'ENTREES_SUPP' AND est_paye = 1
            GROUP BY MONTH(date_transaction)
        """
        supp_rows = {r['mois']: float(r['total_supp']) for r in (self.db.fetch_all(q_supp, (year,)) or [])}

        # 2. Fetch Payroll
        q_paie = """
            SELECT mois, IFNULL(SUM(net_a_payer), 0) AS total_paie
            FROM Fiches_Paie
            WHERE annee = %s
            GROUP BY mois
        """
        paie_rows = {r['mois']: float(r['total_paie']) for r in (self.db.fetch_all(q_paie, (year,)) or [])}

        # 3. Fetch Cash Counter Expenses (Dépenses Internes)
        q_dep_int = """
            SELECT 
                MONTH(date_mouvement) AS mois,
                IFNULL(SUM(montant), 0) AS total_dep_int
            FROM Details_Depenses_Caisse
            WHERE YEAR(date_mouvement) = %s
            GROUP BY MONTH(date_mouvement)
        """
        dep_int_rows = {r['mois']: float(r['total_dep_int']) for r in (self.db.fetch_all(q_dep_int, (year,)) or [])}

        # 4. Fetch Supplier Purchases with Category Classification
        q_achats = """
            SELECT 
                MONTH(da.date_facture) AS mois,
                da.montant_total,
                IFNULL(c.nom_categorie, '') AS nom_cat,
                IFNULL(f.nom_fournisseur, '') AS nom_fournisseur,
                IFNULL(da.observation, '') AS observation
            FROM Depenses_Achats da
            LEFT JOIN Categories_Depenses c ON da.id_categorie = c.id_categorie
            LEFT JOIN Fournisseurs f ON da.id_fournisseur = f.id_fournisseur
            WHERE YEAR(da.date_facture) = %s
        """
        achats_raw = self.db.fetch_all(q_achats, (year,)) or []
        expenses_by_month = {m: {k[0]: 0.0 for k in EXPENSE_KEYS} for m in range(1, 13)}

        for row in achats_raw:
            m = row['mois']
            if not m or m < 1 or m > 12:
                continue
            amt = float(row['montant_total'] or 0.0)
            text_desc = f"{row['nom_cat']} {row['nom_fournisseur']} {row['observation']}".upper()

            if any(w in text_desc for w in ["SOUS-TRAITANCE", "SOUS TRAITANCE", "LABO EXTERNE", "ANALYSE EXT"]):
                k = "sous_traitances"
            elif any(w in text_desc for w in ["IMPOT", "IMPÔT", "TAXE", "FISC", "CNAS", "CASNOS"]):
                k = "impots"
            elif any(w in text_desc for w in ["INFORMATIQUE", "BUREAUTIQUE", "LOGICIEL", "IMPRIMANTE", "PAPIER"]):
                k = "informatique_bureautique"
            elif any(w in text_desc for w in ["VEHICULE", "VÉHICULE", "CARBURANT", "ESSENCE", "GASOIL", "AUTO"]):
                k = "vehicule_service"
            elif any(w in text_desc for w in ["LOCATION", "LOYER", "BAIL"]):
                k = "location"
            elif any(w in text_desc for w in ["ENERGIE", "ÉNERGIE", "SONELGAZ", "ELECTRICITE", "ÉLECTRICITÉ", "EAU"]):
                k = "energie_labo"
            elif any(w in text_desc for w in ["TRANSPORT", "CHAUFFEUR", "LIVRAISON"]):
                k = "transport_sous_traitants"
            elif any(w in text_desc for w in ["INVESTISSEMENT", "EQUIPEMENT", "ÉQUIPEMENT", "MATERIEL", "APPAREIL"]):
                k = "investissement"
            elif any(w in text_desc for w in ["REACTIF", "RÉACTIF", "CONSOMMABLE", "TUBE", "SERINGUE", "LAM"]):
                k = "reactifs_consommable"
            else:
                k = "autres_depenses"

            expenses_by_month[m][k] += amt

        # 5. Fetch Profitability Inflow & Outflow Movements
        q_inflows = """
            SELECT dst.mois, IFNULL(SUM(pm.amount), 0) AS total_in
            FROM Profitability_Movements pm
            JOIN Accounting_Periods dst ON pm.destination_period_id = dst.id_period
            WHERE dst.annee = %s AND pm.status = 'APPROVED'
            GROUP BY dst.mois
        """
        inflow_rows = {r['mois']: float(r['total_in']) for r in (self.db.fetch_all(q_inflows, (year,)) or [])}

        q_outflows = """
            SELECT src.mois, IFNULL(SUM(pm.amount), 0) AS total_out
            FROM Profitability_Movements pm
            JOIN Accounting_Periods src ON pm.source_period_id = src.id_period
            WHERE src.annee = %s AND pm.status != 'VOID'
            GROUP BY src.mois
        """
        outflow_rows = {r['mois']: float(r['total_out']) for r in (self.db.fetch_all(q_outflows, (year,)) or [])}

        # Build Month-by-Month Matrix
        for m in range(1, 13):
            ca_cv = float(caisse_rows.get(m, {}).get('caisse_cv_total', 0.0))
            ca_conv = float(conv_by_m.get(m, 0.0))
            ca_st = float(st_by_m.get(m, 0.0))
            ca_supp = float(supp_rows.get(m, 0.0))
            ca_total = ca_cv + ca_conv + ca_st + ca_supp

            prel_cv = int(caisse_rows.get(m, {}).get('nb_operations', 0))
            prel_conv = int(conv_cnt_by_m.get(m, 0))
            prel_st = int(st_cnt_by_m.get(m, 0))
            total_prel = prel_cv + prel_conv + prel_st

            # Set Salaires & Dépenses Internes
            expenses_by_month[m]["salaires"] = float(paie_rows.get(m, 0.0))
            expenses_by_month[m]["depenses_internes"] = float(dep_int_rows.get(m, 0.0))
            total_dep = sum(expenses_by_month[m].values())

            # Profitability
            prof_base = ca_total - total_dep
            prof_pct = (prof_base / ca_total * 100.0) if ca_total > 0 else 0.0

            inf = float(inflow_rows.get(m, 0.0))
            outf = float(outflow_rows.get(m, 0.0))
            reste_prof = (prof_base + inf) - outf
            reste_pct = (reste_prof / ca_total * 100.0) if ca_total > 0 else 0.0

            month_entry = {
                "mois": m,
                "mois_label": f"{calendar.month_abbr[m].lower()[:4]}.{str(year)[-2:]}",
                "caisse_clientele": ca_cv,
                "conventions": ca_conv,
                "sous_traitants": ca_st,
                "entrees_supp": ca_supp,
                "chiffre_affaire": ca_total,
                "prelevements_clientele": prel_cv,
                "prelevements_conventions": prel_conv,
                "prelevements_sous_traitants": prel_st,
                "total_prelevements": total_prel,
                "depenses": expenses_by_month[m],
                "total_depenses": total_dep,
                "profitabilite_base": prof_base,
                "marge_pct": prof_pct,
                "profitabilite_entrees": inf,
                "profitabilite_sorties": outf,
                "reste_profitabilite": reste_prof,
                "reste_pct": reste_pct,
            }
            months_data.append(month_entry)

        # Totals across all 12 months
        total_ca_cv = sum(m["caisse_clientele"] for m in months_data)
        total_ca_conv = sum(m["conventions"] for m in months_data)
        total_ca_st = sum(m["sous_traitants"] for m in months_data)
        total_ca_supp = sum(m["entrees_supp"] for m in months_data)
        total_ca_global = sum(m["chiffre_affaire"] for m in months_data)

        total_prel_cv = sum(m["prelevements_clientele"] for m in months_data)
        total_prel_conv = sum(m["prelevements_conventions"] for m in months_data)
        total_prel_st = sum(m["prelevements_sous_traitants"] for m in months_data)
        total_prel_global = sum(m["total_prelevements"] for m in months_data)

        total_expenses_by_cat = {k[0]: sum(m["depenses"][k[0]] for m in months_data) for k in EXPENSE_KEYS}
        total_expenses_global = sum(m["total_depenses"] for m in months_data)

        total_prof_base = total_ca_global - total_expenses_global
        total_prof_pct = (total_prof_base / total_ca_global * 100.0) if total_ca_global > 0 else 0.0
        total_reste_prof = sum(m["reste_profitabilite"] for m in months_data)
        total_reste_pct = (total_reste_prof / total_ca_global * 100.0) if total_ca_global > 0 else 0.0

        annual_totals = {
            "caisse_clientele": total_ca_cv,
            "conventions": total_ca_conv,
            "sous_traitants": total_ca_st,
            "entrees_supp": total_ca_supp,
            "chiffre_affaire": total_ca_global,
            "prelevements_clientele": total_prel_cv,
            "prelevements_conventions": total_prel_conv,
            "prelevements_sous_traitants": total_prel_st,
            "total_prelevements": total_prel_global,
            "depenses": total_expenses_by_cat,
            "total_depenses": total_expenses_global,
            "profitabilite_base": total_prof_base,
            "marge_pct": total_prof_pct,
            "reste_profitabilite": total_reste_prof,
            "reste_pct": total_reste_pct,
        }

        return {
            "year": year,
            "expense_keys": EXPENSE_KEYS,
            "months": months_data,
            "totals": annual_totals,
        }

