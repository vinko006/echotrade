# EchoTrade ⇄

**EchoTrade** je web aplikacija za poklanjanje i razmjenu stvari u Mostaru. Korisnici objavljuju predmete koje im ne trebaju (knjige za faks, elektroniku, namještaj, odjeću…), dogovaraju razmjenu preko poruka i nakon razmjene ocjenjuju jedni druge.

## Tehnologije

| Dio | Tehnologija |
|---|---|
| Frontend | Vue 3 (`<script setup>`), Vite, Tailwind CSS |
| Backend | Python, FastAPI, Uvicorn |
| Baza | SQLite (`backend/echotrade.db`, kreira se automatski) |

## Pokretanje

Potrebno je: **Python 3.10+** i **Node.js 18+**.

### 1. Backend (port 8000)

```
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows (na macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Pri prvom pokretanju baza se sama kreira i popuni testnim podacima.
API dokumentacija je dostupna na: http://127.0.0.1:8000/docs

### 2. Frontend (port 5173)

U drugom terminalu:

```
cd frontend
npm install
npm run dev
```

Aplikacija je dostupna na: http://localhost:5173

### Pokretanje na lokalnoj mreži (testiranje s mobitela)

Ako aplikaciju otvaraš s telefona ili drugog uređaja na istoj Wi-Fi mreži, pokreni servise s `--host` opcijom i koristi lokalnu IPv4 adresu računala (npr. `192.168.1.x`):

uvicorn main:app --reload --host 0.0.0.0 --port 8000

npm run dev -- --host

## Testni računi

| Korisničko ime | Lozinka | Uloga |
|---|---|---|
| `admin` | `admin123` | admin |
| `Korisnik123` | `lozinka123` | običan korisnik |

> Za testiranje poruka između dva korisnika: prijavi se kao jedan korisnik u običnom prozoru, a kao drugi u incognito prozoru (ili na drugom uređaju).

## Funkcionalnosti

### Oglasi
- Objava, uređivanje i brisanje oglasa (kategorija, tip *Besplatno / Razmjena*, stanje, lokacija, status *Aktivan / Završeno*)
- **Učitavanje slike** s računala ili telefona (slika se automatski smanji prije slanja) ili unos linka slike
- **Automatska slika po kategoriji** ako oglas nema sliku ili link ne radi
- Pretraga, brojač rezultata, brzo čišćenje filtera i filteri po kategoriji, tipu, statusu i **kvartu** (Centar, Rondo, Bijeli Brijeg…)
- **Kopiranje linka oglasa** jednim klikom
- **Favoriti ❤️** – korisnik sprema oglase i vidi ih u posebnom tabu

### Korisnici
- Registracija, prijava i odjava
- **Profil korisnika** – datum od kad je član, aktivni oglasi, završene razmjene, prosječna ocjena i komentari
- **Ocjene 1–5 ⭐** – nakon razmjene (kad je oglas *Završeno*) korisnik može ocijeniti vlasnika oglasa

### Poruke
- Privatne poruke između korisnika, vezane za konkretan oglas
- Broj nepročitanih poruka na zvonu 🔔, oznake *Poslano / Pročitano*
- Nove poruke se automatski provjeravaju svakih 5 sekundi

### Admin panel
- **Statistika**: broj korisnika, oglasa, završenih razmjena, poruka, ocjena i otvorenih prijava
- **Prijave oglasa** – korisnici prijavljuju spam / neprikladne oglase, admin ih rješava, odbacuje ili briše oglas
- **Blokiranje korisnika** – blokirani korisnik se odmah odjavljuje, ne može se prijaviti, a njegovi oglasi se skrivaju

## Sigurnost

- **Šifriranje lozinki**: PBKDF2-SHA256 s nasumičnom solju i 600.000 iteracija (stari SHA-256 hashevi se automatski nadograđuju pri prijavi)
- **Sesije u bazi** – prijava preživi restart servera, a token **ističe nakon 7 dana**
- **Zaštita od pogađanja lozinke** – nakon 5 pogrešnih pokušaja u 10 minuta prijava se blokira na 5 minuta
- **Kontakt** (telefon/e-mail) vide samo prijavljeni korisnici (zaštita od botova)
- **Učitavanje slika**: provjerava se stvarni sadržaj datoteke (JPG/PNG/WEBP/GIF) uz smanjenje veličine na klijentu i nasumični naziv datoteke
- Admin rute su dostupne samo korisnicima s ulogom `admin`

## Struktura projekta

```
echotrade/
├── backend/
│   ├── main.py                  # FastAPI rute (oglasi, korisnici, poruke, ocjene, prijave, admin)
│   ├── database.py              # konekcija na bazu, kreiranje tablica, šifriranje lozinki
│   ├── models.py                # Pydantic modeli za validaciju podataka
│   ├── requirements.txt
│   └── uploads/                 # učitane slike (ignorirano u Gitu)
└── frontend/
    └── src/
        ├── App.vue              # glavni okvir aplikacije i koordinacija prikaza
        ├── composables/
        │   └── useEchoTradeApi.js
        ├── components/          # pregledi i modali (oglasi, detalji, forma, profil, poruke...)
        ├── main.js
        └── style.css
```
## Tablice u bazi

`korisnici`, `oglasi`, `sesije`, `poruke`, `ocjene`, `prijave`, `favoriti`
