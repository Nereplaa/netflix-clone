from models.db import execute_query


class WatchHistory:

    @staticmethod
    def get_progress(kullanici_id, program_id):
        return execute_query(
            "SELECT * FROM KullaniciProgram WHERE kullanici_id=%s AND program_id=%s",
            (kullanici_id, program_id), fetch_one=True
        )

    @staticmethod
    def save_progress(kullanici_id, program_id, bolum_no, sure, tamamlandi=False):
        existing = WatchHistory.get_progress(kullanici_id, program_id)

        if existing:
            execute_query("""
                UPDATE KullaniciProgram
                SET son_bolum_no=%s, son_sure=%s, tamamlandi=%s, son_izleme=NOW()
                WHERE kullanici_id=%s AND program_id=%s
            """, (bolum_no, sure, tamamlandi, kullanici_id, program_id))
        else:
            execute_query("""
                INSERT INTO KullaniciProgram
                    (kullanici_id, program_id, son_bolum_no, son_sure, tamamlandi)
                VALUES (%s, %s, %s, %s, %s)
            """, (kullanici_id, program_id, bolum_no, sure, tamamlandi))
            # Increment view count on first watch
            execute_query(
                "UPDATE Program SET toplam_izlenme = toplam_izlenme + 1 WHERE program_id=%s",
                (program_id,)
            )

        # Always log to IzlemeLog for history
        execute_query("""
            INSERT INTO IzlemeLog (kullanici_id, program_id, bolum_no, izleme_suresi, tamamlandi)
            VALUES (%s, %s, %s, %s, %s)
        """, (kullanici_id, program_id, bolum_no, sure, tamamlandi))

    @staticmethod
    def set_rating(kullanici_id, program_id, puan):
        existing = WatchHistory.get_progress(kullanici_id, program_id)
        if not existing:
            raise ValueError("Önce içeriği izlemelisiniz.")
        if not (1 <= int(puan) <= 10):
            raise ValueError("Puan 1 ile 10 arasında olmalıdır.")
        execute_query("""
            UPDATE KullaniciProgram SET puan=%s WHERE kullanici_id=%s AND program_id=%s
        """, (puan, kullanici_id, program_id))

    @staticmethod
    def get_history(kullanici_id):
        return execute_query("""
            SELECT il.*, p.program_adi, p.program_tipi,
                   GROUP_CONCAT(DISTINCT t.tur_adi SEPARATOR ', ') AS turler,
                   kp.puan
            FROM IzlemeLog il
            JOIN Program p ON il.program_id = p.program_id
            LEFT JOIN ProgramTur pt ON p.program_id = pt.program_id
            LEFT JOIN Tur t ON pt.tur_id = t.tur_id
            LEFT JOIN KullaniciProgram kp
                   ON il.kullanici_id = kp.kullanici_id AND il.program_id = kp.program_id
            WHERE il.kullanici_id = %s
            GROUP BY il.izleme_log_id
            ORDER BY il.izleme_tarihi DESC
        """, (kullanici_id,), fetch=True)

    @staticmethod
    def get_user_history_for_admin(kullanici_id):
        return execute_query("""
            SELECT il.*, p.program_adi, p.program_tipi, kp.puan
            FROM IzlemeLog il
            JOIN Program p ON il.program_id = p.program_id
            LEFT JOIN KullaniciProgram kp
                   ON il.kullanici_id = kp.kullanici_id AND il.program_id = kp.program_id
            WHERE il.kullanici_id = %s
            ORDER BY il.izleme_tarihi DESC
        """, (kullanici_id,), fetch=True)
