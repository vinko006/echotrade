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
    stanje: str = Field(default="Koristeno")
    slika_url: str = Field(default=None, max_length=500)
    lokacija: str
    kontakt: str
    status: str = Field(default="Aktivan")

class AzurirajOglas(BaseModel):
    naslov: str = Field(..., min_length=2, max_length=100)
    opis: str = Field(..., min_length=3, max_length=1000)
    kategorija: str
    tip: str
    stanje: str = Field(default="Korišteno")
    slika_url: str | None = Field(default=None, max_length=500)
    lokacija: str
    kontakt: str
    status: str = Field(default="Aktivan")


class NovaOcjena(BaseModel):
    ocjena: int = Field(..., ge=1, le=5)
    komentar: str | None = Field(default=None, max_length=300)


class NovaPrijava(BaseModel):
    razlog: str = Field(..., min_length=2, max_length=60)
    opis: str | None = Field(default=None, max_length=500)


class AzurirajPrijavu(BaseModel):
    status: str
