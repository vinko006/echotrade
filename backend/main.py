import secrets
from typing import Optional
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from database import dohvati_konekciju, inicijaliziraj_bazu, sifriraj_lozinku
from models import (
    RegistracijaKorisnika,
    PrijavaKorisnika,
    NoviOglas,
    AzurirajOglas,
    NovaOcjena,
    NovaPrijava,
    AzurirajPrijavu,
)

app = FastAPI(title="EchoTrade API")

# Omogućuje Vue frontendu da šalje zahtjeve na backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Oglas + prosječna ocjena autora (koristi se svugdje gdje vraćamo oglase)
OGLAS_SELECT = """
    SELECT o.*,
        (SELECT ROUND(AVG(oc.ocjena), 1) FROM ocjene oc WHERE oc.ocijenjeni_id = o.korisnik_id) AS autor_prosjek,
        (SELECT COUNT(*) FROM ocjene oc WHERE oc.ocijenjeni_id = o.korisnik_id) AS autor_broj_ocjena
    FROM oglasi o
"""

STATUSI_PRIJAVE = {"Otvorena", "Riješeno", "Odbačeno"}

# Sesije se čuvaju u bazi (tablica "sesije"), pa prijava ostaje važeća
# i nakon što se server restartuje (npr. uvicorn --reload nakon spremanja koda).
def kreiraj_sesiju(korisnik_id: int) -> str:
    token = secrets.token_hex(24)
    konekcija = dohvati_konekciju()
    konekcija.execute(
        "INSERT INTO sesije (token, korisnik_id) VALUES (?, ?)", (token, korisnik_id)
    )
    konekcija.commit()
    konekcija.close()
    return token


def napuni_pocetne_podatke():
    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()

    # 1. Ubaci testne račune samo ako nema nijednog korisnika u bazi
    broj_korisnika = kursor.execute("SELECT COUNT(*) FROM korisnici").fetchone()[0]
    if broj_korisnika == 0:
        korisnici_za_seed = [
            ("admin", sifriraj_lozinku("admin123"), "admin"),
            ("Korisnik123", sifriraj_lozinku("lozinka123"), "korisnik"),
        ]
        kursor.executemany(
            "INSERT INTO korisnici (korisnicko_ime, lozinka_hash, uloga) VALUES (?, ?, ?)",
            korisnici_za_seed,
        )
        konekcija.commit()

    # Dohvati postojećeg korisnika za povezivanje početnih oglasa
    korisnik_red = kursor.execute(
        "SELECT id, korisnicko_ime FROM korisnici WHERE LOWER(korisnicko_ime) = LOWER(?)",
        ("Korisnik123",),
    ).fetchone()
    if not korisnik_red:
        korisnik_red = kursor.execute("SELECT id, korisnicko_ime FROM korisnici LIMIT 1").fetchone()

    autor_id = korisnik_red["id"] if korisnik_red else 1
    autor_ime = korisnik_red["korisnicko_ime"] if korisnik_red else "Korisnik123"

    # 2. Ubaci početne oglase samo ako nema nijednog oglasa u bazi
    broj_oglasa = kursor.execute("SELECT COUNT(*) FROM oglasi").fetchone()[0]
    if broj_oglasa == 0:
        oglasi_za_seed = [
            (
                "Stolna lampa za radni stol",
                "Ispravna stolna lampa s toplim svjetlom, odlična za učenje i rad od kuće.",
                "Dom i namještaj",
                "Besplatno",
                "Korišteno",
                None,
                "Mostar - Centar",
                "063 123 456",
                "Aktivan",
                autor_id,
                autor_ime,
            ),
            (
                "Skripte i zbirka zadataka",
                "Očuvane skripte za faks, mijenjam za drugu literaturu ili poklanjam.",
                "Knjige i faks",
                "Razmjena",
                "Kao novo",
                None,
                "Mostar - Bijeli Brijeg",
                "@korisnik123",
                "Aktivan",
                autor_id,
                autor_ime,
            ),
        ]
        kursor.executemany(
            """
            INSERT INTO oglasi (
                naslov, opis, kategorija, tip, stanje, slika_url,
                lokacija, kontakt, status, korisnik_id, autor_ime
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            oglasi_za_seed,
        )
        konekcija.commit()

    konekcija.close()


@app.on_event("startup")
def pokretanje():
    inicijaliziraj_bazu()
    napuni_pocetne_podatke()


def dohvati_trenutnog_korisnika(authorization: Optional[str]) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Potrebna je prijava.")
    token = authorization.replace("Bearer ", "").strip()
    konekcija = dohvati_konekciju()
    red = konekcija.execute(
        """
        SELECT k.id, k.korisnicko_ime, k.uloga
        FROM sesije s
        JOIN korisnici k ON k.id = s.korisnik_id
        WHERE s.token = ?
        """,
        (token,),
    ).fetchone()
    konekcija.close()
    if not red:
        raise HTTPException(status_code=401, detail="Sesija je istekla ili nije valjana.")
    return dict(red)


def normaliziraj_sliku(slika_url: str | None) -> str | None:
    if not slika_url:
        return None
    cist = slika_url.strip()
    if not cist:
        return None
    if cist.startswith("http://") or cist.startswith("https://"):
        return cist
    raise HTTPException(status_code=400, detail="URL slike mora počinjati s http:// ili https://")


@app.get("/api/status")
def provjera_statusa():
    return {"status": "aktivan", "grad": "Mostar"}


@app.post("/api/registracija", status_code=201)
def registracija(podaci: RegistracijaKorisnika):
    ime = podaci.korisnicko_ime.strip()
    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()

    postoji = kursor.execute(
        "SELECT id FROM korisnici WHERE LOWER(korisnicko_ime) = LOWER(?)",
        (ime,),
    ).fetchone()
    if postoji:
        konekcija.close()
        raise HTTPException(status_code=400, detail="Korisničko ime je već zauzeto.")

    kursor.execute(
        "INSERT INTO korisnici (korisnicko_ime, lozinka_hash, uloga) VALUES (?, ?, 'korisnik')",
        (ime, sifriraj_lozinku(podaci.lozinka)),
    )
    korisnik_id = kursor.lastrowid
    konekcija.commit()
    konekcija.close()

    token = kreiraj_sesiju(korisnik_id)
    korisnik_info = {"id": korisnik_id, "korisnicko_ime": ime, "uloga": "korisnik"}

    return {"token": token, "korisnik": korisnik_info}


@app.post("/api/prijava")
def prijava(podaci: PrijavaKorisnika):
    ime = podaci.korisnicko_ime.strip()
    konekcija = dohvati_konekciju()
    red = konekcija.execute(
        "SELECT id, korisnicko_ime, lozinka_hash, uloga FROM korisnici WHERE LOWER(korisnicko_ime) = LOWER(?)",
        (ime,),
    ).fetchone()
    konekcija.close()

    if not red or red["lozinka_hash"] != sifriraj_lozinku(podaci.lozinka):
        raise HTTPException(status_code=401, detail="Pogrešno korisničko ime ili lozinka.")

    token = kreiraj_sesiju(red["id"])
    korisnik_info = {
        "id": red["id"],
        "korisnicko_ime": red["korisnicko_ime"],
        "uloga": red["uloga"],
    }

    return {"token": token, "korisnik": korisnik_info}


@app.post("/api/odjava")
def odjava(authorization: Optional[str] = Header(default=None)):
    if authorization and authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "").strip()
        konekcija = dohvati_konekciju()
        konekcija.execute("DELETE FROM sesije WHERE token = ?", (token,))
        konekcija.commit()
        konekcija.close()
    return {"poruka": "Uspješno ste odjavljeni."}


@app.get("/api/oglasi")
def dohvati_oglase():
    konekcija = dohvati_konekciju()
    redovi = konekcija.execute(OGLAS_SELECT + " ORDER BY o.id DESC").fetchall()
    konekcija.close()
    return [dict(red) for red in redovi]


@app.post("/api/oglasi", status_code=201)
def kreiraj_oglas(oglas: NoviOglas, authorization: Optional[str] = Header(default=None)):
    korisnik = dohvati_trenutnog_korisnika(authorization)
    cista_slika = normaliziraj_sliku(oglas.slika_url)

    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()
    kursor.execute(
        """
        INSERT INTO oglasi (
            naslov, opis, kategorija, tip, stanje, slika_url,
            lokacija, kontakt, status, korisnik_id, autor_ime
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            oglas.naslov.strip(),
            oglas.opis.strip(),
            oglas.kategorija,
            oglas.tip,
            oglas.stanje or "Korišteno",
            cista_slika,
            oglas.lokacija.strip(),
            oglas.kontakt.strip(),
            oglas.status or "Aktivan",
            korisnik["id"],
            korisnik["korisnicko_ime"],
        ),
    )

    konekcija.commit()
    novi_id = kursor.lastrowid
    kreirani = kursor.execute(OGLAS_SELECT + " WHERE o.id = ?", (novi_id,)).fetchone()
    konekcija.close()
    return dict(kreirani)


@app.delete("/api/oglasi/{oglas_id}")
def obrisi_oglas(oglas_id: int, authorization: Optional[str] = Header(default=None)):
    korisnik = dohvati_trenutnog_korisnika(authorization)

    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()
    oglas = kursor.execute("SELECT * FROM oglasi WHERE id = ?", (oglas_id,)).fetchone()

    if not oglas:
        konekcija.close()
        raise HTTPException(status_code=404, detail="Oglas nije pronađen")

    # Admin može obrisati bilo koji oglas; običan korisnik samo svoj
    if korisnik["uloga"] != "admin" and oglas["korisnik_id"] != korisnik["id"]:
        konekcija.close()
        raise HTTPException(status_code=403, detail="Nemate dozvolu za brisanje tuđeg oglasa")

    kursor.execute("DELETE FROM oglasi WHERE id = ?", (oglas_id,))
    # Otvorene prijave za obrisani oglas se automatski zatvaraju
    kursor.execute(
        "UPDATE prijave SET status = 'Riješeno' WHERE oglas_id = ? AND status = 'Otvorena'",
        (oglas_id,),
    )
    konekcija.commit()
    konekcija.close()

    return {"poruka": "Oglas je uspješno obrisan"}


@app.put("/api/oglasi/{oglas_id}")
def azuriraj_oglas(
    oglas_id: int,
    oglas: AzurirajOglas,
    authorization: Optional[str] = Header(default=None)
):
    korisnik = dohvati_trenutnog_korisnika(authorization)

    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()
    postojeci = kursor.execute("SELECT * FROM oglasi WHERE id = ?", (oglas_id,)).fetchone()

    if not postojeci:
        konekcija.close()
        raise HTTPException(status_code=404, detail="Oglas nije pronađen")

    # Admin može ažurirati bilo koji oglas dok korisnik nemože
    if korisnik["uloga"] != "admin" and postojeci["korisnik_id"] != korisnik["id"]:
        konekcija.close()
        raise HTTPException(status_code=403, detail="Nemate dozvolu za ažuriranje tuđeg oglasa")

    cista_slika = normaliziraj_sliku(oglas.slika_url)
    kursor.execute(
        """
        UPDATE oglasi
        SET naslov = ?, opis = ?, kategorija = ?, tip = ?, stanje = ?,
            slika_url = ?, lokacija = ?, kontakt = ?, status = ?
        WHERE id = ?
        """,
        (
            oglas.naslov.strip(),
            oglas.opis.strip(),
            oglas.kategorija,
            oglas.tip,
            oglas.stanje or "Korišteno",
            cista_slika,
            oglas.lokacija.strip(),
            oglas.kontakt.strip(),
            oglas.status or "Aktivan",
            oglas_id,
        ),
    )

    konekcija.commit()

    azurirani = kursor.execute(OGLAS_SELECT + " WHERE o.id = ?", (oglas_id,)).fetchone()
    konekcija.close()
    return dict(azurirani)


# ---------------- OCJENE ----------------

@app.get("/api/korisnici/{korisnik_id}/ocjene")
def ocjene_korisnika(korisnik_id: int):
    konekcija = dohvati_konekciju()
    sazetak = konekcija.execute(
        "SELECT ROUND(AVG(ocjena), 1) AS prosjek, COUNT(*) AS broj FROM ocjene WHERE ocijenjeni_id = ?",
        (korisnik_id,),
    ).fetchone()
    lista = konekcija.execute(
        """
        SELECT oc.id, oc.ocjena, oc.komentar, oc.datum, oc.oglas_id, oc.ocjenjivac_id,
               k.korisnicko_ime AS ocjenjivac_ime
        FROM ocjene oc
        LEFT JOIN korisnici k ON k.id = oc.ocjenjivac_id
        WHERE oc.ocijenjeni_id = ?
        ORDER BY oc.datum DESC, oc.id DESC
        LIMIT 20
        """,
        (korisnik_id,),
    ).fetchall()
    konekcija.close()
    return {
        "prosjek": sazetak["prosjek"],
        "broj": sazetak["broj"],
        "lista": [dict(red) for red in lista],
    }


@app.post("/api/oglasi/{oglas_id}/ocjena")
def ocijeni_autora(
    oglas_id: int,
    podaci: NovaOcjena,
    authorization: Optional[str] = Header(default=None),
):
    korisnik = dohvati_trenutnog_korisnika(authorization)

    konekcija = dohvati_konekciju()
    oglas = konekcija.execute("SELECT * FROM oglasi WHERE id = ?", (oglas_id,)).fetchone()
    if not oglas:
        konekcija.close()
        raise HTTPException(status_code=404, detail="Oglas nije pronađen")
    if oglas["korisnik_id"] == korisnik["id"]:
        konekcija.close()
        raise HTTPException(status_code=400, detail="Ne možeš ocijeniti samog sebe.")
    if (oglas["status"] or "Aktivan") != "Završeno":
        konekcija.close()
        raise HTTPException(
            status_code=400,
            detail="Ocjena je moguća tek kad je oglas označen kao Završeno (nakon razmjene).",
        )

    komentar = (podaci.komentar or "").strip() or None
    # Jedan korisnik = jedna ocjena po oglasu (ponovno slanje mijenja staru ocjenu)
    konekcija.execute(
        """
        INSERT INTO ocjene (oglas_id, ocjenjivac_id, ocijenjeni_id, ocjena, komentar)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(oglas_id, ocjenjivac_id)
        DO UPDATE SET ocjena = excluded.ocjena, komentar = excluded.komentar, datum = CURRENT_TIMESTAMP
        """,
        (oglas_id, korisnik["id"], oglas["korisnik_id"], podaci.ocjena, komentar),
    )
    konekcija.commit()

    sazetak = konekcija.execute(
        "SELECT ROUND(AVG(ocjena), 1) AS prosjek, COUNT(*) AS broj FROM ocjene WHERE ocijenjeni_id = ?",
        (oglas["korisnik_id"],),
    ).fetchone()
    konekcija.close()

    return {
        "poruka": "Hvala na ocjeni!",
        "korisnik_id": oglas["korisnik_id"],
        "autor_prosjek": sazetak["prosjek"],
        "autor_broj_ocjena": sazetak["broj"],
    }


# ---------------- PRIJAVE OGLASA ----------------

@app.post("/api/oglasi/{oglas_id}/prijava", status_code=201)
def prijavi_oglas(
    oglas_id: int,
    podaci: NovaPrijava,
    authorization: Optional[str] = Header(default=None),
):
    korisnik = dohvati_trenutnog_korisnika(authorization)

    konekcija = dohvati_konekciju()
    oglas = konekcija.execute("SELECT * FROM oglasi WHERE id = ?", (oglas_id,)).fetchone()
    if not oglas:
        konekcija.close()
        raise HTTPException(status_code=404, detail="Oglas nije pronađen")
    if oglas["korisnik_id"] == korisnik["id"]:
        konekcija.close()
        raise HTTPException(status_code=400, detail="Ne možeš prijaviti vlastiti oglas.")

    postoji = konekcija.execute(
        "SELECT id FROM prijave WHERE oglas_id = ? AND prijavio_id = ?",
        (oglas_id, korisnik["id"]),
    ).fetchone()
    if postoji:
        konekcija.close()
        raise HTTPException(status_code=400, detail="Već si prijavio ovaj oglas.")

    konekcija.execute(
        "INSERT INTO prijave (oglas_id, prijavio_id, razlog, opis) VALUES (?, ?, ?, ?)",
        (oglas_id, korisnik["id"], podaci.razlog.strip(), (podaci.opis or "").strip() or None),
    )
    konekcija.commit()
    konekcija.close()
    return {"poruka": "Oglas je prijavljen. Admin će ga pregledati."}


def provjeri_admina(authorization: Optional[str]) -> dict:
    korisnik = dohvati_trenutnog_korisnika(authorization)
    if korisnik["uloga"] != "admin":
        raise HTTPException(status_code=403, detail="Samo admin može vidjeti prijave.")
    return korisnik


@app.get("/api/prijave")
def dohvati_prijave(authorization: Optional[str] = Header(default=None)):
    provjeri_admina(authorization)
    konekcija = dohvati_konekciju()
    redovi = konekcija.execute(
        """
        SELECT p.*,
               o.naslov AS oglas_naslov,
               o.autor_ime AS oglas_autor,
               k.korisnicko_ime AS prijavio_ime
        FROM prijave p
        LEFT JOIN oglasi o ON o.id = p.oglas_id
        LEFT JOIN korisnici k ON k.id = p.prijavio_id
        ORDER BY CASE p.status WHEN 'Otvorena' THEN 0 ELSE 1 END, p.datum DESC, p.id DESC
        """
    ).fetchall()
    konekcija.close()
    return [dict(red) for red in redovi]


@app.put("/api/prijave/{prijava_id}")
def azuriraj_prijavu(
    prijava_id: int,
    podaci: AzurirajPrijavu,
    authorization: Optional[str] = Header(default=None),
):
    provjeri_admina(authorization)
    if podaci.status not in STATUSI_PRIJAVE:
        raise HTTPException(status_code=400, detail="Nepoznat status prijave.")

    konekcija = dohvati_konekciju()
    kursor = konekcija.execute(
        "UPDATE prijave SET status = ? WHERE id = ?", (podaci.status, prijava_id)
    )
    konekcija.commit()
    konekcija.close()
    if kursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Prijava nije pronađena.")
    return {"id": prijava_id, "status": podaci.status}
