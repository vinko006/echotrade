from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from database import dohvati_konekciju, inicijaliziraj_bazu

app = FastAPI(title="EchoTrade API")

# Omogućuje Vue frontendu da šalje zahtjeve na backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class NoviOglas(BaseModel):
    naslov: str
    opis: str
    kategorija: str
    tip: str          # npr. "Besplatno" ili "Razmjena"
    lokacija: str     # npr. "Mostar - Centar", "Mostar - Rondo"
    kontakt: str


@app.on_event("startup")
def pokretanje():
    inicijaliziraj_bazu()


@app.get("/api/status")
def provjera_statusa():
    return {"status": "aktivan", "grad": "Mostar"}


@app.get("/api/oglasi")
def dohvati_oglase():
    konekcija = dohvati_konekciju()
    redovi = konekcija.execute("SELECT * FROM oglasi ORDER BY id DESC").fetchall()
    konekcija.close()
    return [dict(red) for red in redovi]


@app.post("/api/oglasi", status_code=201)
def kreiraj_oglas(oglas: NoviOglas):
    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()
    kursor.execute(
        """
        INSERT INTO oglasi (naslov, opis, kategorija, tip, lokacija, kontakt)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            oglas.naslov,
            oglas.opis,
            oglas.kategorija,
            oglas.tip,
            oglas.lokacija,
            oglas.kontakt,
        ),
    )
    konekcija.commit()
    novi_id = kursor.lastrowid
    kreirani = konekcija.execute("SELECT * FROM oglasi WHERE id = ?", (novi_id,)).fetchone()
    konekcija.close()
    return dict(kreirani)

@app.delete("/api/oglasi/{oglas_id}")
def obrisi_oglas(oglas_id: int):
    konekcija = dohvati_konekciju()
    kursor = konekcija.cursor()
    kursor.execute("DELETE FROM oglasi WHERE id = ?", (oglas_id,))
    konekcija.commit()
    obrisano = kursor.rowcount
    konekcija.close()

    if obrisano == 0:
        raise HTTPException(status_code=404, detail="Oglas nije pronađen")

    return {"poruka": "Oglas je uspješno obrisan"}