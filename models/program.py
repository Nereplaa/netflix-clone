from models.db import execute_query


class Program:
    def __init__(self, data):
        self.id = data['program_id']
        self.adi = data['program_adi']
        self.aciklama = data.get('aciklama', '')
        self.tipi = data['program_tipi']
        self.bolum_sayisi = data.get('bolum_sayisi', 1)
        self.bolum_uzunlugu = data.get('bolum_uzunlugu', 90)
        self.yayin_yili = data.get('yayin_yili')
        self.toplam_izlenme = data.get('toplam_izlenme', 0)

    @staticmethod
    def _base_select(kullanici_id=None):
        fav_col = ""
        if kullanici_id:
            fav_col = f"""
                , EXISTS(
                    SELECT 1 FROM Favori fv
                    WHERE fv.program_id = p.program_id AND fv.kullanici_id = {int(kullanici_id)}
                ) AS is_favorite
                , (
                    SELECT kp2.puan FROM KullaniciProgram kp2
                    WHERE kp2.program_id = p.program_id AND kp2.kullanici_id = {int(kullanici_id)}
                ) AS user_puan
                , (
                    SELECT kp3.tamamlandi FROM KullaniciProgram kp3
                    WHERE kp3.program_id = p.program_id AND kp3.kullanici_id = {int(kullanici_id)}
                ) AS user_tamamlandi
            """
        return f"""
            SELECT p.*,
                   GROUP_CONCAT(DISTINCT t.tur_adi ORDER BY t.tur_adi SEPARATOR ', ') AS turler,
                   COALESCE(AVG(kp.puan), 0)                                           AS ortalama_puan
                   {fav_col}
            FROM Program p
            LEFT JOIN ProgramTur pt ON p.program_id = pt.program_id
            LEFT JOIN Tur t         ON pt.tur_id = t.tur_id
            LEFT JOIN KullaniciProgram kp ON p.program_id = kp.program_id AND kp.puan IS NOT NULL
        """

    @staticmethod
    def search(q=None, tur_id=None, tipi=None, yayin_yili=None,
               min_puan=None, siralama=None, kullanici_id=None):
        sql = Program._base_select(kullanici_id)
        conditions = []
        params = []

        if q:
            conditions.append("p.program_adi LIKE %s")
            params.append(f"%{q}%")
        if tipi:
            conditions.append("p.program_tipi = %s")
            params.append(tipi)
        if yayin_yili:
            conditions.append("p.yayin_yili = %s")
            params.append(int(yayin_yili))
        if tur_id:
            conditions.append("""p.program_id IN (
                SELECT pt2.program_id FROM ProgramTur pt2 WHERE pt2.tur_id = %s)""")
            params.append(int(tur_id))

        if conditions:
            sql += " WHERE " + " AND ".join(conditions)

        sql += " GROUP BY p.program_id"

        if min_puan:
            sql += " HAVING ortalama_puan >= %s"
            params.append(float(min_puan))

        order_map = {
            'puan': 'ortalama_puan DESC',
            'izlenme': 'p.toplam_izlenme DESC',
            'yil': 'p.yayin_yili DESC',
            'ad': 'p.program_adi ASC',
        }
        sql += f" ORDER BY {order_map.get(siralama, 'p.program_id DESC')}"

        return execute_query(sql, tuple(params), fetch=True)

    @staticmethod
    def find_by_id(pid, kullanici_id=None):
        sql = Program._base_select(kullanici_id)
        sql += " WHERE p.program_id = %s GROUP BY p.program_id"
        return execute_query(sql, (pid,), fetch_one=True)

    @staticmethod
    def get_episodes(program_id):
        return execute_query(
            "SELECT * FROM Bolum WHERE program_id=%s ORDER BY bolum_no",
            (program_id,), fetch=True
        )

    @staticmethod
    def create(program_adi, aciklama, program_tipi, bolum_sayisi, bolum_uzunlugu, yayin_yili, tur_ids):
        pid = execute_query("""
            INSERT INTO Program (program_adi, aciklama, program_tipi, bolum_sayisi, bolum_uzunlugu, yayin_yili)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (program_adi, aciklama, program_tipi, bolum_sayisi, bolum_uzunlugu, yayin_yili))

        for tid in tur_ids:
            execute_query(
                "INSERT IGNORE INTO ProgramTur (program_id, tur_id) VALUES (%s, %s)", (pid, int(tid))
            )

        if program_tipi in ('Dizi', 'Tv Show'):
            for i in range(1, int(bolum_sayisi) + 1):
                execute_query(
                    "INSERT INTO Bolum (program_id, bolum_no, bolum_adi, sure) VALUES (%s,%s,%s,%s)",
                    (pid, i, f"Bölüm {i}", bolum_uzunlugu)
                )
        else:
            execute_query(
                "INSERT INTO Bolum (program_id, bolum_no, bolum_adi, sure) VALUES (%s,1,'Film',%s)",
                (pid, bolum_uzunlugu)
            )
        return pid

    @staticmethod
    def update(pid, program_adi, aciklama, program_tipi, bolum_sayisi, bolum_uzunlugu, yayin_yili, tur_ids):
        execute_query("""
            UPDATE Program SET program_adi=%s, aciklama=%s, program_tipi=%s,
                               bolum_sayisi=%s, bolum_uzunlugu=%s, yayin_yili=%s
            WHERE program_id=%s
        """, (program_adi, aciklama, program_tipi, bolum_sayisi, bolum_uzunlugu, yayin_yili, pid))

        execute_query("DELETE FROM ProgramTur WHERE program_id=%s", (pid,))
        for tid in tur_ids:
            execute_query(
                "INSERT IGNORE INTO ProgramTur (program_id, tur_id) VALUES (%s,%s)", (pid, int(tid))
            )

    @staticmethod
    def delete(pid):
        execute_query("DELETE FROM Program WHERE program_id=%s", (pid,))

    @staticmethod
    def get_recommendations(kullanici_id, limit=6):
        """6 recommendations: top-2 per each of user's 3 favorite genres, not yet watched."""
        rows = execute_query("""
            SELECT DISTINCT t.tur_id
            FROM KullaniciTur kt
            JOIN Tur t ON kt.tur_id = t.tur_id
            WHERE kt.kullanici_id = %s
            LIMIT 3
        """, (kullanici_id,), fetch=True)

        results = []
        seen = set()
        for row in rows:
            tid = row['tur_id']
            recs = execute_query("""
                SELECT p.*,
                       GROUP_CONCAT(DISTINCT t2.tur_adi ORDER BY t2.tur_adi SEPARATOR ', ') AS turler,
                       COALESCE(AVG(kp.puan), 0) AS ortalama_puan
                FROM Program p
                JOIN ProgramTur pt  ON p.program_id = pt.program_id AND pt.tur_id = %s
                LEFT JOIN ProgramTur pt2 ON p.program_id = pt2.program_id
                LEFT JOIN Tur t2        ON pt2.tur_id = t2.tur_id
                LEFT JOIN KullaniciProgram kp ON p.program_id = kp.program_id AND kp.puan IS NOT NULL
                WHERE p.program_id NOT IN (
                    SELECT kp2.program_id FROM KullaniciProgram kp2 WHERE kp2.kullanici_id = %s
                )
                GROUP BY p.program_id
                ORDER BY ortalama_puan DESC
                LIMIT 2
            """, (tid, kullanici_id), fetch=True)

            for r in recs:
                if r['program_id'] not in seen:
                    seen.add(r['program_id'])
                    results.append(r)

        return results[:limit]

    @staticmethod
    def get_top_rated(limit=10):
        return execute_query("""
            SELECT p.*,
                   GROUP_CONCAT(DISTINCT t.tur_adi ORDER BY t.tur_adi SEPARATOR ', ') AS turler,
                   COALESCE(AVG(kp.puan), 0) AS ortalama_puan
            FROM Program p
            LEFT JOIN ProgramTur pt ON p.program_id = pt.program_id
            LEFT JOIN Tur t         ON pt.tur_id = t.tur_id
            LEFT JOIN KullaniciProgram kp ON p.program_id = kp.program_id AND kp.puan IS NOT NULL
            GROUP BY p.program_id
            HAVING ortalama_puan > 0
            ORDER BY ortalama_puan DESC
            LIMIT %s
        """, (limit,), fetch=True)

    @staticmethod
    def get_most_watched(limit=10):
        return execute_query("""
            SELECT p.*,
                   GROUP_CONCAT(DISTINCT t.tur_adi ORDER BY t.tur_adi SEPARATOR ', ') AS turler,
                   COALESCE(AVG(kp.puan), 0) AS ortalama_puan
            FROM Program p
            LEFT JOIN ProgramTur pt ON p.program_id = pt.program_id
            LEFT JOIN Tur t         ON pt.tur_id = t.tur_id
            LEFT JOIN KullaniciProgram kp ON p.program_id = kp.program_id AND kp.puan IS NOT NULL
            GROUP BY p.program_id
            ORDER BY p.toplam_izlenme DESC
            LIMIT %s
        """, (limit,), fetch=True)
