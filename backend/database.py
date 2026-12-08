import sqlite3

IME_BAZE = "echotrade.db"


def dohvati_konekciju():
    konekcija = sqlite3.connect(IME_BAZE)
    konekcija.row_factory = sqlite3.Row
    return konekcija


def inicijaliziraj_bazu():
    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()
    kursor.execute("""
        CREATE TABLE IF NOT EXISTS oglasi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            naslov TEXT NOT NULL,
            opis TEXT NOT NULL,
            kategorija TEXT NOT NULL,
            tip TEXT NOT NULL,
            lokacija TEXT NOT NULL,
            kontakt TEXT NOT NULL,
            datum_objave TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    konekcija.commit()
    konekcija.close()