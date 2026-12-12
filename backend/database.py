import sqlite3
import hashlib

IME_BAZE = "echotrade.db"


def dohvati_konekciju():
    konekcija = sqlite3.connect(IME_BAZE)
    konekcija.row_factory = sqlite3.Row
    return konekcija

def sifriraj_lozinku(lozinka: str) -> str:
    return hashlib.sha256(lozinka.encode("utf-8")).hexdigest() 


def inicijaliziraj_bazu():
    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()

    # 1. Tablica korisnika
    kursor.execute("""
        CREATE TABLE IF NOT EXISTS korisnici (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            korisnicko_ime TEXT NOT NULL UNIQUE,
            lozinka_hash TEXT NOT NULL,
            uloga TEXT NOT NULL DEFAULT 'korisnik',
            datum_registracije TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 2. Tablica oglasa (povezana s korisnikom)
    kursor.execute("""
        CREATE TABLE IF NOT EXISTS oglasi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            naslov TEXT NOT NULL,
            opis TEXT NOT NULL,
            kategorija TEXT NOT NULL,
            tip TEXT NOT NULL,
            stanje TEXT NOT NULL DEFAULT 'Koristeno',
            slika_url TEXT,
            lokacija TEXT NOT NULL,
            kontakt TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'aktivno',
            korisnik_id INTEGER,
            autor_ime TEXT NOT NULL DEFAULT 'Korisnik',
            datum_objave TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (korisnik_id) REFERENCES korisnici(id)
        )
    """)

    # Sigurna migracija ako tablica oglasi već postoji bez novih stupaca
    postojeci_stupci = [
        red["name"] for red in kursor.execute("PRAGMA table_info(oglasi)").fetchall()
    ]
    if "korisnik_id" not in postojeci_stupci:
        kursor.execute("ALTER TABLE oglasi ADD COLUMN korisnik_id INTEGER")
    if "autor_ime" not in postojeci_stupci:
        kursor.execute("ALTER TABLE oglasi ADD COLUMN autor_ime TEXT NOT NULL DEFAULT 'Korisnik'")
    if "status" not in postojeci_stupci:
        kursor.execute("ALTER TABLE oglasi ADD COLUMN status TEXT NOT NULL DEFAULT 'Aktivan'")
    if "stanje" not in postojeci_stupci:
        kursor.execute("ALTER TABLE oglasi ADD COLUMN stanje TEXT NOT NULL DEFAULT 'Korišteno'")
    if "slika_url" not in postojeci_stupci:
        kursor.execute("ALTER TABLE oglasi ADD COLUMN slika_url TEXT")

    # 3. Tablica ocjena (korisnik ocjenjuje autora oglasa nakon razmjene)
    kursor.execute("""
        CREATE TABLE IF NOT EXISTS ocjene (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            oglas_id INTEGER NOT NULL,
            ocjenjivac_id INTEGER NOT NULL,
            ocijenjeni_id INTEGER NOT NULL,
            ocjena INTEGER NOT NULL CHECK (ocjena BETWEEN 1 AND 5),
            komentar TEXT,
            datum TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (oglas_id, ocjenjivac_id),
            FOREIGN KEY (ocjenjivac_id) REFERENCES korisnici(id),
            FOREIGN KEY (ocijenjeni_id) REFERENCES korisnici(id)
        )
    """)

    # 4. Tablica prijava oglasa (spam, neprikladan sadržaj...)
    kursor.execute("""
        CREATE TABLE IF NOT EXISTS prijave (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            oglas_id INTEGER NOT NULL,
            prijavio_id INTEGER NOT NULL,
            razlog TEXT NOT NULL,
            opis TEXT,
            status TEXT NOT NULL DEFAULT 'Otvorena',
            datum TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (oglas_id, prijavio_id),
            FOREIGN KEY (prijavio_id) REFERENCES korisnici(id)
        )
    """)

    # 5. Sesije prijavljenih korisnika (u bazi, da prežive restart servera)
    kursor.execute("""
        CREATE TABLE IF NOT EXISTS sesije (
            token TEXT PRIMARY KEY,
            korisnik_id INTEGER NOT NULL,
            datum_kreiranja TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (korisnik_id) REFERENCES korisnici(id)
        )
    """)

    # 6. Početni računi za testiranje (kreiraju se samo ako već ne postoje)
    pocetni_korisnici = [
        ("admin", sifriraj_lozinku("admin123"), "admin"),
        ("Korisnik123", sifriraj_lozinku("lozinka123"), "korisnik"),
    ]
    for ime, lozinka_hash, uloga in pocetni_korisnici:
        kursor.execute(
            """
            INSERT OR IGNORE INTO korisnici (korisnicko_ime, lozinka_hash, uloga)
            VALUES (?, ?, ?)
            """,
            (ime, lozinka_hash, uloga),
        )

    konekcija.commit()
    konekcija.close()