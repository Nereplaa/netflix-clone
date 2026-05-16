"""
Run this ONCE to create the database, tables, and seed all data.
  python setup.py
"""

import sys
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash

DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASS = 'Alperen4103*'          # <-- change if your MySQL root has a password


TABLES = [
    ("Rol", """
        CREATE TABLE IF NOT EXISTS Rol (
            rol_id  INT PRIMARY KEY AUTO_INCREMENT,
            rol_adi VARCHAR(50) NOT NULL UNIQUE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("Kullanici", """
        CREATE TABLE IF NOT EXISTS Kullanici (
            kullanici_id  INT PRIMARY KEY AUTO_INCREMENT,
            ad            VARCHAR(100) NOT NULL,
            soyad         VARCHAR(100) NOT NULL,
            email         VARCHAR(255) NOT NULL UNIQUE,
            sifre_hash    VARCHAR(512) NOT NULL,
            dogum_tarihi  DATE NOT NULL,
            cinsiyet      ENUM('Erkek','Kadın','Diğer') NOT NULL,
            ulke          VARCHAR(100) NOT NULL,
            rol_id        INT NOT NULL DEFAULT 2,
            aktif         BOOLEAN NOT NULL DEFAULT TRUE,
            kayit_tarihi  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (rol_id) REFERENCES Rol(rol_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("Tur", """
        CREATE TABLE IF NOT EXISTS Tur (
            tur_id  INT PRIMARY KEY AUTO_INCREMENT,
            tur_adi VARCHAR(100) NOT NULL UNIQUE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("Program", """
        CREATE TABLE IF NOT EXISTS Program (
            program_id      INT PRIMARY KEY AUTO_INCREMENT,
            program_adi     VARCHAR(255) NOT NULL,
            aciklama        TEXT,
            program_tipi    ENUM('Film','Dizi','Tv Show') NOT NULL,
            bolum_sayisi    INT NOT NULL DEFAULT 1,
            bolum_uzunlugu  INT NOT NULL DEFAULT 90,
            yayin_yili      INT,
            toplam_izlenme  INT NOT NULL DEFAULT 0
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("Bolum", """
        CREATE TABLE IF NOT EXISTS Bolum (
            bolum_id    INT PRIMARY KEY AUTO_INCREMENT,
            program_id  INT NOT NULL,
            bolum_no    INT NOT NULL,
            bolum_adi   VARCHAR(255),
            sure        INT NOT NULL DEFAULT 45,
            FOREIGN KEY (program_id) REFERENCES Program(program_id) ON DELETE CASCADE,
            UNIQUE KEY uk_program_bolum (program_id, bolum_no)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("ProgramTur", """
        CREATE TABLE IF NOT EXISTS ProgramTur (
            program_id INT NOT NULL,
            tur_id     INT NOT NULL,
            PRIMARY KEY (program_id, tur_id),
            FOREIGN KEY (program_id) REFERENCES Program(program_id) ON DELETE CASCADE,
            FOREIGN KEY (tur_id)     REFERENCES Tur(tur_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("KullaniciTur", """
        CREATE TABLE IF NOT EXISTS KullaniciTur (
            kullanici_id INT NOT NULL,
            tur_id       INT NOT NULL,
            PRIMARY KEY (kullanici_id, tur_id),
            FOREIGN KEY (kullanici_id) REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            FOREIGN KEY (tur_id)       REFERENCES Tur(tur_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("KullaniciProgram", """
        CREATE TABLE IF NOT EXISTS KullaniciProgram (
            kullanici_program_id INT PRIMARY KEY AUTO_INCREMENT,
            kullanici_id INT NOT NULL,
            program_id   INT NOT NULL,
            son_bolum_no INT NOT NULL DEFAULT 1,
            son_sure     INT NOT NULL DEFAULT 0,
            puan         INT,
            tamamlandi   BOOLEAN NOT NULL DEFAULT FALSE,
            ilk_izleme   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            son_izleme   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            UNIQUE KEY uk_kp (kullanici_id, program_id),
            CHECK (puan IS NULL OR (puan BETWEEN 1 AND 10)),
            FOREIGN KEY (kullanici_id) REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            FOREIGN KEY (program_id)   REFERENCES Program(program_id)     ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("Favori", """
        CREATE TABLE IF NOT EXISTS Favori (
            favori_id    INT PRIMARY KEY AUTO_INCREMENT,
            kullanici_id INT NOT NULL,
            program_id   INT NOT NULL,
            ekleme_tarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uk_fav (kullanici_id, program_id),
            FOREIGN KEY (kullanici_id) REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            FOREIGN KEY (program_id)   REFERENCES Program(program_id)     ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("OturumLog", """
        CREATE TABLE IF NOT EXISTS OturumLog (
            oturum_id    INT PRIMARY KEY AUTO_INCREMENT,
            kullanici_id INT NOT NULL,
            giris_zamani DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            cikis_zamani DATETIME,
            ip_adresi    VARCHAR(50),
            FOREIGN KEY (kullanici_id) REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
    ("IzlemeLog", """
        CREATE TABLE IF NOT EXISTS IzlemeLog (
            izleme_log_id INT PRIMARY KEY AUTO_INCREMENT,
            kullanici_id  INT NOT NULL,
            program_id    INT NOT NULL,
            bolum_no      INT NOT NULL DEFAULT 1,
            izleme_suresi INT NOT NULL DEFAULT 0,
            tamamlandi    BOOLEAN NOT NULL DEFAULT FALSE,
            izleme_tarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (kullanici_id) REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            FOREIGN KEY (program_id)   REFERENCES Program(program_id)     ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """),
]

GENRES = [
    'Aksiyon ve Macera', 'Bilim Kurgu ve Fantastik Yapımlar', 'Belgesel',
    'Bilim ve Doğa', 'Çocuk ve Aile', 'Drama', 'Romantik', 'Komedi',
    'Gerilim', 'Korku', 'Anime', 'Reality Program',
]

# (name, description, type, episodes, ep_min, year, [genres])
CONTENT = [
    ("Recep İvedik 6","Türkiye'nin sevilen karakteri Recep İvedik maceralarına devam ediyor.","Film",1,100,2019,["Aksiyon ve Macera"]),
    ("Assassin's Creed","Kadim bir toplumun sırlarını çözmek için geçmişe yolculuk eden bir adam.","Film",1,115,2016,["Aksiyon ve Macera","Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Alaca Karanlık","Bella, gizemli Edward'a aşık olur. Ancak onun vampir olduğunu öğrenir.","Film",1,122,2008,["Aksiyon ve Macera","Romantik"]),
    ("Yüzüklerin Efendisi İki Kule","Frodo ve arkadaşlarının Yüzüğü imha etme yolculuğu sürüyor.","Film",1,179,2002,["Aksiyon ve Macera","Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Maske","Sıradan bir adam, giymesiyle inanılmaz güçlere kavuşan bir maske bulur.","Film",1,101,1994,["Aksiyon ve Macera","Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Kara Şövalye","Batman, Gotham şehrini Joker'in kaosundan kurtarmaya çalışır.","Film",1,152,2008,["Aksiyon ve Macera","Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Sherlock Holmes","Ünlü dedektif Sherlock Holmes, Watson ile gizemli bir cinayeti çözer.","Film",1,128,2009,["Aksiyon ve Macera"]),
    ("Yüzüklerin Efendisi Kralın Dönüşü","Orta Dünya'nın kaderi için son savaş başlıyor.","Film",1,201,2003,["Aksiyon ve Macera","Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Transformers Kayıp Çağ","Otobotlar ve insanlar yeni bir tehditle yüzleşir.","Film",1,165,2014,["Aksiyon ve Macera"]),
    ("Başlangıç","Rüya içinde rüyaya giren bir ekip zihinlere sızarak sırları çalar.","Film",1,148,2010,["Aksiyon ve Macera"]),
    ("Interstellar","İnsanlığın geleceği için galaksiler arası yolculuğa çıkan bir pilot.","Film",1,169,2014,["Aksiyon ve Macera","Drama"]),
    ("Harry Potter Ölüm Yadigarları","Harry Potter, Voldemort'a karşı son savaşa hazırlanıyor.","Film",1,146,2010,["Aksiyon ve Macera","Bilim Kurgu ve Fantastik Yapımlar","Çocuk ve Aile"]),
    ("Jurassic World","Dinozorlarla dolu bir eğlence parkında kontrol kaybolur.","Film",1,124,2015,["Aksiyon ve Macera"]),
    ("Fantastik Canavarlar","Büyücü Newt Scamander'ın New York maceraları.","Film",1,133,2016,["Aksiyon ve Macera","Çocuk ve Aile"]),
    ("Ninja Kaplumbağalar","Dört ninja kaplumbağa şehri kötü güçlerden korur.","Film",1,101,2014,["Aksiyon ve Macera","Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Kuşlarla Dans","Dünyanın en renkli kuşlarının dans ritüellerini belgeleyen doğa belgeseli.","Film",1,76,2019,["Belgesel"]),
    ("Mission Blue","Okyanus bilimcisi Sylvia Earle'ün denizleri koruma mücadelesi.","Film",1,95,2014,["Belgesel"]),
    ("Mercan Peşinde","Mercan resiflerinin yok oluşunu belgeleyen çarpıcı bir belgesel.","Film",1,89,2017,["Belgesel"]),
    ("Dream Big","Mühendisliğin gücünü keşfeden ilham verici bir belgesel.","Film",1,42,2017,["Belgesel"]),
    ("Ay'daki Son Adam","Son ay yolcularından birinin unutulmaz anıları.","Film",1,98,2017,["Belgesel"]),
    ("Plastik Okyanus","Okyanuslarımızı kirleten plastik atıkların korkunç boyutları.","Film",1,101,2016,["Belgesel"]),
    ("Rakamlarla Tahmin","İstatistik ve veri biliminin günlük hayattaki uygulamaları.","Film",1,52,2017,["Belgesel"]),
    ("Ben Efsaneyim","Dünya'da hayatta kalan son insan, vampir benzeri yaratıklarla mücadele eder.","Film",1,101,2007,["Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Arif V 216","Arif, yapay zeka robotu V 216 ile çılgın maceralara atılır.","Film",1,116,2018,["Bilim Kurgu ve Fantastik Yapımlar","Komedi"]),
    ("PK","Dünya'ya düşen uzaylının insanlığı keşfetme yolculuğu.","Film",1,153,2014,["Bilim Kurgu ve Fantastik Yapımlar","Romantik"]),
    ("Örümcek Adam","Örümcek ısırığıyla süper güçler kazanan genç Peter Parker'ın hikayesi.","Film",1,121,2002,["Aksiyon ve Macera","Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Jurassic Park","Klonlanmış dinozorlarla dolu bir parkta tehlike baş gösterir.","Film",1,127,1993,["Bilim Kurgu ve Fantastik Yapımlar","Aksiyon ve Macera"]),
    ("Frankestein","Doktor Frankenstein'ın yarattığı canavarın trajik hikayesi.","Film",1,123,1994,["Bilim Kurgu ve Fantastik Yapımlar","Aksiyon ve Macera","Korku"]),
    ("Gezegenimiz","Dünyanın en çarpıcı habitatlarını keşfeden epik doğa belgeseli.","Film",1,50,2019,["Belgesel","Bilim ve Doğa"]),
    ("72 Sevimli Hayvan","Dünyanın en sevimli 72 hayvanının ilginç yaşam öyküleri.","Film",1,35,2019,["Belgesel","Bilim ve Doğa"]),
    ("Kuşçular","Nadir kuşları korumaya adanmış insanların ilham verici hikayeleri.","Film",1,96,2019,["Belgesel","Bilim ve Doğa"]),
    ("Marsta Keşif","Mars'a gönderilen robotların inanılmaz yolculuğu.","Film",1,52,2020,["Belgesel","Bilim ve Doğa"]),
    ("Pandemic","Salgın hastalıklara karşı savaşan bilim insanlarının hikayesi.","Film",1,53,2020,["Belgesel","Bilim ve Doğa"]),
    ("Pokemon","Ash ve Pikachu'nun pokemon şampiyonu olma yolculuğu.","Film",1,97,1999,["Çocuk ve Aile"]),
    ("Şirinler","Küçük mavi yaratıkların Gargamel'den kaçma macerası.","Film",1,89,2011,["Çocuk ve Aile","Komedi"]),
    ("Charlie'nin Çikolata Fabrikası","Willy Wonka'nın gizemli fabrikasına davet edilen şanslı çocukların hikayesi.","Film",1,115,2005,["Çocuk ve Aile","Komedi"]),
    ("Alvin ve Sincaplar","Konuşan sincapların müzik dünyasına giriş macerası.","Film",1,92,2007,["Çocuk ve Aile"]),
    ("Scooby-Doo","Gizem çözen ekip ve konuşan köpek Scooby-Doo'nun macerası.","Film",1,87,2002,["Çocuk ve Aile"]),
    ("Kung Fu Panda","Kung fu ustası olmayı hayal eden şişman panda Po'nun hikayesi.","Film",1,92,2008,["Çocuk ve Aile","Aksiyon ve Macera"]),
    ("Mr. Bean Tatilde","Mr. Bean'in Fransa tatilindeki eğlenceli maceraları.","Film",1,90,2007,["Çocuk ve Aile"]),
    ("Shrek","Bataklıkta yaşayan yeşil dev Shrek'in prensesi kurtarma macerası.","Film",1,90,2001,["Çocuk ve Aile","Komedi"]),
    ("Mega Zeka","Süper kötü adam olmak için doğan Megamind'ın beklenmedik dönüşümü.","Film",1,96,2010,["Çocuk ve Aile","Komedi"]),
    ("Bizi Hatırla","Müzik hayali olan genç Miguel'in Ölüler Ülkesi'ne yaptığı yolculuk.","Film",1,105,2017,["Drama"]),
    ("Delibal","Birbirinden farklı iki gencin çalkantılı aşk hikayesi.","Film",1,125,2015,["Drama","Romantik"]),
    ("Kardeşim Benim","Uzun süredir ayrı kalan iki kardeşin yeniden buluşmasının komik hikayesi.","Film",1,109,2016,["Drama","Komedi"]),
    ("Dangal","Kızlarını güreş şampiyonu yapmak isteyen bir babanın gerçek hikayesi.","Film",1,161,2016,["Drama"]),
    ("Yerçekimi","Uzayda mahsur kalan iki astronotun hayatta kalma mücadelesi.","Film",1,91,2013,["Bilim Kurgu ve Fantastik Yapımlar","Drama"]),
    ("Jaws","Küçük bir kasabayı terör altına alan dev köpekbalığına karşı mücadele.","Film",1,124,1975,["Gerilim"]),
    ("Da Vinci Şifresi","Robert Langdon'ın tarihin en büyük sırrını çözme yarışı.","Film",1,149,2006,["Gerilim"]),
    # Series
    ("Marwel' Iron Fist","Kung fu ustası Danny Rand, Marvel evreninde adaleti sağlamak için savaşır.","Dizi",13,52,2017,["Aksiyon ve Macera"]),
    ("Ejderhalar","Hiccup ve ejderha arkadaşı Toothless'ın maceraları.","Dizi",8,25,2012,["Çocuk ve Aile","Aksiyon ve Macera"]),
    ("Diriliş Ertuğrul","Osmanlı'nın kuruluşuna giden yolda Ertuğrul Bey'in destanı.","Dizi",150,120,2014,["Aksiyon ve Macera"]),
    ("Trol Avcıları: Arcadia Hikayeleri","Arcadia şehrinin altındaki trol dünyasını keşfeden Jim'in maceraları.","Dizi",52,24,2016,["Çocuk ve Aile","Aksiyon ve Macera"]),
    ("How I Met Your Mother","Ted'in çocuklarına annelerini nasıl tanıdığını anlattığı komik hikaye.","Dizi",208,22,2005,["Romantik"]),
    ("Leyla ile Mecnun","Modern İstanbul'da geçen mizahi ve dokunaklı aşk hikayesi.","Dizi",85,45,2011,["Romantik"]),
    ("Beni Böyle Sev","Farklı dünyalardan gelen iki gencin zorlu aşk hikayesi.","Dizi",20,120,2016,["Drama","Romantik"]),
    ("Patron Bebek Yine İş Başında","İş dünyasını bilen bebek Boss'un aile maceraları.","Dizi",26,22,2018,["Çocuk ve Aile","Komedi"]),
    ("Atiye","Gizemli bir freske adanmış kadının maceralarını konu alan Türk dizisi.","Dizi",18,50,2019,["Aksiyon ve Macera","Romantik"]),
    ("Maşa ve Koca Ayı","Yaramaz kız Maşa ve iyi kalpli ayının komik serüvenleri.","Dizi",78,7,2009,["Çocuk ve Aile"]),
    ("Sünger Bob","Bikini Alt'ta yaşayan sünger Spongebob ve arkadaşlarının maceraları.","Dizi",250,11,1999,["Çocuk ve Aile","Komedi"]),
    ("Stranger Things","Hawkins kasabasında karanlık güçlerle savaşan çocukların hikayesi.","Dizi",34,50,2016,["Aksiyon ve Macera","Korku"]),
    ("The Originals","İlk vampir ailesi Mikaelson'ların New Orleans'taki güç mücadelesi.","Dizi",92,42,2013,["Drama","Korku"]),
    ("Angry Birds","Öfkeli kuşların domuzlara karşı verdiği mücadelenin animasyon serüveni.","Dizi",52,7,2013,["Çocuk ve Aile","Komedi"]),
    ("Criminal","Farklı ülkelerde geçen yoğun ve gerilim dolu sorgu sahneleri.","Dizi",3,50,2019,["Gerilim"]),
    ("Beyblade","Beyblade turnuvalarında rekabet eden çocukların arkadaşlık hikayesi.","Dizi",51,24,2001,["Anime","Çocuk ve Aile"]),
    ("Sonic X","Süper hızlı kirpi Sonic'in dünyamızdaki maceraları.","Dizi",78,24,2003,["Anime","Aksiyon ve Macera"]),
    ("Kung Fu Panda Muhteşem Sırlar","Kung Fu ustası Po'nun yeni maceraları ve öğrencileriyle yolculuğu.","Dizi",26,22,2018,["Aksiyon ve Macera"]),
    ("The Blacklist","FBI'ın en çok aranan suçlusunun yaptığı sıradışı anlaşmayı konu alan gerilim.","Dizi",175,43,2013,["Aksiyon ve Macera","Gerilim"]),
    ("Sousou no Frieren","Ölümsüz büyücü Frieren ve ekibinin hükümdar Flamme'nin mirasını takip eden destansı yolculuğu.","Dizi",19,24,2023,["Anime","Bilim Kurgu ve Fantastik Yapımlar"]),
    # TV Shows
    ("Dünyanın En Sıra Dışı Evleri","Dünyanın dört bir yanındaki en ilginç ve alışılmadık evlerin keşfi.","Tv Show",4,30,2018,["Reality Program"]),
    ("Car Masters","Eski arabaları yeniden hayata döndüren usta tamircilerin hikayesi.","Tv Show",4,44,2018,["Reality Program"]),
    ("Büyük Tasarımlar","Mimarların ve tasarımcıların etkileyici projelerinin perde arkası.","Tv Show",6,60,2018,["Reality Program"]),
    ("Basketball or Nothing","Navajo gençlerinin basketbol aracılığıyla kaderini değiştirme hikayesi.","Tv Show",6,30,2019,["Reality Program"]),
    ("The Big Family Cooking","Büyük aileler arasındaki eğlenceli ve lezzetli yemek yarışması.","Tv Show",8,45,2017,["Reality Program"]),
    ("Sıradışı Kulübeler","Dünyanın en sıra dışı kulübelerindeki insanların ilginç hikayeleri.","Tv Show",6,30,2019,["Reality Program"]),
]


def run():
    conn = None
    cur  = None
    try:
        conn = mysql.connector.connect(host=DB_HOST, user=DB_USER, password=DB_PASS)
        cur  = conn.cursor()

        cur.execute("CREATE DATABASE IF NOT EXISTS netflix_clone "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cur.execute("USE netflix_clone")
        conn.commit()
        print("✓ Database: netflix_clone")

        for name, ddl in TABLES:
            cur.execute(ddl)
            print(f"  ✓ Table: {name}")
        conn.commit()

        # Roles
        cur.execute("DELETE FROM Rol")
        cur.execute("INSERT INTO Rol VALUES (1,'admin'),(2,'kullanici')")
        conn.commit()
        print("✓ Roles")

        # Genres
        cur.execute("DELETE FROM KullaniciTur")
        cur.execute("DELETE FROM ProgramTur")
        cur.execute("DELETE FROM Tur")
        for g in GENRES:
            cur.execute("INSERT INTO Tur (tur_adi) VALUES (%s)", (g,))
        conn.commit()
        # Cache genre ids
        cur.execute("SELECT tur_id, tur_adi FROM Tur")
        genre_map = {row[1]: row[0] for row in cur.fetchall()}
        print(f"✓ Genres ({len(GENRES)})")

        # Content
        cur.execute("DELETE FROM IzlemeLog")
        cur.execute("DELETE FROM Favori")
        cur.execute("DELETE FROM KullaniciProgram")
        cur.execute("DELETE FROM Bolum")
        cur.execute("DELETE FROM Program")
        conn.commit()

        for (adi, aciklama, tipi, ep_count, ep_min, yil, genres) in CONTENT:
            cur.execute("""
                INSERT INTO Program (program_adi, aciklama, program_tipi,
                                     bolum_sayisi, bolum_uzunlugu, yayin_yili)
                VALUES (%s,%s,%s,%s,%s,%s)
            """, (adi, aciklama, tipi, ep_count, ep_min, yil))
            pid = cur.lastrowid

            for g in genres:
                tid = genre_map.get(g)
                if tid:
                    cur.execute("INSERT IGNORE INTO ProgramTur VALUES (%s,%s)", (pid, tid))

            max_ep = min(ep_count, 10)
            for i in range(1, max_ep + 1):
                label = 'Film' if tipi == 'Film' else f'Bölüm {i}'
                cur.execute("INSERT INTO Bolum (program_id, bolum_no, bolum_adi, sure) VALUES (%s,%s,%s,%s)",
                            (pid, i, label, ep_min))

        conn.commit()
        print(f"✓ Content ({len(CONTENT)} items)")

        # Admin user
        cur.execute("DELETE FROM OturumLog")
        cur.execute("DELETE FROM KullaniciTur")
        cur.execute("DELETE FROM Kullanici")
        admin_hash = generate_password_hash('Admin123')
        cur.execute("""
            INSERT INTO Kullanici (ad,soyad,email,sifre_hash,dogum_tarihi,cinsiyet,ulke,rol_id)
            VALUES ('Admin','Netflix','admin@netflix.com',%s,'1990-01-01','Erkek','Türkiye',1)
        """, (admin_hash,))
        conn.commit()
        print("✓ Admin user: admin@netflix.com / Admin123")

        print("\n✅ Setup complete! Run: python app.py")

    except Error as e:
        print(f"❌ MySQL Error: {e}")
        sys.exit(1)
    finally:
        if conn is not None and conn.is_connected():
            if cur is not None:
                cur.close()
            conn.close()


if __name__ == '__main__':
    run()
