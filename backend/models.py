from pydantic import BaseModel, Field


class RegistracijaKorisnika(BaseModel):
    korisnicko_ime: str = Field(..., min_length=3, max_length=30)
    lozinka: str = Field(..., min_length=4, max_length=100)


class PrijavaKorisnika(BaseModel):
    korisnicko_ime: str
    lozinka: str


class NoviOglas(BaseModel):
    naslov: str = Field(..., min_length=2, max_length=100)
    opis: str = Field(..., min_length=3, max_length=1000)
    kategorija: str
    tip: str
    lokacija: str
    kontakt: str

class AzurirajOglas(BaseModel):
    pass