class PartenaireManager:
    def __init__(self, db_instance):
        self.db = db_instance

    def get_partenaires(self):
        query = "SELECT * FROM Partenaires"
        return self.db.fetch_all(query)

    def add_partenaire(self, data_dict_or_name, type_partenaire=None, solde_initial=None):
        if isinstance(data_dict_or_name, dict):
            data = data_dict_or_name
            cols = ", ".join(data.keys())
            placeholders = ", ".join(["%s"] * len(data))
            query = f"INSERT INTO Partenaires ({cols}) VALUES ({placeholders})"
            success, _ = self.db.execute(query, tuple(data.values()))
            return success
        else:
            query = "INSERT INTO Partenaires (nom_partenaire, type_partenaire, solde_initial) VALUES (%s, %s, %s)"
            params = (data_dict_or_name, type_partenaire, solde_initial)
            success, _ = self.db.execute(query, params)
            return success

    def get_operations(self, month=None, year=None):
        query = """
            SELECT o.id_operation, o.date_operation, p.nom_partenaire, o.type_document, o.montant_total, o.date_reception, o.etat_paiement, o.observation
            FROM Operations_Partenaires o
            JOIN Partenaires p ON o.id_partenaire = p.id_partenaire
        """
        params = []
        if month and year:
            query += " WHERE MONTH(o.date_operation) = %s AND YEAR(o.date_operation) = %s"
            params.extend([month, year])
        query += " ORDER BY o.date_operation DESC"
        if not (month and year):
            query += " LIMIT 50"
        return self.db.fetch_all(query, tuple(params) if params else None)

    def get_operations_list(self):
        query = """
            SELECT o.id_operation, p.nom_partenaire, o.date_operation, o.montant_total 
            FROM Operations_Partenaires o
            JOIN Partenaires p ON o.id_partenaire = p.id_partenaire
            ORDER BY o.date_operation DESC
        """
        return self.db.fetch_all(query)

    def add_operation(self, id_partenaire, type_document, date_operation, date_reception, montant_total, etat_paiement, observation):
        query = """
            INSERT INTO Operations_Partenaires (id_partenaire, type_document, date_operation, date_reception, montant_total, etat_paiement, observation)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        params = (id_partenaire, type_document, date_operation, date_reception, montant_total, etat_paiement, observation)
        success, _ = self.db.execute(query, params)
        return success

    def add_paiement(self, id_operation, date_paiement, montant_verse, mode_paiement, reference_paiement, observations):
        query = """
            INSERT INTO Paiements_Partenaires (id_operation, date_paiement, montant_verse, mode_paiement, reference_paiement, observations)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        params = (id_operation, date_paiement, montant_verse, mode_paiement, reference_paiement, observations)
        success, _ = self.db.execute(query, params)
        return success

    def get_partenaires_state(self, type_partenaire, month, year):
        type_filter = ""
        type_params = []
        if type_partenaire and type_partenaire != "TOUS":
            type_filter = "WHERE p.type_partenaire = %s"
            type_params.append(type_partenaire)
            
        if month and year:
            query = f"""
                SELECT 
                    p.id_partenaire,
                    p.nom_partenaire,
                    p.type_partenaire,
                    IFNULL(cur_op.montant, 0) AS montant,
                    IFNULL(cur_pay.versement, 0) AS versement,
                    cur_op.date_reception AS date_reception,
                    cur_pay.mode_paiement AS mode_paiement,
                    IFNULL(p.solde_initial, 0) + IFNULL(prev_op.prev_montant, 0) - IFNULL(prev_pay.prev_versement, 0) AS reste_mois_precedants,
                    cur_op.remarques AS remarques
                FROM Partenaires p
                LEFT JOIN (
                    SELECT 
                        id_partenaire,
                        SUM(montant_total) AS montant,
                        MAX(date_reception) AS date_reception,
                        GROUP_CONCAT(observation SEPARATOR '; ') AS remarques
                    FROM Operations_Partenaires
                    WHERE MONTH(date_operation) = %s AND YEAR(date_operation) = %s
                    GROUP BY id_partenaire
                ) cur_op ON p.id_partenaire = cur_op.id_partenaire
                LEFT JOIN (
                    SELECT 
                        o.id_partenaire,
                        SUM(pm.montant_verse) AS versement,
                        SUBSTRING_INDEX(GROUP_CONCAT(pm.mode_paiement ORDER BY pm.date_paiement DESC, pm.id_paiement DESC), ',', 1) AS mode_paiement
                    FROM Paiements_Partenaires pm
                    JOIN Operations_Partenaires o ON pm.id_operation = o.id_operation
                    WHERE MONTH(pm.date_paiement) = %s AND YEAR(pm.date_paiement) = %s
                    GROUP BY o.id_partenaire
                ) cur_pay ON p.id_partenaire = cur_pay.id_partenaire
                LEFT JOIN (
                    SELECT 
                        id_partenaire,
                        SUM(montant_total) AS prev_montant
                    FROM Operations_Partenaires
                    WHERE (YEAR(date_operation) < %s OR (YEAR(date_operation) = %s AND MONTH(date_operation) < %s))
                    GROUP BY id_partenaire
                ) prev_op ON p.id_partenaire = prev_op.id_partenaire
                LEFT JOIN (
                    SELECT 
                        o.id_partenaire,
                        SUM(pm.montant_verse) AS prev_versement
                    FROM Paiements_Partenaires pm
                    JOIN Operations_Partenaires o ON pm.id_operation = o.id_operation
                    WHERE (YEAR(pm.date_paiement) < %s OR (YEAR(pm.date_paiement) = %s AND MONTH(pm.date_paiement) < %s))
                    GROUP BY o.id_partenaire
                ) prev_pay ON p.id_partenaire = prev_pay.id_partenaire
                {type_filter}
                ORDER BY p.nom_partenaire ASC
            """
            params = [
                month, year,
                month, year,
                year, year, month,
                year, year, month,
            ] + type_params
        else:
            query = f"""
                SELECT 
                    p.id_partenaire,
                    p.nom_partenaire,
                    p.type_partenaire,
                    IFNULL(all_op.montant, 0) AS montant,
                    IFNULL(all_pay.versement, 0) AS versement,
                    all_op.date_reception AS date_reception,
                    all_pay.mode_paiement AS mode_paiement,
                    IFNULL(p.solde_initial, 0) AS reste_mois_precedants,
                    all_op.remarques AS remarques
                FROM Partenaires p
                LEFT JOIN (
                    SELECT 
                        id_partenaire,
                        SUM(montant_total) AS montant,
                        MAX(date_reception) AS date_reception,
                        GROUP_CONCAT(observation SEPARATOR '; ') AS remarques
                    FROM Operations_Partenaires
                    GROUP BY id_partenaire
                ) all_op ON p.id_partenaire = all_op.id_partenaire
                LEFT JOIN (
                    SELECT 
                        o.id_partenaire,
                        SUM(pm.montant_verse) AS versement,
                        SUBSTRING_INDEX(GROUP_CONCAT(pm.mode_paiement ORDER BY pm.date_paiement DESC, pm.id_paiement DESC), ',', 1) AS mode_paiement
                    FROM Paiements_Partenaires pm
                    JOIN Operations_Partenaires o ON pm.id_operation = o.id_operation
                    GROUP BY o.id_partenaire
                ) all_pay ON p.id_partenaire = all_pay.id_partenaire
                {type_filter}
                ORDER BY p.nom_partenaire ASC
            """
            params = type_params
            
        data = self.db.fetch_all(query, tuple(params) if params else None)
        for row in data:
            row['montant'] = float(row['montant'] or 0.0)
            row['versement'] = float(row['versement'] or 0.0)
            row['reste'] = row['montant'] - row['versement']
            row['reste_mois_precedants'] = float(row['reste_mois_precedants'] or 0.0)
            row['reste_total'] = row['reste'] + row['reste_mois_precedants']
        return data

    def get_partner_ledger(self, id_partenaire, month=None, year=None):
        query = """
            SELECT 
                o.id_operation,
                o.date_operation,
                o.type_document,
                o.montant_total,
                o.date_reception,
                o.etat_paiement,
                o.observation,
                IFNULL((SELECT SUM(montant_verse) FROM Paiements_Partenaires WHERE id_operation = o.id_operation), 0) AS total_verse,
                (SELECT GROUP_CONCAT(date_paiement ORDER BY date_paiement) FROM Paiements_Partenaires WHERE id_operation = o.id_operation) AS dates_paiement
            FROM Operations_Partenaires o
            WHERE o.id_partenaire = %s
        """
        params = [id_partenaire]
        if month and year:
            query += " AND MONTH(o.date_operation) = %s AND YEAR(o.date_operation) = %s"
            params.extend([month, year])
        query += " ORDER BY o.date_operation ASC"
        
        data = self.db.fetch_all(query, tuple(params))
        for row in data:
            row['montant_total'] = float(row['montant_total'])
            row['total_verse'] = float(row['total_verse'])
            row['reste'] = row['montant_total'] - row['total_verse']
            if row['total_verse'] == 0:
                row['statut'] = "Non Payé"
            elif row['reste'] <= 0:
                row['statut'] = "Payé"
            else:
                row['statut'] = "Partiel"
                
            if row['dates_paiement']:
                first_pay_date = row['dates_paiement'].split(',')[0]
                row['mois_paiement'] = first_pay_date
            else:
                row['mois_paiement'] = "-"
        return data

    def get_partner_info(self, id_partenaire):
        query = "SELECT * FROM Partenaires WHERE id_partenaire = %s"
        return self.db.fetch_one(query, (id_partenaire,))

    def get_operations_list_by_partner(self, id_partenaire):
        query = """
            SELECT o.id_operation, p.nom_partenaire, o.date_operation, o.montant_total 
            FROM Operations_Partenaires o
            JOIN Partenaires p ON o.id_partenaire = p.id_partenaire
            WHERE o.id_partenaire = %s
            ORDER BY o.date_operation DESC
        """
        return self.db.fetch_all(query, (id_partenaire,))

    # -------------------------------------------------------------------------
    # Invoicing System (Factures Partenaires & Lignes)
    # -------------------------------------------------------------------------
    def get_factures(self, id_partenaire=None, month=None, year=None, type_facture=None, search=None):
        query = """
            SELECT 
                f.id_facture,
                f.id_partenaire,
                p.nom_partenaire,
                p.type_partenaire,
                f.numero_facture,
                f.type_facture,
                f.date_facture,
                f.date_debut,
                f.date_fin,
                f.taux_tva,
                f.montant_ht,
                f.montant_tva,
                f.montant_ttc,
                f.montant_en_lettres,
                f.statut_paiement,
                f.notes,
                f.id_operation,
                (SELECT COUNT(*) FROM Facture_Lignes fl WHERE fl.id_facture = f.id_facture) AS nb_lignes
            FROM Factures_Partenaires f
            JOIN Partenaires p ON f.id_partenaire = p.id_partenaire
            WHERE 1=1
        """
        params = []
        if id_partenaire:
            query += " AND f.id_partenaire = %s"
            params.append(id_partenaire)
        if month and month > 0:
            query += " AND MONTH(f.date_facture) = %s"
            params.append(month)
        if year and year > 0:
            query += " AND YEAR(f.date_facture) = %s"
            params.append(year)
        if type_facture and type_facture != "TOUS":
            query += " AND f.type_facture = %s"
            params.append(type_facture)
        if search:
            s = f"%{search}%"
            query += " AND (f.numero_facture LIKE %s OR p.nom_partenaire LIKE %s OR f.notes LIKE %s)"
            params.extend([s, s, s])

        query += " ORDER BY f.date_facture DESC, f.id_facture DESC"
        data = self.db.fetch_all(query, tuple(params) if params else None)
        for row in data:
            row['montant_ht'] = float(row.get('montant_ht') or 0.0)
            row['montant_tva'] = float(row.get('montant_tva') or 0.0)
            row['montant_ttc'] = float(row.get('montant_ttc') or 0.0)
            row['taux_tva'] = float(row.get('taux_tva') or 0.0)
        return data

    def get_facture(self, id_facture):
        query = """
            SELECT 
                f.*,
                p.nom_partenaire,
                p.type_partenaire,
                p.address_line1,
                p.address_line2,
                p.city,
                p.tax_id_number AS nif_partenaire,
                p.commercial_reg_no,
                p.phone AS phone_partenaire,
                p.email AS email_partenaire
            FROM Factures_Partenaires f
            JOIN Partenaires p ON f.id_partenaire = p.id_partenaire
            WHERE f.id_facture = %s
        """
        row = self.db.fetch_one(query, (id_facture,))
        if row:
            row['montant_ht'] = float(row.get('montant_ht') or 0.0)
            row['montant_tva'] = float(row.get('montant_tva') or 0.0)
            row['montant_ttc'] = float(row.get('montant_ttc') or 0.0)
            row['taux_tva'] = float(row.get('taux_tva') or 0.0)
        return row

    def get_facture_lignes(self, id_facture):
        query = """
            SELECT * FROM Facture_Lignes
            WHERE id_facture = %s
            ORDER BY numero_ordre ASC, id_ligne ASC
        """
        data = self.db.fetch_all(query, (id_facture,))
        for row in data:
            row['quantite'] = float(row.get('quantite') or 1.0)
            row['prix_unitaire'] = float(row.get('prix_unitaire') or 0.0)
            row['taux_couverture'] = float(row.get('taux_couverture') or 100.0)
            row['montant_ht'] = float(row.get('montant_ht') or 0.0)
        return data

    def get_next_invoice_number(self, year=None):
        import datetime
        y = int(year) if year else datetime.date.today().year
        prefix = f"{y}/"
        query = """
            SELECT numero_facture FROM Factures_Partenaires
            WHERE numero_facture LIKE %s
            ORDER BY id_facture DESC
        """
        rows = self.db.fetch_all(query, (f"{prefix}%",))
        max_num = 0
        for r in rows:
            num_str = str(r['numero_facture'])
            if num_str.startswith(prefix):
                suffix = num_str[len(prefix):]
                try:
                    val = int(suffix)
                    if val > max_num:
                        max_num = val
                except ValueError:
                    pass
        return f"{y}/{max_num + 1:03d}"

    def add_facture(self, id_partenaire, numero_facture, type_facture, date_facture,
                    date_debut, date_fin, taux_tva, montant_ht, montant_tva, montant_ttc,
                    montant_en_lettres, statut_paiement, notes, lignes, sync_operation=True):
        id_op = None
        if sync_operation:
            # Create matching financial operation
            obs = f"Facture N° {numero_facture}"
            if notes:
                obs += f" - {notes}"
            q_op = """
                INSERT INTO Operations_Partenaires (id_partenaire, type_document, date_operation, date_reception, montant_total, etat_paiement, observation)
                VALUES (%s, 'FACTURE', %s, %s, %s, %s, %s)
            """
            success_op, last_id = self.db.execute(
                q_op, (id_partenaire, date_facture, date_facture, montant_ttc, statut_paiement, obs)
            )
            if success_op:
                id_op = last_id

        q_fac = """
            INSERT INTO Factures_Partenaires (
                id_partenaire, id_operation, numero_facture, type_facture,
                date_facture, date_debut, date_fin, taux_tva,
                montant_ht, montant_tva, montant_ttc, montant_en_lettres,
                statut_paiement, notes
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        params_fac = (
            id_partenaire, id_op, numero_facture, type_facture,
            date_facture, date_debut, date_fin, taux_tva,
            montant_ht, montant_tva, montant_ttc, montant_en_lettres,
            statut_paiement, notes
        )
        success_fac, id_facture = self.db.execute(q_fac, params_fac)
        if not success_fac or not id_facture:
            return None

        # Insert lines
        self._insert_facture_lignes(id_facture, lignes)
        return id_facture

    def update_facture(self, id_facture, id_partenaire, numero_facture, type_facture, date_facture,
                       date_debut, date_fin, taux_tva, montant_ht, montant_tva, montant_ttc,
                       montant_en_lettres, statut_paiement, notes, lignes, sync_operation=True):
        current = self.get_facture(id_facture)
        if not current:
            return False

        id_op = current.get('id_operation')
        obs = f"Facture N° {numero_facture}"
        if notes:
            obs += f" - {notes}"

        if sync_operation:
            if id_op:
                q_op = """
                    UPDATE Operations_Partenaires
                    SET id_partenaire = %s, date_operation = %s, montant_total = %s, etat_paiement = %s, observation = %s
                    WHERE id_operation = %s
                """
                self.db.execute(q_op, (id_partenaire, date_facture, montant_ttc, statut_paiement, obs, id_op))
            else:
                q_op = """
                    INSERT INTO Operations_Partenaires (id_partenaire, type_document, date_operation, date_reception, montant_total, etat_paiement, observation)
                    VALUES (%s, 'FACTURE', %s, %s, %s, %s, %s)
                """
                s_op, new_id_op = self.db.execute(q_op, (id_partenaire, date_facture, date_facture, montant_ttc, statut_paiement, obs))
                if s_op:
                    id_op = new_id_op

        q_fac = """
            UPDATE Factures_Partenaires
            SET id_partenaire = %s, id_operation = %s, numero_facture = %s, type_facture = %s,
                date_facture = %s, date_debut = %s, date_fin = %s, taux_tva = %s,
                montant_ht = %s, montant_tva = %s, montant_ttc = %s, montant_en_lettres = %s,
                statut_paiement = %s, notes = %s
            WHERE id_facture = %s
        """
        params_fac = (
            id_partenaire, id_op, numero_facture, type_facture,
            date_facture, date_debut, date_fin, taux_tva,
            montant_ht, montant_tva, montant_ttc, montant_en_lettres,
            statut_paiement, notes, id_facture
        )
        success_fac, _ = self.db.execute(q_fac, params_fac)
        if not success_fac:
            return False

        # Replace lines
        self.db.execute("DELETE FROM Facture_Lignes WHERE id_facture = %s", (id_facture,))
        self._insert_facture_lignes(id_facture, lignes)
        return True

    def delete_facture(self, id_facture):
        current = self.get_facture(id_facture)
        if not current:
            return False
        id_op = current.get('id_operation')
        if id_op:
            self.db.execute("DELETE FROM Operations_Partenaires WHERE id_operation = %s", (id_op,))
        success, _ = self.db.execute("DELETE FROM Factures_Partenaires WHERE id_facture = %s", (id_facture,))
        return success

    def _insert_facture_lignes(self, id_facture, lignes):
        if not lignes:
            return
        q_ligne = """
            INSERT INTO Facture_Lignes (
                id_facture, numero_ordre, date_saisie, numero_carte,
                beneficiaire, patient, code_analyse, designation_analyse,
                quantite, prix_unitaire, taux_couverture, montant_ht
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        for idx, line in enumerate(lignes):
            order = line.get('numero_ordre', idx + 1)
            date_s = line.get('date_saisie')
            carte = line.get('numero_carte')
            benef = line.get('beneficiaire')
            patient = line.get('patient')
            code = line.get('code_analyse')
            desig = line.get('designation_analyse')
            qty = float(line.get('quantite') or 1.0)
            pu = float(line.get('prix_unitaire') or 0.0)
            couv = float(line.get('taux_couverture') or 100.0)
            m_ht = float(line.get('montant_ht') or (qty * pu * (couv / 100.0)))
            self.db.execute(
                q_ligne,
                (id_facture, order, date_s, carte, benef, patient, code, desig, qty, pu, couv, m_ht)
            )

    def get_analyses_catalog(self):
        query = "SELECT * FROM Nomenclature_Analyses ORDER BY code_analyse ASC"
        return self.db.fetch_all(query)

    def add_or_update_analyse(self, code_analyse, designation, prix_unitaire):
        query = """
            INSERT INTO Nomenclature_Analyses (code_analyse, designation, prix_unitaire)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE designation = VALUES(designation), prix_unitaire = VALUES(prix_unitaire)
        """
        success, _ = self.db.execute(query, (code_analyse, designation, prix_unitaire))
        return success

