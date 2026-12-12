import sqlite3
import hashlib
import hmac
import secrets

IME_BAZE = "echotrade.db"


def dohvati_konekciju():
    konekcija = sqlite3.connect(IME_BAZE)
    konekcija.row_factory = sqlite3.Row
    return konekcija

# Lozinke se šifriraju s PBKDF2-SHA256: svaka lozinka dobija svoju nasumičnu "so"
# i hash se računa 600.000 puta, pa je napadaču jako sporo pogađati lozinke.
PBKDF2_ITERACIJE = 600_000
PBKDF2_OZNAKA = "pbkdf2_sha256"


def sifriraj_lozinku(lozinka: str) -> str:
    sol = secrets.token_hex(16)
    hash_lozinke = hashlib.pbkdf2_hmac(
        "sha256", lozinka.encode("utf-8"), bytes.fromhex(sol), PBKDF2_ITERACIJE
    ).hex()
    return f"{PBKDF2_OZNAKA}${PBKDF2_ITERACIJE}${sol}${hash_lozinke}"


def je_stari_hash(spremljeni_hash: str) -> bool:
    """Stari računi imaju običan SHA-256 bez soli."""
    return not spremljeni_hash.startswith(PBKDF2_OZNAKA + "$")


def provjeri_lozinku(lozinka: str, spremljeni_hash: str) -> bool:
    if not spremljeni_hash:
        return False
    if je_stari_hash(spremljeni_hash):
        stari = hashlib.sha256(lozinka.encode("utf-8")).hexdigest()
        return hmac.compare_digest(stari, spremljeni_hash)

    try:
        _, iteracije, sol, ocekivani = spremljeni_hash.split("$")
        izracunati = hashlib.pbkdf2_hmac(
            "sha256", lozinka.encode("utf-8"), bytes.fromhex(sol), int(iteracije)
        ).hex()
    except ValueError:
        return False
    return hmac.compare_digest(izracunati, ocekivani)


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
    # Kolona za blokiranje korisnika (admin može blokirati spammere)
    stupci_korisnika = [
        red["name"] for red in kursor.execute("PRAGMA table_info(korisnici)").fetchall()
    ]
    if "blokiran" not in stupci_korisnika:
        kursor.execute("ALTER TABLE korisnici ADD COLUMN blokiran INTEGER NOT NULL DEFAULT 0")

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

    # 6. Privatne poruke između korisnika (razgovor = oglas + dva korisnika)
    kursor.execute("""
        CREATE TABLE IF NOT EXISTS poruke (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            oglas_id INTEGER NOT NULL,
            posiljalac_id INTEGER NOT NULL,
            primalac_id INTEGER NOT NULL,
            tekst TEXT NOT NULL,
            procitano INTEGER NOT NULL DEFAULT 0,
            datum TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (posiljalac_id) REFERENCES korisnici(id),
            FOREIGN KEY (primalac_id) REFERENCES korisnici(id)
        )
    """)
    kursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_poruke_primalac ON poruke (primalac_id, procitano)"
    )

    # 7. Favoriti (sačuvani oglasi korisnika)
    kursor.execute("""
        CREATE TABLE IF NOT EXISTS favoriti (
            korisnik_id INTEGER NOT NULL,
            oglas_id INTEGER NOT NULL,
            datum TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (korisnik_id, oglas_id),
            FOREIGN KEY (korisnik_id) REFERENCES korisnici(id)
        )
    """)

    # 8. Početni računi za testiranje (kreiraju se samo ako već ne postoje)
    pocetni_korisnici = [
        ("admin", "admin123", "admin"),
        ("Korisnik123", "lozinka123", "korisnik"),
    ]
    for ime, lozinka, uloga in pocetni_korisnici:
        postoji = kursor.execute(
            "SELECT 1 FROM korisnici WHERE korisnicko_ime = ?", (ime,)
        ).fetchone()
        if postoji:
            continue
        kursor.execute(
            "INSERT INTO korisnici (korisnicko_ime, lozinka_hash, uloga) VALUES (?, ?, ?)",
            (ime, sifriraj_lozinku(lozinka), uloga),
        )

    konekcija.commit()
    konekcija.close()