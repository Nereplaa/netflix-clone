from models.db import execute_query


class Favorite:

    @staticmethod
    def is_favorite(kullanici_id, program_id):
        row = execute_query(
            "SELECT 1 FROM Favori WHERE kullanici_id=%s AND program_id=%s",
            (kullanici_id, program_id), fetch_one=True
        )
        return bool(row)

    @staticmethod
    def toggle(kullanici_id, program_id):
        if Favorite.is_favorite(kullanici_id, program_id):
            execute_query(
                "DELETE FROM Favori WHERE kullanici_id=%s AND program_id=%s",
                (kullanici_id, program_id)
            )
            return False
        else:
            execute_query(
                "INSERT IGNORE INTO Favori (kullanici_id, program_id) VALUES (%s, %s)",
                (kullanici_id, program_id)
            )
            return True

    @staticmethod
    def get_user_favorites(kullanici_id, tur_id=None):
        base = """
            SELECT p.*,
                   GROUP_CONCAT(DISTINCT t.tur_adi ORDER BY t.tur_adi SEPARATOR ', ') AS turler,
                   COALESCE(AVG(kp2.puan), 0) AS ortalama_puan,
                   f.ekleme_tarihi
            FROM Favori f
            JOIN Program p  ON f.program_id = p.program_id
            LEFT JOIN ProgramTur pt ON p.program_id = pt.program_id
            LEFT JOIN Tur t         ON pt.tur_id = t.tur_id
            LEFT JOIN KullaniciProgram kp2 ON p.program_id = kp2.program_id AND kp2.puan IS NOT NULL
            WHERE f.kullanici_id = %s
        """
        params = [kullanici_id]
        if tur_id:
            base += " AND pt.tur_id = %s"
            params.append(tur_id)
        base += " GROUP BY p.program_id ORDER BY f.ekleme_tarihi DESC"
        return execute_query(base, tuple(params), fetch=True)
