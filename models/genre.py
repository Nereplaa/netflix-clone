from models.db import execute_query


class Genre:
    def __init__(self, data):
        self.id = data['tur_id']
        self.adi = data['tur_adi']

    @staticmethod
    def get_all():
        return execute_query("SELECT * FROM Tur ORDER BY tur_adi", fetch=True)

    @staticmethod
    def find_by_id(tid):
        row = execute_query(
            "SELECT * FROM Tur WHERE tur_id=%s", (tid,), fetch_one=True
        )
        return Genre(row) if row else None

    @staticmethod
    def create(tur_adi):
        return execute_query("INSERT INTO Tur (tur_adi) VALUES (%s)", (tur_adi,))

    @staticmethod
    def update(tid, tur_adi):
        execute_query("UPDATE Tur SET tur_adi=%s WHERE tur_id=%s", (tur_adi, tid))

    @staticmethod
    def delete(tid):
        in_use = execute_query(
            "SELECT COUNT(*) AS cnt FROM ProgramTur WHERE tur_id=%s", (tid,), fetch_one=True
        )
        if in_use and in_use['cnt'] > 0:
            raise ValueError("Bu türe bağlı içerik var. Önce içerikleri güncelleyin.")
        execute_query("DELETE FROM Tur WHERE tur_id=%s", (tid,))
