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

```powershell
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

```powershell
cd frontend
npm install
npm run dev
```

Aplikacija je dostupna na: http://localhost:5173

## Testni računi

| Korisničko ime | Lozinka | Uloga |
|---|---|---|
| `admin` | `admin123` | admin |
| `Korisnik123` | `lozinka123` | običan korisnik |

> Za testiranje poruka između dva korisnika: prijavi se kao jedan korisnik u običnom prozoru, a kao drugi u incognito prozoru.

## Funkcionalnosti

### Oglasi
- Objava, uređivanje i brisanje oglasa (kategorija, tip *Besplatno / Razmjena*, stanje, lokacija, status *Aktivan / Završeno*)
- **Upload slike** s računara ili telefona (slika se automatski smanji prije slanja) ili unos linka slike
- **Automatska slika po kategoriji** ako oglas nema sliku ili link ne radi
- Pretraga i filteri: kategorija, tip, status i **kvart** (Centar, Rondo, Bijeli Brijeg…)
- **Favoriti ❤️** – korisnik sačuva oglase i vidi ih u posebnom tabu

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
- **Blokiranje korisnika** – blokirani korisnik se odmah odjavljuje, ne može se prijaviti, a njegovi oglasi se sakrivaju

## Sigurnost

- **Šifriranje lozinki**: PBKDF2-SHA256 sa nasumičnom solju i 600.000 iteracija (stari SHA-256 hashevi se automatski nadograde pri prijavi)
- **Sesije u bazi** – prijava preživi restart servera, a token **ističe nakon 7 dana**
- **Zaštita od pogađanja lozinke** – nakon 5 pogrešnih pokušaja u 10 minuta prijava se blokira na 5 minuta
- **Kontakt** (telefon/e-mail) vide samo prijavljeni korisnici (zaštita od botova)
- **Upload slika**: provjerava se stvarni sadržaj fajla (JPG/PNG/WEBP/GIF), max 5 MB, fajlovi dobijaju nasumično ime
- Admin rute su dostupne samo korisnicima s ulogom `admin`

## Struktura projekta

```
echotrade/
├── backend/
│   ├── main.py          # FastAPI rute (oglasi, korisnici, poruke, ocjene, prijave, admin)
│   ├── database.py      # konekcija na bazu, kreiranje tabela, šifriranje lozinki
│   ├── models.py        # Pydantic modeli za validaciju podataka
│   ├── requirements.txt
│   └── uploads/         # uploadovane slike (ne ide na Git)
└── frontend/
    └── src/
        ├── App.vue      # cijela aplikacija (prikazi, modali, logika)
        ├── main.js
        └── style.css
```

## Tabele u bazi

`korisnici`, `oglasi`, `sesije`, `poruke`, `ocjene`, `prijave`, `favoriti`
