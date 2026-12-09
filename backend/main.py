import secrets
from typing import Optional
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from database import dohvati_konekciju, inicijaliziraj_bazu, sifriraj_lozinku
from models import RegistracijaKorisnika, PrijavaKorisnika, NoviOglas, AzurirajOglas

app = FastAPI(title="EchoTrade API")

# Omogućuje Vue frontendu da šalje zahtjeve na backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Aktivne sesije u memoriji: token -> {"id": int, "korisnicko_ime": str, "uloga": str}
aktivne_sesije: dict[str, dict] = {}


@app.on_event("startup")
def pokretanje():
    inicijaliziraj_bazu()


def dohvati_trenutnog_korisnika(authorization: Optional[str]) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Potrebna je prijava.")
    token = authorization.replace("Bearer ", "").strip()
    korisnik = aktivne_sesije.get(token)
    if not korisnik:
        raise HTTPException(status_code=401, detail="Sesija je istekla ili nije valjana.")
    return korisnik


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

    token = secrets.token_hex(24)
    korisnik_info = {"id": korisnik_id, "korisnicko_ime": ime, "uloga": "korisnik"}
    aktivne_sesije[token] = korisnik_info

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

    token = secrets.token_hex(24)
    korisnik_info = {
        "id": red["id"],
        "korisnicko_ime": red["korisnicko_ime"],
        "uloga": red["uloga"],
    }
    aktivne_sesije[token] = korisnik_info

    return {"token": token, "korisnik": korisnik_info}


@app.post("/api/odjava")
def odjava(authorization: Optional[str] = Header(default=None)):
    if authorization and authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "").strip()
        aktivne_sesije.pop(token, None)
    return {"poruka": "Uspješno ste odjavljeni."}


@app.get("/api/oglasi")
def dohvati_oglase():
    konekcija = dohvati_konekciju()
    redovi = konekcija.execute("SELECT * FROM oglasi ORDER BY id DESC").fetchall()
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
    kreirani = kursor.execute("SELECT * FROM oglasi WHERE id = ?", (novi_id,)).fetchone()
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

    azurirani = kursor.execute("SELECT * FROM oglasi WHERE id = ?", (oglas_id,)).fetchone()
    konekcija.close()
    return dict(azurirani)