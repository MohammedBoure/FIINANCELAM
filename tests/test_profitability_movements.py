import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'database'))
from profitability_manager import ProfitabilityManager
from financial_calculations import calculate_coffre_summary


class FakeDatabase:
    def __init__(self, role='ADMIN'):
        self.role = role
        self.commands = []
        self.periods = {
            (2026, 8): {'id_period': 8, 'annee': 2026, 'mois': 8, 'status': 'OPEN'},
            (2026, 7): {'id_period': 7, 'annee': 2026, 'mois': 7, 'status': 'OPEN'},
        }
        self.movements = []

    def fetch_one(self, query, params=None):
        if 'Accounting_Periods WHERE annee' in query:
            year, month = params
            return self.periods.get((int(year), int(month)), {'id_period': 99, 'annee': year, 'mois': month, 'status': 'OPEN'})
        if 'Accounting_Periods WHERE id_period' in query:
            pid = params[0]
            for p in self.periods.values():
                if p['id_period'] == pid:
                    return p
            return {'id_period': pid, 'annee': 2026, 'mois': 8, 'status': 'OPEN'}
        if 'Utilisateurs' in query:
            return {'role_code': self.role, 'is_active': 1}
        if 'Profitability_Movements WHERE id_movement' in query:
            mid = params[0]
            for m in self.movements:
                if m['id_movement'] == mid:
                    return m
            return None
        return None

    def fetch_all(self, query, params=None):
        if 'FROM Profitability_Movements pm' in query:
            results = []
            for m in self.movements:
                if 'dst.mois = %s AND dst.annee = %s' in query:
                    if params and (m['dest_mois'] == params[0] and m['dest_annee'] == params[1]):
                        results.append(m)
                elif 'src.mois = %s AND src.annee = %s' in query:
                    if params and (m['source_mois'] == params[0] and m['source_annee'] == params[1]):
                        results.append(m)
                else:
                    results.append(m)
            return results
        return []

    def execute(self, query, params=None):
        self.commands.append((query, params))
        if 'INSERT INTO Profitability_Movements' in query:
            mid = len(self.movements) + 1
            src_pid, dst_pid, amount, mtype, des, status, app_by, actor = params[0], params[1], params[2], params[3], params[4], params[5], params[6], params[8]
            self.movements.append({
                'id_movement': mid,
                'source_period_id': src_pid,
                'destination_period_id': dst_pid,
                'source_mois': 8,
                'source_annee': 2026,
                'dest_mois': 7,
                'dest_annee': 2026,
                'amount': amount,
                'movement_type': mtype,
                'designation': des,
                'status': status,
            })
            return True, mid
        if 'DELETE FROM Profitability_Movements' in query:
            mid = params[0]
            self.movements = [m for m in self.movements if m['id_movement'] != mid]
            return True, 1
        return True, 1


class ProfitabilityMovementsTests(unittest.TestCase):
    def test_add_transfer_and_query_inflow_outflow(self):
        db = FakeDatabase()
        mgr = ProfitabilityManager(db)
        
        # Transfer 50,000 DA from August (8) to July (7) 2026
        success, mid = mgr.add_transfer(
            source_month=8, source_year=2026,
            dest_month=7, dest_year=2026,
            amount=50000.0,
            actor_username='admin'
        )
        self.assertTrue(success)
        self.assertEqual(mid, 1)

        # Check outflow for August 2026
        outflows = mgr.get_outflow_movements(8, 2026)
        self.assertEqual(len(outflows), 1)
        self.assertEqual(outflows[0]['amount'], 50000.0)
        self.assertIn('JUILLET 2026', outflows[0]['designation'])

        # Check inflow for July 2026
        inflows = mgr.get_inflow_movements(7, 2026)
        self.assertEqual(len(inflows), 1)
        self.assertEqual(inflows[0]['amount'], 50000.0)

    def test_coffre_summary_includes_profitability_inflow(self):
        cash = {'caisse_cv': 10000, 'caisse_c': 20000, 'tpe': 5000}
        coffre = {'entrees_supp': 5000, 'sorties': 8000}
        partners = {'sous_traitants_payes': 3000, 'conventions_payees': 2000}
        
        # With 50,000 DA incoming profitability
        summary = calculate_coffre_summary(cash, coffre, partners, profitability_in=50000)
        # coffre_net = caisse_cv + caisse_c + entrees_supp + profit + ST + Conv - sorties
        # 10000 + 20000 + 5000 + 50000 + 3000 + 2000 - 8000 = 82000
        self.assertEqual(summary['coffre_net'], 82000.0)
        self.assertEqual(summary['mouvement_profitabilite'], 50000.0)

    def test_transfer_validation(self):
        db = FakeDatabase()
        mgr = ProfitabilityManager(db)
        # Same source and destination must fail
        with self.assertRaises(ValueError):
            mgr.add_transfer(8, 2026, 8, 2026, 10000)
        # Negative or zero amount must fail
        with self.assertRaises(ValueError):
            mgr.add_transfer(8, 2026, 7, 2026, -500)


if __name__ == '__main__':
    unittest.main()
