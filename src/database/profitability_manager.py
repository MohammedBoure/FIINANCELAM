"""Approved, auditable profitability transfers between accounting periods."""

from __future__ import annotations

try:
    from .governance_manager import GovernanceManager
except ImportError:  # Direct manager execution used by legacy tests/tools.
    from governance_manager import GovernanceManager


class ProfitabilityManager:
    APPROVAL_ROLES = {"ADMIN", "DIRECTION", "ACCOUNTANT"}

    def __init__(self, db_instance):
        self.db = db_instance
        self.governance = GovernanceManager(db_instance)

    def create_movement(
        self, source_period_id, destination_period_id, amount, designation,
        actor_username, movement_type="CARRYOVER",
    ):
        if source_period_id == destination_period_id:
            raise ValueError("Source and destination periods must be different.")
        if float(amount) <= 0:
            raise ValueError("Profitability movement amount must be positive.")
        if movement_type not in {"CARRYOVER", "ALLOCATION", "REVERSAL"}:
            raise ValueError("Unsupported profitability movement type.")
        destination = self.db.fetch_one(
            "SELECT * FROM Accounting_Periods WHERE id_period = %s", (destination_period_id,)
        )
        if not destination:
            raise ValueError("Unknown destination accounting period.")
        self.governance.assert_writable_period(
            f"{destination['annee']}-{int(destination['mois']):02d}-01", actor_username
        )
        source = self.db.fetch_one(
            "SELECT * FROM Accounting_Periods WHERE id_period = %s", (source_period_id,)
        )
        if not source:
            raise ValueError("Unknown source accounting period.")
        success, entity_id = self.db.execute(
            """INSERT INTO Profitability_Movements
               (source_period_id, destination_period_id, amount, movement_type, designation, created_by)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (source_period_id, destination_period_id, amount, movement_type, designation, actor_username),
        )
        if success:
            self.governance.record_audit(
                actor_username, "PROFITABILITY_MOVEMENT_CREATED", "Profitability_Movements", entity_id,
                destination_period_id,
                new_values={"source_period_id": source_period_id, "amount": amount, "movement_type": movement_type},
                reason=designation,
            )
        return success, entity_id

    def approve_movement(self, movement_id, actor_username):
        if not self.governance.has_role(actor_username, self.APPROVAL_ROLES):
            raise PermissionError("The current user cannot approve profitability movements.")
        movement = self.db.fetch_one(
            "SELECT * FROM Profitability_Movements WHERE id_movement = %s", (movement_id,)
        )
        if not movement or movement["status"] != "PENDING":
            raise ValueError("Only pending profitability movements can be approved.")
        destination = self.db.fetch_one(
            "SELECT * FROM Accounting_Periods WHERE id_period = %s", (movement["destination_period_id"],)
        )
        self.governance.assert_writable_period(
            f"{destination['annee']}-{int(destination['mois']):02d}-01", actor_username
        )
        success, _ = self.db.execute(
            """UPDATE Profitability_Movements
               SET status = 'APPROVED', approved_by = %s, approved_at = NOW()
               WHERE id_movement = %s AND status = 'PENDING'""",
            (actor_username, movement_id),
        )
        if success:
            self.db.execute(
                """INSERT IGNORE INTO Monthly_Carryovers
                   (period_id, carryover_type, amount, source_period_id, notes)
                   VALUES (%s, 'PROFITABILITY', %s, %s, %s)""",
                (movement["destination_period_id"], movement["amount"], movement["source_period_id"], movement["designation"]),
            )
            self.governance.record_audit(
                actor_username, "PROFITABILITY_MOVEMENT_APPROVED", "Profitability_Movements", movement_id,
                movement["destination_period_id"], new_values={"status": "APPROVED"},
            )
        return success

    def void_movement(self, movement_id, actor_username, reason):
        if not (reason or "").strip():
            raise ValueError("A reason is required to void a profitability movement.")
        if not self.governance.has_role(actor_username, {"ADMIN"}):
            raise PermissionError("Only an administrator can void profitability movements.")
        movement = self.db.fetch_one(
            "SELECT * FROM Profitability_Movements WHERE id_movement = %s", (movement_id,)
        )
        if not movement or movement["status"] == "VOID":
            raise ValueError("The profitability movement is not available for voiding.")
        success, _ = self.db.execute(
            "UPDATE Profitability_Movements SET status = 'VOID' WHERE id_movement = %s", (movement_id,)
        )
        if success:
            self.governance.record_audit(
                actor_username, "PROFITABILITY_MOVEMENT_VOIDED", "Profitability_Movements", movement_id,
                movement["destination_period_id"], old_values={"status": movement["status"]}, reason=reason.strip(),
            )
        return success

    def list_for_period(self, period_id):
        return self.db.fetch_all(
            """SELECT * FROM Profitability_Movements
               WHERE source_period_id = %s OR destination_period_id = %s
               ORDER BY created_at DESC, id_movement DESC""",
            (period_id, period_id),
        )

    def get_inflow_movements(self, month=None, year=None):
        """Get all approved profitability movements incoming to the destination month/year."""
        query = """
            SELECT pm.*,
                   src.mois AS source_mois, src.annee AS source_annee,
                   dst.mois AS dest_mois, dst.annee AS dest_annee
            FROM Profitability_Movements pm
            JOIN Accounting_Periods src ON pm.source_period_id = src.id_period
            JOIN Accounting_Periods dst ON pm.destination_period_id = dst.id_period
            WHERE pm.status = 'APPROVED'
        """
        params = []
        if month and year:
            query += " AND dst.mois = %s AND dst.annee = %s"
            params.extend([month, year])
        query += " ORDER BY pm.created_at DESC, pm.id_movement DESC"
        return self.db.fetch_all(query, tuple(params) if params else None)

    def get_outflow_movements(self, month=None, year=None):
        """Get all profitability movements originating from the source month/year."""
        query = """
            SELECT pm.*,
                   src.mois AS source_mois, src.annee AS source_annee,
                   dst.mois AS dest_mois, dst.annee AS dest_annee
            FROM Profitability_Movements pm
            JOIN Accounting_Periods src ON pm.source_period_id = src.id_period
            JOIN Accounting_Periods dst ON pm.destination_period_id = dst.id_period
            WHERE pm.status != 'VOID'
        """
        params = []
        if month and year:
            query += " AND src.mois = %s AND src.annee = %s"
            params.extend([month, year])
        query += " ORDER BY pm.created_at DESC, pm.id_movement DESC"
        return self.db.fetch_all(query, tuple(params) if params else None)

    def add_transfer(
        self, source_month, source_year, dest_month, dest_year, amount,
        designation=None, actor_username="system", movement_type="CARRYOVER",
        auto_approve=True,
    ):
        """Create and optionally auto-approve a profitability transfer from source to destination month."""
        if int(source_month) == int(dest_month) and int(source_year) == int(dest_year):
            raise ValueError("Le mois source et le mois de destination doivent être différents.")
        if float(amount) <= 0:
            raise ValueError("Le montant du transfert doit être supérieur à zéro.")

        src_period = self.governance.get_or_create_period(f"{source_year}-{int(source_month):02d}-01", actor_username)
        dst_period = self.governance.get_or_create_period(f"{dest_year}-{int(dest_month):02d}-01", actor_username)

        self.governance.assert_writable_period(f"{source_year}-{int(source_month):02d}-01", actor_username)
        self.governance.assert_writable_period(f"{dest_year}-{int(dest_month):02d}-01", actor_username)

        if not designation or not designation.strip():
            months = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
            dest_name = months[int(dest_month) - 1] if 1 <= int(dest_month) <= 12 else str(dest_month)
            designation = f"MOUVEMENT PROFITABILITÉ - DÉCALÉ VERS MOIS DE {dest_name.upper()} {dest_year}"
        else:
            designation = designation.strip()

        status = "APPROVED" if auto_approve else "PENDING"
        approved_by = actor_username if auto_approve else None

        success, entity_id = self.db.execute(
            """INSERT INTO Profitability_Movements
               (source_period_id, destination_period_id, amount, movement_type, designation, status, approved_by, approved_at, created_by)
               VALUES (%s, %s, %s, %s, %s, %s, %s, CASE WHEN %s = 'APPROVED' THEN NOW() ELSE NULL END, %s)""",
            (src_period["id_period"], dst_period["id_period"], amount, movement_type, designation, status, approved_by, status, actor_username),
        )

        if success and auto_approve:
            self.db.execute(
                """INSERT IGNORE INTO Monthly_Carryovers
                   (period_id, carryover_type, amount, source_period_id, notes)
                   VALUES (%s, 'PROFITABILITY', %s, %s, %s)""",
                (dst_period["id_period"], amount, src_period["id_period"], designation),
            )
            # Sync corresponding records in Mouvement_Coffre
            src_date = f"{source_year}-{int(source_month):02d}-28"
            dst_date = f"{dest_year}-{int(dest_month):02d}-01"
            months = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
            src_name = months[int(source_month) - 1] if 1 <= int(source_month) <= 12 else str(source_month)
            inflow_des = f"MOUVEMENT PROFITABILITÉ - REÇU DE {src_name.upper()} {source_year}"

            self.db.execute(
                """INSERT INTO Mouvement_Coffre (date_transaction, type_operation, categorie_operation, montant, designation, est_paye)
                   VALUES (%s, 'SORTIE', 'TRANSFERT_PROFITABILITE', %s, %s, 1)""",
                (src_date, amount, designation),
            )
            self.db.execute(
                """INSERT INTO Mouvement_Coffre (date_transaction, type_operation, categorie_operation, montant, designation, est_paye)
                   VALUES (%s, 'ENTREE', 'ENTREES_SUPP', %s, %s, 1)""",
                (dst_date, amount, inflow_des),
            )

            self.governance.record_audit(
                actor_username, "PROFITABILITY_MOVEMENT_CREATED", "Profitability_Movements", entity_id,
                dst_period["id_period"],
                new_values={"source_period_id": src_period["id_period"], "destination_period_id": dst_period["id_period"], "amount": float(amount), "movement_type": movement_type, "status": status},
                reason=designation,
            )
        return success, entity_id

    def delete_transfer(self, movement_id, actor_username="system"):
        """Delete an existing profitability transfer and remove associated carryover and coffre entries."""
        movement = self.db.fetch_one("SELECT * FROM Profitability_Movements WHERE id_movement = %s", (movement_id,))
        if not movement:
            return False

        src = self.db.fetch_one("SELECT * FROM Accounting_Periods WHERE id_period = %s", (movement["source_period_id"],))
        dst = self.db.fetch_one("SELECT * FROM Accounting_Periods WHERE id_period = %s", (movement["destination_period_id"],))
        if src:
            self.governance.assert_writable_period(f"{src['annee']}-{int(src['mois']):02d}-01", actor_username)

        # Remove corresponding carryover entry
        self.db.execute(
            "DELETE FROM Monthly_Carryovers WHERE period_id = %s AND source_period_id = %s AND carryover_type = 'PROFITABILITY'",
            (movement["destination_period_id"], movement["source_period_id"]),
        )

        # Clean Mouvement_Coffre entries for this movement
        if movement.get("designation"):
            self.db.execute(
                "DELETE FROM Mouvement_Coffre WHERE type_operation = 'SORTIE' AND designation = %s",
                (movement["designation"],),
            )
        if src:
            months = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
            src_name = months[int(src["mois"]) - 1] if 1 <= int(src["mois"]) <= 12 else str(src["mois"])
            inflow_des = f"MOUVEMENT PROFITABILITÉ - REÇU DE {src_name.upper()} {src['annee']}"
            self.db.execute(
                "DELETE FROM Mouvement_Coffre WHERE type_operation = 'ENTREE' AND designation = %s",
                (inflow_des,),
            )

        success, _ = self.db.execute("DELETE FROM Profitability_Movements WHERE id_movement = %s", (movement_id,))
        if success:
            self.governance.record_audit(
                actor_username, "PROFITABILITY_MOVEMENT_DELETED", "Profitability_Movements", movement_id,
                movement["source_period_id"], old_values=movement, reason="Suppression mouvement profitabilité",
            )
        return success

    def update_transfer(
        self, movement_id, dest_month, dest_year, amount,
        designation=None, actor_username="system",
    ):
        """Update destination, amount, and designation of an existing movement."""
        movement = self.db.fetch_one("SELECT * FROM Profitability_Movements WHERE id_movement = %s", (movement_id,))
        if not movement:
            return False

        src = self.db.fetch_one("SELECT * FROM Accounting_Periods WHERE id_period = %s", (movement["source_period_id"],))
        if not src:
            return False

        if int(src["mois"]) == int(dest_month) and int(src["annee"]) == int(dest_year):
            raise ValueError("Le mois source et le mois de destination doivent être différents.")
        if float(amount) <= 0:
            raise ValueError("Le montant du transfert doit être supérieur à zéro.")

        self.governance.assert_writable_period(f"{src['annee']}-{int(src['mois']):02d}-01", actor_username)
        dst_period = self.governance.get_or_create_period(f"{dest_year}-{int(dest_month):02d}-01", actor_username)
        self.governance.assert_writable_period(f"{dest_year}-{int(dest_month):02d}-01", actor_username)

        months = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
        if not designation or not designation.strip():
            dest_name = months[int(dest_month) - 1] if 1 <= int(dest_month) <= 12 else str(dest_month)
            new_designation = f"MOUVEMENT PROFITABILITÉ - DÉCALÉ VERS MOIS DE {dest_name.upper()} {dest_year}"
        else:
            new_designation = designation.strip()

        old_des = movement.get("designation")

        # Clean old carryover & Mouvement_Coffre
        self.db.execute(
            "DELETE FROM Monthly_Carryovers WHERE period_id = %s AND source_period_id = %s AND carryover_type = 'PROFITABILITY'",
            (movement["destination_period_id"], movement["source_period_id"]),
        )
        if old_des:
            self.db.execute("DELETE FROM Mouvement_Coffre WHERE type_operation = 'SORTIE' AND designation = %s", (old_des,))
            src_name = months[int(src["mois"]) - 1] if 1 <= int(src["mois"]) <= 12 else str(src["mois"])
            old_inflow_des = f"MOUVEMENT PROFITABILITÉ - REÇU DE {src_name.upper()} {src['annee']}"
            self.db.execute("DELETE FROM Mouvement_Coffre WHERE type_operation = 'ENTREE' AND designation = %s", (old_inflow_des,))

        success, _ = self.db.execute(
            """UPDATE Profitability_Movements
               SET destination_period_id = %s, amount = %s, designation = %s
               WHERE id_movement = %s""",
            (dst_period["id_period"], amount, new_designation, movement_id),
        )

        if success and movement.get("status") == "APPROVED":
            self.db.execute(
                """INSERT IGNORE INTO Monthly_Carryovers
                   (period_id, carryover_type, amount, source_period_id, notes)
                   VALUES (%s, 'PROFITABILITY', %s, %s, %s)""",
                (dst_period["id_period"], amount, movement["source_period_id"], new_designation),
            )
            # Re-insert updated Mouvement_Coffre entries
            src_date = f"{src['annee']}-{int(src['mois']):02d}-28"
            dst_date = f"{dest_year}-{int(dest_month):02d}-01"
            src_name = months[int(src["mois"]) - 1] if 1 <= int(src["mois"]) <= 12 else str(src["mois"])
            inflow_des = f"MOUVEMENT PROFITABILITÉ - REÇU DE {src_name.upper()} {src['annee']}"

            self.db.execute(
                """INSERT INTO Mouvement_Coffre (date_transaction, type_operation, categorie_operation, montant, designation, est_paye)
                   VALUES (%s, 'SORTIE', 'TRANSFERT_PROFITABILITE', %s, %s, 1)""",
                (src_date, amount, new_designation),
            )
            self.db.execute(
                """INSERT INTO Mouvement_Coffre (date_transaction, type_operation, categorie_operation, montant, designation, est_paye)
                   VALUES (%s, 'ENTREE', 'ENTREES_SUPP', %s, %s, 1)""",
                (dst_date, amount, inflow_des),
            )

            self.governance.record_audit(
                actor_username, "PROFITABILITY_MOVEMENT_UPDATED", "Profitability_Movements", movement_id,
                dst_period["id_period"],
                new_values={"destination_period_id": dst_period["id_period"], "amount": float(amount), "designation": new_designation},
                reason=new_designation,
            )
        return success


