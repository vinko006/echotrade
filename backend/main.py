import base64
import os
import re
import secrets
import time
import uuid
from typing import Optional
from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from database import (
    dohvati_konekciju,
    inicijaliziraj_bazu,
    sifriraj_lozinku,
    provjeri_lozinku,
    je_stari_hash,
)
from models import (
    RegistracijaKorisnika,
    PrijavaKorisnika,
    NoviOglas,
    AzurirajOglas,
    NovaOcjena,
    NovaPrijava,
    AzurirajPrijavu,
    NovaPoruka,
    UploadSlike,
    BlokadaKorisnika,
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

# Sesija važi 7 dana od prijave, nakon toga treba se ponovo prijaviti
TRAJANJE_SESIJE_DANA = 7

# Zaštita od pogađanja lozinke: 5 pogrešnih pokušaja u 10 min = blokada prijave na 5 min
MAX_POGRESNIH_POKUSAJA = 5
PROZOR_POKUSAJA_SEKUNDI = 10 * 60
BLOKADA_PRIJAVE_SEKUNDI = 5 * 60
pogresni_pokusaji: dict[str, list[float]] = {}
prijava_blokirana_do: dict[str, float] = {}

# Uploadovane slike oglasa
FOLDER_SLIKA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
MAX_VELICINA_SLIKE = 5 * 1024 * 1024  # 5 MB

# Sesije se čuvaju u bazi (tablica "sesije"), pa prijava ostaje važeća
# i nakon što se server restartuje (npr. uvicorn --reload nakon spremanja koda).
def kreiraj_sesiju(korisnik_id: int) -> str:
    token = secrets.token_hex(24)
    konekcija = dohvati_konekciju()
    # Usput obriši istekle sesije da se baza ne puni
    konekcija.execute(
        "DELETE FROM sesije WHERE datum_kreiranja < datetime('now', ?)",
        (f"-{TRAJANJE_SESIJE_DANA} days",),
    )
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
          AND s.datum_kreiranja >= datetime('now', ?)
          AND k.blokiran = 0
        """,
        (token, f"-{TRAJANJE_SESIJE_DANA} days"),
    ).fetchone()
    konekcija.close()
    if not red:
        raise HTTPException(status_code=401, detail="Sesija je istekla ili nije valjana.")
    return dict(red)


def opcioni_korisnik(authorization: Optional[str]) -> dict | None:
    """Vraća prijavljenog korisnika ili None (za rute koje rade i bez prijave)."""
    try:
        return dohvati_trenutnog_korisnika(authorization)
    except HTTPException:
        return None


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
    kljuc = ime.lower()
    sada = time.time()

    # Je li prijava za ovo korisničko ime trenutno blokirana?
    blokirano_do = prijava_blokirana_do.get(kljuc, 0)
    if blokirano_do > sada:
        minute = max(1, round((blokirano_do - sada) / 60))
        raise HTTPException(
            status_code=429,
            detail=f"Previše pogrešnih pokušaja. Pokušaj ponovo za {minute} min.",
        )

    konekcija = dohvati_konekciju()
    red = konekcija.execute(
        "SELECT id, korisnicko_ime, lozinka_hash, uloga, blokiran FROM korisnici WHERE LOWER(korisnicko_ime) = LOWER(?)",
        (ime,),
    ).fetchone()
    konekcija.close()

    if not red or not provjeri_lozinku(podaci.lozinka, red["lozinka_hash"]):
        pokusaji = [t for t in pogresni_pokusaji.get(kljuc, []) if sada - t < PROZOR_POKUSAJA_SEKUNDI]
        pokusaji.append(sada)
        if len(pokusaji) >= MAX_POGRESNIH_POKUSAJA:
            pogresni_pokusaji.pop(kljuc, None)
            prijava_blokirana_do[kljuc] = sada + BLOKADA_PRIJAVE_SEKUNDI
            raise HTTPException(
                status_code=429,
                detail=f"Previše pogrešnih pokušaja. Prijava je blokirana na {BLOKADA_PRIJAVE_SEKUNDI // 60} min.",
            )
        pogresni_pokusaji[kljuc] = pokusaji
        preostalo = MAX_POGRESNIH_POKUSAJA - len(pokusaji)
        raise HTTPException(
            status_code=401,
            detail=f"Pogrešno korisničko ime ili lozinka. Preostalo pokušaja: {preostalo}.",
        )

    pogresni_pokusaji.pop(kljuc, None)
    prijava_blokirana_do.pop(kljuc, None)

    if red["blokiran"]:
        raise HTTPException(status_code=403, detail="Ovaj račun je blokiran od strane admina.")

    # Stari računi (obični SHA-256) se automatski prebacuju na novo šifriranje pri prijavi
    if je_stari_hash(red["lozinka_hash"]):
        konekcija = dohvati_konekciju()
        konekcija.execute(
            "UPDATE korisnici SET lozinka_hash = ? WHERE id = ?",
            (sifriraj_lozinku(podaci.lozinka), red["id"]),
        )
        konekcija.commit()
        konekcija.close()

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
def dohvati_oglase(authorization: Optional[str] = Header(default=None)):
    korisnik = opcioni_korisnik(authorization)
    je_admin = bool(korisnik and korisnik["uloga"] == "admin")

    upit = OGLAS_SELECT
    if not je_admin:
        # Oglasi blokiranih korisnika se ne prikazuju (admin ih i dalje vidi)
        upit += " WHERE o.korisnik_id IS NULL OR o.korisnik_id NOT IN (SELECT id FROM korisnici WHERE blokiran = 1)"
    upit += " ORDER BY o.id DESC"

    konekcija = dohvati_konekciju()
    redovi = konekcija.execute(upit).fetchall()
    konekcija.close()

    oglasi = [dict(red) for red in redovi]
    if not korisnik:
        # Kontakt vide samo prijavljeni korisnici (zaštita od botova)
        for oglas in oglasi:
            oglas["kontakt"] = None
    return oglasi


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
    kursor.execute("DELETE FROM favoriti WHERE oglas_id = ?", (oglas_id,))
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
               o.korisnik_id AS oglas_korisnik_id,
               ka.blokiran AS autor_blokiran,
               k.korisnicko_ime AS prijavio_ime
        FROM prijave p
        LEFT JOIN oglasi o ON o.id = p.oglas_id
        LEFT JOIN korisnici ka ON ka.id = o.korisnik_id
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


# ---------------- PORUKE ----------------

@app.get("/api/razgovori")
def moji_razgovori(authorization: Optional[str] = Header(default=None)):
    korisnik = dohvati_trenutnog_korisnika(authorization)
    konekcija = dohvati_konekciju()
    redovi = konekcija.execute(
        """
        SELECT r.oglas_id,
               r.sugovornik_id,
               r.neprocitane,
               k.korisnicko_ime AS sugovornik_ime,
               o.naslov AS oglas_naslov,
               o.lokacija AS lokacija,
               z.tekst AS zadnja_poruka,
               z.datum AS zadnje_vrijeme,
               z.posiljalac_id AS zadnji_posiljalac_id
        FROM (
            SELECT p.oglas_id,
                   CASE WHEN p.posiljalac_id = :ja THEN p.primalac_id ELSE p.posiljalac_id END AS sugovornik_id,
                   MAX(p.id) AS zadnja_id,
                   SUM(CASE WHEN p.primalac_id = :ja AND p.procitano = 0 THEN 1 ELSE 0 END) AS neprocitane
            FROM poruke p
            WHERE p.posiljalac_id = :ja OR p.primalac_id = :ja
            GROUP BY p.oglas_id, sugovornik_id
        ) r
        JOIN poruke z ON z.id = r.zadnja_id
        LEFT JOIN korisnici k ON k.id = r.sugovornik_id
        LEFT JOIN oglasi o ON o.id = r.oglas_id
        ORDER BY r.zadnja_id DESC
        """,
        {"ja": korisnik["id"]},
    ).fetchall()
    konekcija.close()
    return [dict(red) for red in redovi]


@app.get("/api/razgovori/{oglas_id}/{sugovornik_id}")
def poruke_razgovora(
    oglas_id: int,
    sugovornik_id: int,
    authorization: Optional[str] = Header(default=None),
):
    korisnik = dohvati_trenutnog_korisnika(authorization)
    konekcija = dohvati_konekciju()
    redovi = konekcija.execute(
        """
        SELECT id, oglas_id, posiljalac_id, primalac_id, tekst, procitano, datum
        FROM poruke
        WHERE oglas_id = :oglas
          AND ((posiljalac_id = :ja AND primalac_id = :on)
            OR (posiljalac_id = :on AND primalac_id = :ja))
        ORDER BY id ASC
        """,
        {"oglas": oglas_id, "ja": korisnik["id"], "on": sugovornik_id},
    ).fetchall()

    # Otvaranjem razgovora poruke koje sam primio postaju pročitane
    konekcija.execute(
        """
        UPDATE poruke SET procitano = 1
        WHERE oglas_id = ? AND posiljalac_id = ? AND primalac_id = ? AND procitano = 0
        """,
        (oglas_id, sugovornik_id, korisnik["id"]),
    )
    konekcija.commit()
    konekcija.close()
    return [dict(red) for red in redovi]


@app.post("/api/poruke", status_code=201)
def posalji_poruku(podaci: NovaPoruka, authorization: Optional[str] = Header(default=None)):
    korisnik = dohvati_trenutnog_korisnika(authorization)
    tekst = podaci.tekst.strip()
    if not tekst:
        raise HTTPException(status_code=400, detail="Poruka ne može biti prazna.")
    if podaci.primalac_id == korisnik["id"]:
        raise HTTPException(status_code=400, detail="Ne možeš slati poruke samom sebi.")

    konekcija = dohvati_konekciju()
    oglas = konekcija.execute(
        "SELECT id, korisnik_id FROM oglasi WHERE id = ?", (podaci.oglas_id,)
    ).fetchone()
    primalac = konekcija.execute(
        "SELECT id FROM korisnici WHERE id = ?", (podaci.primalac_id,)
    ).fetchone()
    if not oglas or not primalac:
        konekcija.close()
        raise HTTPException(status_code=404, detail="Oglas ili korisnik nije pronađen.")

    # Razgovor o oglasu uvijek uključuje vlasnika oglasa
    if oglas["korisnik_id"] not in (korisnik["id"], podaci.primalac_id):
        konekcija.close()
        raise HTTPException(status_code=400, detail="Poruka mora ići vlasniku oglasa.")

    kursor = konekcija.execute(
        "INSERT INTO poruke (oglas_id, posiljalac_id, primalac_id, tekst) VALUES (?, ?, ?, ?)",
        (podaci.oglas_id, korisnik["id"], podaci.primalac_id, tekst),
    )
    konekcija.commit()
    nova = konekcija.execute(
        "SELECT id, oglas_id, posiljalac_id, primalac_id, tekst, procitano, datum FROM poruke WHERE id = ?",
        (kursor.lastrowid,),
    ).fetchone()
    konekcija.close()
    return dict(nova)


@app.get("/api/poruke/neprocitane")
def broj_neprocitanih(authorization: Optional[str] = Header(default=None)):
    korisnik = dohvati_trenutnog_korisnika(authorization)
    konekcija = dohvati_konekciju()
    broj = konekcija.execute(
        "SELECT COUNT(*) FROM poruke WHERE primalac_id = ? AND procitano = 0",
        (korisnik["id"],),
    ).fetchone()[0]
    konekcija.close()
    return {"broj": broj}


# ---------------- UPLOAD SLIKA ----------------

def prepoznaj_tip_slike(bajtovi: bytes) -> str | None:
    if bajtovi.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if bajtovi.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if bajtovi.startswith(b"GIF8"):
        return "gif"
    if bajtovi[:4] == b"RIFF" and bajtovi[8:12] == b"WEBP":
        return "webp"
    return None


@app.post("/api/slike", status_code=201)
def upload_slike(
    podaci: UploadSlike,
    request: Request,
    authorization: Optional[str] = Header(default=None),
):
    dohvati_trenutnog_korisnika(authorization)

    tekst = podaci.slika.strip()
    if tekst.startswith("data:") and "," in tekst:
        tekst = tekst.split(",", 1)[1]
    try:
        bajtovi = base64.b64decode(tekst, validate=True)
    except ValueError:
        raise HTTPException(status_code=400, detail="Neispravan format slike.")

    if len(bajtovi) > MAX_VELICINA_SLIKE:
        raise HTTPException(status_code=413, detail="Slika je prevelika (najviše 5 MB).")

    # Provjeravamo stvarni sadržaj fajla, ne samo ekstenziju
    ekstenzija = prepoznaj_tip_slike(bajtovi)
    if not ekstenzija:
        raise HTTPException(status_code=400, detail="Dozvoljene su samo JPG, PNG, WEBP i GIF slike.")

    os.makedirs(FOLDER_SLIKA, exist_ok=True)
    ime_fajla = f"{uuid.uuid4().hex}.{ekstenzija}"
    with open(os.path.join(FOLDER_SLIKA, ime_fajla), "wb") as fajl:
        fajl.write(bajtovi)

    url = str(request.base_url).rstrip("/") + f"/uploads/{ime_fajla}"
    return {"url": url}


@app.get("/uploads/{ime_fajla}")
def prikazi_sliku(ime_fajla: str):
    # Samo imena koja smo mi generisali (štiti od ../ trikova)
    if not re.fullmatch(r"[0-9a-f]{32}\.(jpg|png|gif|webp)", ime_fajla):
        raise HTTPException(status_code=404, detail="Slika nije pronađena.")
    putanja = os.path.join(FOLDER_SLIKA, ime_fajla)
    if not os.path.isfile(putanja):
        raise HTTPException(status_code=404, detail="Slika nije pronađena.")
    return FileResponse(putanja)


# ---------------- PROFIL KORISNIKA ----------------

@app.get("/api/korisnici/{korisnik_id}/profil")
def profil_korisnika(korisnik_id: int):
    konekcija = dohvati_konekciju()
    korisnik = konekcija.execute(
        "SELECT id, korisnicko_ime, uloga, datum_registracije, blokiran FROM korisnici WHERE id = ?",
        (korisnik_id,),
    ).fetchone()
    if not korisnik:
        konekcija.close()
        raise HTTPException(status_code=404, detail="Korisnik nije pronađen.")

    oglasi = konekcija.execute(
        """
        SELECT COUNT(*) AS ukupno,
               SUM(CASE WHEN COALESCE(status, 'Aktivan') = 'Aktivan' THEN 1 ELSE 0 END) AS aktivni,
               SUM(CASE WHEN status = 'Završeno' THEN 1 ELSE 0 END) AS zavrseni
        FROM oglasi WHERE korisnik_id = ?
        """,
        (korisnik_id,),
    ).fetchone()
    ocjene = konekcija.execute(
        "SELECT ROUND(AVG(ocjena), 1) AS prosjek, COUNT(*) AS broj FROM ocjene WHERE ocijenjeni_id = ?",
        (korisnik_id,),
    ).fetchone()
    konekcija.close()

    return {
        **dict(korisnik),
        "broj_oglasa": oglasi["ukupno"] or 0,
        "aktivni_oglasi": oglasi["aktivni"] or 0,
        "zavrseni_oglasi": oglasi["zavrseni"] or 0,
        "prosjek": ocjene["prosjek"],
        "broj_ocjena": ocjene["broj"],
    }


# ---------------- FAVORITI ----------------

@app.get("/api/favoriti")
def moji_favoriti(authorization: Optional[str] = Header(default=None)):
    korisnik = dohvati_trenutnog_korisnika(authorization)
    konekcija = dohvati_konekciju()
    redovi = konekcija.execute(
        "SELECT oglas_id FROM favoriti WHERE korisnik_id = ? ORDER BY datum DESC",
        (korisnik["id"],),
    ).fetchall()
    konekcija.close()
    return [red["oglas_id"] for red in redovi]


@app.post("/api/favoriti/{oglas_id}", status_code=201)
def dodaj_favorit(oglas_id: int, authorization: Optional[str] = Header(default=None)):
    korisnik = dohvati_trenutnog_korisnika(authorization)
    konekcija = dohvati_konekciju()
    if not konekcija.execute("SELECT 1 FROM oglasi WHERE id = ?", (oglas_id,)).fetchone():
        konekcija.close()
        raise HTTPException(status_code=404, detail="Oglas nije pronađen")
    konekcija.execute(
        "INSERT OR IGNORE INTO favoriti (korisnik_id, oglas_id) VALUES (?, ?)",
        (korisnik["id"], oglas_id),
    )
    konekcija.commit()
    konekcija.close()
    return {"oglas_id": oglas_id, "favorit": True}


@app.delete("/api/favoriti/{oglas_id}")
def ukloni_favorit(oglas_id: int, authorization: Optional[str] = Header(default=None)):
    korisnik = dohvati_trenutnog_korisnika(authorization)
    konekcija = dohvati_konekciju()
    konekcija.execute(
        "DELETE FROM favoriti WHERE korisnik_id = ? AND oglas_id = ?",
        (korisnik["id"], oglas_id),
    )
    konekcija.commit()
    konekcija.close()
    return {"oglas_id": oglas_id, "favorit": False}


# ---------------- ADMIN: KORISNICI I STATISTIKA ----------------

@app.get("/api/admin/korisnici")
def admin_korisnici(authorization: Optional[str] = Header(default=None)):
    provjeri_admina(authorization)
    konekcija = dohvati_konekciju()
    redovi = konekcija.execute(
        """
        SELECT k.id, k.korisnicko_ime, k.uloga, k.datum_registracije, k.blokiran,
               (SELECT COUNT(*) FROM oglasi o WHERE o.korisnik_id = k.id) AS broj_oglasa,
               (SELECT COUNT(*) FROM prijave p JOIN oglasi o ON o.id = p.oglas_id
                 WHERE o.korisnik_id = k.id) AS broj_prijava,
               (SELECT ROUND(AVG(oc.ocjena), 1) FROM ocjene oc WHERE oc.ocijenjeni_id = k.id) AS prosjek
        FROM korisnici k
        ORDER BY k.blokiran DESC, broj_prijava DESC, k.id ASC
        """
    ).fetchall()
    konekcija.close()
    return [dict(red) for red in redovi]


@app.put("/api/admin/korisnici/{korisnik_id}/blokada")
def blokiraj_korisnika(
    korisnik_id: int,
    podaci: BlokadaKorisnika,
    authorization: Optional[str] = Header(default=None),
):
    admin = provjeri_admina(authorization)
    if korisnik_id == admin["id"]:
        raise HTTPException(status_code=400, detail="Ne možeš blokirati samog sebe.")

    konekcija = dohvati_konekciju()
    korisnik = konekcija.execute(
        "SELECT id, korisnicko_ime, uloga FROM korisnici WHERE id = ?", (korisnik_id,)
    ).fetchone()
    if not korisnik:
        konekcija.close()
        raise HTTPException(status_code=404, detail="Korisnik nije pronađen.")
    if korisnik["uloga"] == "admin":
        konekcija.close()
        raise HTTPException(status_code=400, detail="Admin se ne može blokirati.")

    konekcija.execute(
        "UPDATE korisnici SET blokiran = ? WHERE id = ?",
        (1 if podaci.blokiran else 0, korisnik_id),
    )
    if podaci.blokiran:
        # Blokirani korisnik se odmah odjavljuje sa svih uređaja
        konekcija.execute("DELETE FROM sesije WHERE korisnik_id = ?", (korisnik_id,))
    konekcija.commit()
    konekcija.close()
    return {"id": korisnik_id, "korisnicko_ime": korisnik["korisnicko_ime"], "blokiran": podaci.blokiran}


@app.get("/api/admin/statistika")
def admin_statistika(authorization: Optional[str] = Header(default=None)):
    provjeri_admina(authorization)
    konekcija = dohvati_konekciju()

    def broj(upit: str) -> int:
        return konekcija.execute(upit).fetchone()[0] or 0

    rezultat = {
        "korisnici": broj("SELECT COUNT(*) FROM korisnici"),
        "blokirani_korisnici": broj("SELECT COUNT(*) FROM korisnici WHERE blokiran = 1"),
        "novi_korisnici_7_dana": broj(
            "SELECT COUNT(*) FROM korisnici WHERE datum_registracije >= datetime('now', '-7 days')"
        ),
        "oglasi": broj("SELECT COUNT(*) FROM oglasi"),
        "aktivni_oglasi": broj("SELECT COUNT(*) FROM oglasi WHERE COALESCE(status, 'Aktivan') = 'Aktivan'"),
        "zavrsene_razmjene": broj("SELECT COUNT(*) FROM oglasi WHERE status = 'Završeno'"),
        "poruke": broj("SELECT COUNT(*) FROM poruke"),
        "ocjene": broj("SELECT COUNT(*) FROM ocjene"),
        "prosjecna_ocjena": konekcija.execute("SELECT ROUND(AVG(ocjena), 1) FROM ocjene").fetchone()[0],
        "otvorene_prijave": broj("SELECT COUNT(*) FROM prijave WHERE status = 'Otvorena'"),
    }
    konekcija.close()
    return rezultat
