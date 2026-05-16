from werkzeug.security import generate_password_hash, check_password_hash
from models.db import execute_query


class User:
    def __init__(self, data):
        self.id = data['kullanici_id']
        self.ad = data['ad']
        self.soyad = data['soyad']
        self.email = data['email']
        self.dogum_tarihi = data.get('dogum_tarihi')
        self.cinsiyet = data.get('cinsiyet')
        self.ulke = data.get('ulke')
        self.rol_id = data['rol_id']
        self.aktif = data.get('aktif', True)
        self.kayit_tarihi = data.get('kayit_tarihi')

    @property
    def tam_ad(self):
        return f"{self.ad} {self.soyad}"

    def is_admin(self):
        return self.rol_id == 1

    def check_password(self, sifre):
        row = execute_query(
            "SELECT sifre_hash FROM Kullanici WHERE kullanici_id = %s",
            (self.id,), fetch_one=True
        )
        return row and check_password_hash(row['sifre_hash'], sifre)

    def update_profile(self, ad, soyad, dogum_tarihi, ulke):
        execute_query(
            "UPDATE Kullanici SET ad=%s, soyad=%s, dogum_tarihi=%s, ulke=%s WHERE kullanici_id=%s",
            (ad, soyad, dogum_tarihi, ulke, self.id)
        )

    def update_password(self, new_sifre):
        execute_query(
            "UPDATE Kullanici SET sifre_hash=%s WHERE kullanici_id=%s",
            (generate_password_hash(new_sifre), self.id)
        )

    def deactivate(self):
        execute_query("UPDATE Kullanici SET aktif=0 WHERE kullanici_id=%s", (self.id,))

    def get_stats(self):
        return execute_query("""
            SELECT
                COUNT(DISTINCT kp.program_id)          AS izlenen_icerik,
                COALESCE(SUM(il.izleme_suresi), 0)     AS toplam_sure,
                COALESCE(AVG(kp.puan), 0)              AS ort_puan
            FROM Kullanici k
            LEFT JOIN KullaniciProgram kp ON k.kullanici_id = kp.kullanici_id
            LEFT JOIN IzlemeLog il        ON k.kullanici_id = il.kullanici_id
            WHERE k.kullanici_id = %s
        """, (self.id,), fetch_one=True)

    def get_favorite_genres(self):
        return execute_query("""
            SELECT t.tur_id, t.tur_adi
            FROM KullaniciTur kt
            JOIN Tur t ON kt.tur_id = t.tur_id
            WHERE kt.kullanici_id = %s
        """, (self.id,), fetch=True)

    def set_favorite_genres(self, tur_id_list):
        execute_query("DELETE FROM KullaniciTur WHERE kullanici_id=%s", (self.id,))
        for tid in tur_id_list:
            execute_query(
                "INSERT IGNORE INTO KullaniciTur (kullanici_id, tur_id) VALUES (%s, %s)",
                (self.id, int(tid))
            )

    # --- Static methods ---

    @staticmethod
    def find_by_email(email):
        row = execute_query(
            "SELECT * FROM Kullanici WHERE email=%s", (email,), fetch_one=True
        )
        return User(row) if row else None

    @staticmethod
    def find_by_id(uid):
        row = execute_query(
            "SELECT * FROM Kullanici WHERE kullanici_id=%s", (uid,), fetch_one=True
        )
        return User(row) if row else None

    @staticmethod
    def create(ad, soyad, email, sifre, dogum_tarihi, cinsiyet, ulke):
        return execute_query(
            """INSERT INTO Kullanici (ad, soyad, email, sifre_hash, dogum_tarihi, cinsiyet, ulke, rol_id)
               VALUES (%s, %s, %s, %s, %s, %s, %s, 2)""",
            (ad, soyad, email, generate_password_hash(sifre), dogum_tarihi, cinsiyet, ulke)
        )

    @staticmethod
    def get_all():
        return execute_query(
            """SELECT k.*, r.rol_adi,
                      COUNT(DISTINCT kp.program_id) AS izleme_sayisi
               FROM Kullanici k
               JOIN Rol r ON k.rol_id = r.rol_id
               LEFT JOIN KullaniciProgram kp ON k.kullanici_id = kp.kullanici_id
               GROUP BY k.kullanici_id
               ORDER BY k.kayit_tarihi DESC""",
            fetch=True
        )
