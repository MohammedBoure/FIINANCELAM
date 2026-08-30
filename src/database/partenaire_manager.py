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
