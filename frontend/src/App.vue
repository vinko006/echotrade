<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from "vue";

const API_BASE = "http://127.0.0.1:8000/api";
const API_OGLASI = `${API_BASE}/oglasi`;
const STORAGE_RAZGOVORI = "echotrade_razgovori";
const STORAGE_AKTIVNI_RAZGOVOR = "echotrade_aktivni_razgovor";

const kategorije = [
  "Dom i namještaj",
  "Elektronika",
  "Knjige i faks",
  "Odjeća i obuća",
  "Ostalo",
];

const oglasi = ref([]);
const ucitavanje = ref(false);
const greska = ref("");
const neispravneSlike = ref({});

// Aktivni prikaz u navigaciji: "dashboard" | "moje_objave" | "poruke"
const aktivniTab = ref("dashboard");
const inputPretrageRef = ref(null);
const sekcijaPretrageRef = ref(null);

// Pretraga i filteri
const pojamPretrage = ref("");
const odabranaKategorija = ref("Sve");
const odabraniTip = ref("Svi");
const odabraniStatus = ref("Svi");
const samoMojiOglasi = ref(false);
const odabraniKvart = ref("Svi");

// Razgovori nastaju isključivo klikom na "Poruka" na nekom oglasu i čuvaju se u localStorage
const razgovori = ref(
  JSON.parse(localStorage.getItem(STORAGE_RAZGOVORI) || "[]")
);
const odabraniRazgovorId = ref(
  localStorage.getItem(STORAGE_AKTIVNI_RAZGOVOR) || null
);
const novaPorukaTekst = ref("");

watch(
  razgovori,
  (noveVrijednosti) => {
    localStorage.setItem(STORAGE_RAZGOVORI, JSON.stringify(noveVrijednosti));
  },
  { deep: true }
);

watch(odabraniRazgovorId, (noviId) => {
  if (noviId) {
    localStorage.setItem(STORAGE_AKTIVNI_RAZGOVOR, noviId);
  } else {
    localStorage.removeItem(STORAGE_AKTIVNI_RAZGOVOR);
  }
});

// Modal detaljnog pregleda oglasa
const odabraniOglas = ref(null);

// Auth stanje
const token = ref(localStorage.getItem("echotrade_token") || "");
const trenutniKorisnik = ref(
  JSON.parse(localStorage.getItem("echotrade_korisnik") || "null")
);
const otvorenAuthModal = ref(false);
const authNacin = ref("prijava"); // "prijava" | "registracija"
const authSlanje = ref(false);
const authGreska = ref("");
const authForma = ref({
  korisnicko_ime: "",
  lozinka: "",
});

// Modal novog / uređivanog oglasa
const otvorenModal = ref(false);
const spremanje = ref(false);
const uredjivanjeId = ref(null);
const formaOglasa = ref({
  naslov: "",
  opis: "",
  kategorija: "Dom i namještaj",
  tip: "Besplatno",
  stanje: "Korišteno",
  slika_url: "",
  lokacija: "Mostar - Centar",
  kontakt: "",
  status: "Aktivan",
});

// Snackbar obavijest
const obavijest = ref({
  vidljiva: false,
  tekst: "",
  tip: "uspjeh",
});

let tajmerObavijesti = null;

function prikaziObavijest(tekst, tip = "uspjeh") {
  obavijest.value = { vidljiva: true, tekst, tip };

  if (tajmerObavijesti) {
    clearTimeout(tajmerObavijesti);
  }

  tajmerObavijesti = setTimeout(() => {
    obavijest.value.vidljiva = false;
  }, 3000);
}

function authZaglavlja() {
  const zaglavlja = { "Content-Type": "application/json" };
  if (token.value) {
    zaglavlja.Authorization = `Bearer ${token.value}`;
  }
  return zaglavlja;
}

function spremiSesiju(noviToken, korisnikPodaci) {
  token.value = noviToken;
  trenutniKorisnik.value = korisnikPodaci;
  localStorage.setItem("echotrade_token", noviToken);
  localStorage.setItem("echotrade_korisnik", JSON.stringify(korisnikPodaci));
}

function ocistiSesiju() {
  token.value = "";
  trenutniKorisnik.value = null;
  samoMojiOglasi.value = false;
  if (aktivniTab.value === "moje_objave") {
    aktivniTab.value = "dashboard";
  }
  localStorage.removeItem("echotrade_token");
  localStorage.removeItem("echotrade_korisnik");
}

function imaPravoNaOglas(oglas) {
  if (!trenutniKorisnik.value) return false;
  if (trenutniKorisnik.value.uloga === "admin") return true;
  return oglas.korisnik_id === trenutniKorisnik.value.id;
}

function oznaciGreskuSlike(id) {
  neispravneSlike.value[id] = true;
}

function imaValjanuSliku(oglas) {
  return Boolean(oglas && oglas.slika_url && !neispravneSlike.value[oglas.id]);
}

// Automatska slika po kategoriji (kad nema URL-a ili link ne radi)
const slikeKategorija = {
  "Dom i namještaj": { emoji: "🛋️", boje: ["#0f766e", "#134e4a"] },
  "Elektronika":     { emoji: "💻", boje: ["#1d4ed8", "#1e3a8a"] },
  "Knjige i faks":   { emoji: "📚", boje: ["#b45309", "#78350f"] },
  "Odjeća i obuća":  { emoji: "👟", boje: ["#be185d", "#831843"] },
  "Ostalo":          { emoji: "📦", boje: ["#4b5563", "#1f2937"] },
};

function defaultSlika(kategorija) {
  const k = slikeKategorija[kategorija] || slikeKategorija["Ostalo"];
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="600" height="400">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="${k.boje[0]}"/>
          <stop offset="1" stop-color="${k.boje[1]}"/>
        </linearGradient>
      </defs>
      <rect width="600" height="400" fill="url(#g)"/>
      <text x="300" y="190" font-size="130" text-anchor="middle" dominant-baseline="middle">${k.emoji}</text>
      <text x="300" y="335" font-size="30" fill="white" opacity="0.85"
            text-anchor="middle" font-family="sans-serif">${kategorija || "Ostalo"}</text>
    </svg>`;
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
}

function slikaOglasa(oglas) {
  if (!oglas) return defaultSlika("Ostalo");
  const url = (oglas.slika_url || "").trim();
  if (!url || neispravneSlike.value[oglas.id]) {
    return defaultSlika(oglas.kategorija);
  }
  return url;
}

function idiNaDashboard() {
  aktivniTab.value = "dashboard";
  samoMojiOglasi.value = false;
}

async function idiNaKategorije() {
  aktivniTab.value = "dashboard";
  await nextTick();
  sekcijaPretrageRef.value?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  inputPretrageRef.value?.focus();
}

function idiNaMojeObjave() {
  if (!trenutniKorisnik.value) {
    authNacin.value = "prijava";
    authGreska.value = "";
    otvorenAuthModal.value = true;
    prikaziObavijest("Prijavi se za pregled svojih objava.", "greska");
    return;
  }
  aktivniTab.value = "moje_objave";
  samoMojiOglasi.value = true;
}

function idiNaPoruke() {
  aktivniTab.value = "poruke";
  odabraniOglas.value = null;
}

function zapocniPorukuZaOglas(oglas) {
  if (!oglas) return;

  const sugovornik = oglas.autor_ime || "Korisnik";
  const kljucRazgovora = `${sugovornik.toLowerCase()}::${oglas.id}`;

  let razgovor = razgovori.value.find((r) => r.id === kljucRazgovora);
  if (!razgovor) {
    razgovor = {
      id: kljucRazgovora,
      oglasId: oglas.id,
      korisnik: sugovornik,
      oglasNaslov: oglas.naslov,
      lokacija: oglas.lokacija,
      vrijeme: "Novi chat",
      poruke: [],
    };
    razgovori.value.unshift(razgovor);
  }

  odabraniRazgovorId.value = razgovor.id;
  odabraniOglas.value = null;
  aktivniTab.value = "poruke";
  novaPorukaTekst.value = "";
}

function otvoriDetaljeOglasa(oglas) {
  odabraniOglas.value = oglas;
}

async function kopirajKontakt(kontakt) {
  if (!kontakt) return;
  try {
    await navigator.clipboard.writeText(kontakt);
    prikaziObavijest(`Kontakt kopiran: ${kontakt}`, "uspjeh");
  } catch {
    prikaziObavijest(`Kontakt: ${kontakt}`, "uspjeh");
  }
}

const aktivniRazgovor = computed(
  () =>
    razgovori.value.find((r) => r.id === odabraniRazgovorId.value) ||
    razgovori.value[0] ||
    null
);

function odaberiRazgovor(razgovor) {
  odabraniRazgovorId.value = razgovor.id;
}

function posaljiPoruku() {
  const tekst = novaPorukaTekst.value.trim();
  if (!tekst || !aktivniRazgovor.value) return;

  const posiljateljIme = trenutniKorisnik.value?.korisnicko_ime || "Ti";
  const sadaVrijeme = "Upravo sada";

  aktivniRazgovor.value.poruke.push({
    id: Date.now(),
    autor: posiljateljIme,
    jeMoje: true,
    tekst,
    vrijeme: sadaVrijeme,
  });

  aktivniRazgovor.value.vrijeme = sadaVrijeme;
  novaPorukaTekst.value = "";
  prikaziObavijest("Poruka poslana i spremljena.", "uspjeh");
}

// Brze statistike za Dashboard / Hero sekciju
const aktivniOglasiBroj = computed(
  () => oglasi.value.filter((o) => (o.status || "Aktivan") === "Aktivan").length
);

const besplatniOglasiBroj = computed(
  () =>
    oglasi.value.filter(
      (o) => (o.status || "Aktivan") === "Aktivan" && o.tip === "Besplatno"
    ).length
);

const razmjenaOglasiBroj = computed(
  () =>
    oglasi.value.filter(
      (o) => (o.status || "Aktivan") === "Aktivan" && o.tip === "Razmjena"
    ).length
);

const mojiOglasiBroj = computed(() => {
  if (!trenutniKorisnik.value) return 0;
  return oglasi.value.filter((o) => o.korisnik_id === trenutniKorisnik.value.id).length;
});

const aktivniFilteri = computed(() => {
  return (
    pojamPretrage.value.trim() !== "" ||
    odabranaKategorija.value !== "Sve" ||
    odabraniTip.value !== "Svi" ||
    odabraniStatus.value !== "Svi" ||
    odabraniKvart.value !== "Svi" ||
    samoMojiOglasi.value
  );
});

const filtriraniOglasi = computed(() => {
  const upit = pojamPretrage.value.trim().toLowerCase();

  return oglasi.value.filter((oglas) => {
    if (
      samoMojiOglasi.value &&
      (!trenutniKorisnik.value || oglas.korisnik_id !== trenutniKorisnik.value.id)
    ) {
      return false;
    }

    if (
      odabranaKategorija.value !== "Sve" &&
      oglas.kategorija !== odabranaKategorija.value
    ) {
      return false;
    }

    if (odabraniTip.value !== "Svi" && oglas.tip !== odabraniTip.value) {
      return false;
    }

    const trenutniStatus = oglas.status || "Aktivan";
    if (odabraniStatus.value !== "Svi" && trenutniStatus !== odabraniStatus.value) {
      return false;
    }

    if (odabraniKvart.value !== "Svi" && kvartOglasa(oglas) !== odabraniKvart.value) {
      return false;
    }

    if (upit) {
      const stanje = oglas.stanje || "Korišteno";
      const tekst = `${oglas.naslov} ${oglas.opis} ${oglas.lokacija} ${oglas.autor_ime || ""} ${trenutniStatus} ${stanje}`.toLowerCase();
      if (!tekst.includes(upit)) {
        return false;
      }
    }

    return true;
  });
});

function ocistiFiltere() {
  pojamPretrage.value = "";
  odabranaKategorija.value = "Sve";
  odabraniTip.value = "Svi";
  odabraniStatus.value = "Svi";
  odabraniKvart.value = "Svi";
  samoMojiOglasi.value = false;
  if (aktivniTab.value === "moje_objave") {
    aktivniTab.value = "dashboard";
  }
}

function resetirajFormu() {
  uredjivanjeId.value = null;
  formaOglasa.value = {
    naslov: "",
    opis: "",
    kategorija: "Dom i namještaj",
    tip: "Besplatno",
    stanje: "Korišteno",
    slika_url: "",
    lokacija: "Mostar - Centar",
    kontakt: "",
    status: "Aktivan",
  };
}

function otvoriModalNovogOglasa() {
  if (!trenutniKorisnik.value) {
    authNacin.value = "prijava";
    authGreska.value = "";
    otvorenAuthModal.value = true;
    prikaziObavijest("Prijavi se kako bi objavio oglas.", "greska");
    return;
  }
  resetirajFormu();
  otvorenModal.value = true;
}

function otvoriModalUredjivanja(oglas) {
  if (!imaPravoNaOglas(oglas)) {
    prikaziObavijest("Nemaš dozvolu za uređivanje ovog oglasa.", "greska");
    return;
  }
  odabraniOglas.value = null;
  uredjivanjeId.value = oglas.id;
  formaOglasa.value = {
    naslov: oglas.naslov,
    opis: oglas.opis,
    kategorija: oglas.kategorija,
    tip: oglas.tip,
    stanje: oglas.stanje || "Korišteno",
    slika_url: oglas.slika_url || "",
    lokacija: oglas.lokacija,
    kontakt: oglas.kontakt,
    status: oglas.status || "Aktivan",
  };
  otvorenModal.value = true;
}

function otvoriAuth(nacin = "prijava") {
  authNacin.value = nacin;
  authGreska.value = "";
  authForma.value = { korisnicko_ime: "", lozinka: "" };
  otvorenAuthModal.value = true;
}

function zatvoriModale() {
  otvorenModal.value = false;
  otvorenAuthModal.value = false;
  otvorenaPrijavaModal.value = false;
  odabraniOglas.value = null;
  resetirajFormu();
}

function rukujTipkom(e) {
  if (e.key === "Escape") {
    zatvoriModale();
  }
}

async function posaljiAuth() {
  authSlanje.value = true;
  authGreska.value = "";
  const ruta =
    authNacin.value === "prijava"
      ? `${API_BASE}/prijava`
      : `${API_BASE}/registracija`;

  try {
    const odgovor = await fetch(ruta, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(authForma.value),
    });

    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      throw new Error(podaci.detail || "Greška pri autentifikaciji.");
    }

    spremiSesiju(podaci.token, podaci.korisnik);
    otvorenAuthModal.value = false;
    authForma.value = { korisnicko_ime: "", lozinka: "" };

    const poruka =
      authNacin.value === "prijava"
        ? `Dobrodošao, ${podaci.korisnicko_ime}!`
        : `Račun ${podaci.korisnik.korisnicko_ime} je uspješno kreiran!`;
    prikaziObavijest(poruka, "uspjeh");
  } catch (err) {
    authGreska.value = err.message || "Nije uspjela prijava/registracija.";
  } finally {
    authSlanje.value = false;
  }
}

async function odjaviSe() {
  try {
    if (token.value) {
      await fetch(`${API_BASE}/odjava`, {
        method: "POST",
        headers: authZaglavlja(),
      });
    }
  } catch {
    // Lokalnu sesiju čistimo u svakom slučaju
  } finally {
    ocistiSesiju();
    prikaziObavijest("Odjavljen si iz računa.", "uspjeh");
  }
}

async function dohvatiOglase() {
  ucitavanje.value = true;
  greska.value = "";
  try {
    const odgovor = await fetch(API_OGLASI);
    if (!odgovor.ok) {
      throw new Error("Greška pri dohvaćanju oglasa.");
    }
    neispravneSlike.value = {};
    oglasi.value = await odgovor.json();
  } catch (err) {
    greska.value = "Nije moguće dohvatiti oglase. Provjeri radi li backend na portu 8000.";
  } finally {
    ucitavanje.value = false;
  }
}

async function spremiOglas() {
  spremanje.value = true;
  greska.value = "";
  const jeUredjivanje = uredjivanjeId.value !== null;
  const url = jeUredjivanje ? `${API_OGLASI}/${uredjivanjeId.value}` : API_OGLASI;
  const metoda = jeUredjivanje ? "PUT" : "POST";

  try {
    const odgovor = await fetch(url, {
      method: metoda,
      headers: authZaglavlja(),
      body: JSON.stringify(formaOglasa.value),
    });

    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Greška pri spremanju oglasa.");
    }

    delete neispravneSlike.value[podaci.id];

    if (jeUredjivanje) {
      const indeks = oglasi.value.findIndex((o) => o.id === uredjivanjeId.value);
      if (indeks !== -1) {
        oglasi.value[indeks] = podaci;
      }
      prikaziObavijest("Oglas je uspješno ažuriran!", "uspjeh");
    } else {
      oglasi.value.unshift(podaci);
      prikaziObavijest("Oglas je uspješno objavljen!", "uspjeh");
    }

    resetirajFormu();
    otvorenModal.value = false;
  } catch (err) {
    const poruka = err.message || "Oglas nije spremljen. Provjeri sva polja i vezu s backendom.";
    greska.value = poruka;
    prikaziObavijest(poruka, "greska");
  } finally {
    spremanje.value = false;
  }
}

async function obrisiOglas(id) {
  if (!confirm("Jesi li siguran da želiš obrisati ovaj oglas?")) {
    return;
  }

  greska.value = "";
  try {
    const odgovor = await fetch(`${API_OGLASI}/${id}`, {
      method: "DELETE",
      headers: authZaglavlja(),
    });

    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Greška pri brisanju oglasa.");
    }

    oglasi.value = oglasi.value.filter((oglas) => oglas.id !== id);
    if (odabraniOglas.value?.id === id) {
      odabraniOglas.value = null;
    }
    prikaziObavijest("Oglas je uspješno obrisan!", "uspjeh");
  } catch (err) {
    const poruka = err.message || "Oglas nije obrisan.";
    greska.value = poruka;
    prikaziObavijest(poruka, "greska");
  }
}

// ================= KVARTOVI (filter po lokaciji) =================
const ponudeniKvartovi = [
  "Centar",
  "Bijeli Brijeg",
  "Rondo",
  "Zahum",
  "Balinovac",
  "Cim",
  "Ilići",
  "Luka",
  "Zalik",
  "Carina",
  "Brankovac",
  "Donja Mahala",
  "Rudnik",
];

// "Mostar - Bijeli Brijeg" -> "Bijeli Brijeg"
function kvartOglasa(oglas) {
  const lokacija = (oglas?.lokacija || "").trim();
  const kvart = lokacija.replace(/^mostar\s*[-–,:]?\s*/i, "").trim();
  return kvart || "Mostar";
}

// U filteru se nude samo kvartovi koji stvarno postoje u oglasima
const kvartoviZaFilter = computed(() =>
  [...new Set(oglasi.value.map(kvartOglasa))].sort((a, b) => a.localeCompare(b, "bs"))
);

// Ako backend kaže da sesija ne važi, odjavi korisnika i ponudi prijavu
function obradiIstekluSesiju() {
  ocistiSesiju();
  authNacin.value = "prijava";
  authGreska.value = "Sesija je istekla, prijavi se ponovo.";
  otvorenAuthModal.value = true;
}

function formatirajDatum(datum) {
  if (!datum) return "";
  const d = new Date(String(datum).replace(" ", "T") + "Z");
  return isNaN(d) ? datum : d.toLocaleString("bs-BA", { dateStyle: "short", timeStyle: "short" });
}

// ================= OCJENE (1-5 zvjezdica) =================
const ocjeneKorisnika = ref({ prosjek: null, broj: 0, lista: [] });
const odabranaOcjena = ref(0);
const hoverOcjena = ref(0);
const komentarOcjene = ref("");
const slanjeOcjene = ref(false);

function jeMojOglas(oglas) {
  return Boolean(trenutniKorisnik.value && oglas && oglas.korisnik_id === trenutniKorisnik.value.id);
}

async function dohvatiOcjeneKorisnika(oglas) {
  ocjeneKorisnika.value = { prosjek: null, broj: 0, lista: [] };
  if (!oglas?.korisnik_id) return;
  try {
    const odgovor = await fetch(`${API_BASE}/korisnici/${oglas.korisnik_id}/ocjene`);
    if (!odgovor.ok) return;
    ocjeneKorisnika.value = await odgovor.json();
    // Ako sam već ocijenio ovaj oglas, prikaži moju staru ocjenu
    const moja = ocjeneKorisnika.value.lista.find(
      (o) => o.oglas_id === oglas.id && o.ocjenjivac_id === trenutniKorisnik.value?.id
    );
    if (moja) {
      odabranaOcjena.value = moja.ocjena;
      komentarOcjene.value = moja.komentar || "";
    }
  } catch {
    // Ocjene nisu ključne za prikaz oglasa
  }
}

watch(odabraniOglas, (oglas) => {
  odabranaOcjena.value = 0;
  hoverOcjena.value = 0;
  komentarOcjene.value = "";
  if (oglas) dohvatiOcjeneKorisnika(oglas);
});

async function posaljiOcjenu() {
  const oglas = odabraniOglas.value;
  if (!oglas || !odabranaOcjena.value) return;
  slanjeOcjene.value = true;
  try {
    const odgovor = await fetch(`${API_OGLASI}/${oglas.id}/ocjena`, {
      method: "POST",
      headers: authZaglavlja(),
      body: JSON.stringify({ ocjena: odabranaOcjena.value, komentar: komentarOcjene.value }),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Ocjena nije spremljena.");
    }

    // Osvježi prosjek na svim oglasima tog korisnika
    oglasi.value.forEach((o) => {
      if (o.korisnik_id === podaci.korisnik_id) {
        o.autor_prosjek = podaci.autor_prosjek;
        o.autor_broj_ocjena = podaci.autor_broj_ocjena;
      }
    });
    await dohvatiOcjeneKorisnika(oglas);
    prikaziObavijest("Hvala na ocjeni! ⭐", "uspjeh");
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  } finally {
    slanjeOcjene.value = false;
  }
}

// ================= PRIJAVE OGLASA (spam / neprikladno) =================
const razloziPrijave = [
  "Spam",
  "Neprikladan sadržaj",
  "Prevara / sumnjiv oglas",
  "Pogrešna kategorija",
  "Ostalo",
];
const otvorenaPrijavaModal = ref(false);
const formaPrijave = ref({ razlog: "Spam", opis: "" });
const slanjePrijave = ref(false);

const prijave = ref([]);
const ucitavanjePrijava = ref(false);
const prijaveGreska = ref("");

const jeAdmin = computed(() => trenutniKorisnik.value?.uloga === "admin");
const otvorenePrijaveBroj = computed(
  () => prijave.value.filter((p) => p.status === "Otvorena").length
);

function otvoriPrijavuOglasa() {
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se da bi prijavio oglas.", "greska");
    return;
  }
  formaPrijave.value = { razlog: "Spam", opis: "" };
  otvorenaPrijavaModal.value = true;
}

async function posaljiPrijavu() {
  const oglas = odabraniOglas.value;
  if (!oglas) return;
  slanjePrijave.value = true;
  try {
    const odgovor = await fetch(`${API_OGLASI}/${oglas.id}/prijava`, {
      method: "POST",
      headers: authZaglavlja(),
      body: JSON.stringify(formaPrijave.value),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Prijava nije poslana.");
    }
    otvorenaPrijavaModal.value = false;
    prikaziObavijest("Hvala! Admin će pregledati prijavu.", "uspjeh");
    if (jeAdmin.value) dohvatiPrijave();
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  } finally {
    slanjePrijave.value = false;
  }
}

async function dohvatiPrijave() {
  if (!jeAdmin.value) return;
  ucitavanjePrijava.value = true;
  prijaveGreska.value = "";
  try {
    const odgovor = await fetch(`${API_BASE}/prijave`, { headers: authZaglavlja() });
    const podaci = await odgovor.json().catch(() => []);
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Prijave nije moguće dohvatiti.");
    }
    prijave.value = podaci;
  } catch (err) {
    prijaveGreska.value = err.message;
  } finally {
    ucitavanjePrijava.value = false;
  }
}

async function promijeniStatusPrijave(prijava, status) {
  try {
    const odgovor = await fetch(`${API_BASE}/prijave/${prijava.id}`, {
      method: "PUT",
      headers: authZaglavlja(),
      body: JSON.stringify({ status }),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Status prijave nije promijenjen.");
    }
    prijava.status = status;
    prikaziObavijest(`Prijava označena: ${status}`, "uspjeh");
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  }
}

async function obrisiPrijavljeniOglas(prijava) {
  await obrisiOglas(prijava.oglas_id);
  await dohvatiPrijave();
}

function otvoriOglasIzPrijave(prijava) {
  const oglas = oglasi.value.find((o) => o.id === prijava.oglas_id);
  if (oglas) {
    odabraniOglas.value = oglas;
  } else {
    prikaziObavijest("Taj oglas više ne postoji.", "greska");
  }
}

function idiNaPrijave() {
  aktivniTab.value = "prijave";
  samoMojiOglasi.value = false;
  dohvatiPrijave();
}

watch(
  trenutniKorisnik,
  () => {
    if (jeAdmin.value) {
      dohvatiPrijave();
    } else {
      prijave.value = [];
      if (aktivniTab.value === "prijave") aktivniTab.value = "dashboard";
    }
  },
  { immediate: true }
);

const naslovModalaAuth = computed(() =>
  authNacin.value === "prijava" ? "Prijava u EchoTrade" : "Registracija korisnika"
);

onMounted(() => {
  dohvatiOglase();
  window.addEventListener("keydown", rukujTipkom);
});

onUnmounted(() => {
  window.removeEventListener("keydown", rukujTipkom);
  if (tajmerObavijesti) {
    clearTimeout(tajmerObavijesti);
  }
});
</script>

<template>
  <div class="min-h-screen bg-slate-950 text-slate-100">
    <!-- Glavna navigacijska traka -->
    <header class="sticky top-0 z-30 border-b border-slate-800/90 bg-slate-950/90 backdrop-blur-md">
      <div class="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
        <!-- Logo -->
        <button
          type="button"
          @click="idiNaDashboard"
          class="flex items-center gap-2.5 text-left cursor-pointer group"
        >
          <div class="w-9 h-9 rounded-xl bg-emerald-500/15 border border-emerald-500/35 flex items-center justify-center text-emerald-400 font-bold text-base group-hover:bg-emerald-500/20 transition">
            ⇄
          </div>
          <div>
            <span class="text-lg sm:text-xl font-bold tracking-tight text-white">
              Echo<span class="text-emerald-400">Trade</span>
            </span>
          </div>
        </button>

        <!-- Središnji izbornik (bez Post Item) -->
        <nav class="flex items-center gap-1 sm:gap-2 overflow-x-auto">
          <button
            type="button"
            @click="idiNaDashboard"
            class="px-3 py-2 text-xs sm:text-sm font-medium border-b-2 transition whitespace-nowrap cursor-pointer"
            :class="
              aktivniTab === 'dashboard'
                ? 'border-emerald-400 text-white'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            "
          >
            Dashboard
          </button>

          <button
            type="button"
            @click="idiNaKategorije"
            class="px-3 py-2 text-xs sm:text-sm font-medium border-b-2 border-transparent text-slate-400 hover:text-slate-200 transition whitespace-nowrap cursor-pointer"
          >
            Kategorije
          </button>

          <button
            type="button"
            @click="idiNaMojeObjave"
            class="px-3 py-2 text-xs sm:text-sm font-medium border-b-2 transition whitespace-nowrap cursor-pointer inline-flex items-center gap-1.5"
            :class="
              aktivniTab === 'moje_objave'
                ? 'border-emerald-400 text-white'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            "
          >
            <span>Moje objave</span>
            <span
              v-if="trenutniKorisnik"
              class="px-1.5 py-0.2 rounded-full text-[11px] bg-slate-800 text-slate-300"
            >
              {{ mojiOglasiBroj }}
            </span>
          </button>

          <button
            type="button"
            @click="idiNaPoruke()"
            class="px-3 py-2 text-xs sm:text-sm font-medium border-b-2 transition whitespace-nowrap cursor-pointer inline-flex items-center gap-1.5"
            :class="
              aktivniTab === 'poruke'
                ? 'border-emerald-400 text-white'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            "
          >
            <span>Poruke</span>
            <span
              v-if="razgovori.length > 0"
              class="px-1.5 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500 text-slate-950"
            >
              {{ razgovori.length }}
            </span>
          </button>
          <button
            v-if="jeAdmin"
            type="button"
            @click="idiNaPrijave"
            class="px-3 py-2 text-xs sm:text-sm font-medium border-b-2 transition whitespace-nowrap cursor-pointer inline-flex items-center gap-1.5"
            :class="
              aktivniTab === 'prijave'
                ? 'border-emerald-400 text-white'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            "
          >
            <span>🚩 Prijave</span>
            <span
              v-if="otvorenePrijaveBroj > 0"
              class="px-1.5 py-0.5 rounded-full text-[10px] font-semibold bg-red-500 text-white"
            >
              {{ otvorenePrijaveBroj }}
            </span>
          </button>
        </nav>

        <!-- Desna strana: korisnik, zvono i objava -->
        <div class="flex items-center gap-2 sm:gap-2.5">
          <button
            type="button"
            @click="idiNaPoruke()"
            title="Poruke"
            class="relative w-9 h-9 rounded-full bg-slate-900 hover:bg-slate-800 border border-slate-800 flex items-center justify-center text-slate-300 text-sm transition cursor-pointer"
          >
            <span>🔔</span>
          </button>

          <template v-if="trenutniKorisnik">
            <div class="hidden md:flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-full text-xs">
              <span class="w-5 h-5 rounded-full bg-slate-700 text-slate-200 flex items-center justify-center text-[11px] font-bold">
                {{ trenutniKorisnik.korisnicko_ime.charAt(0).toUpperCase() }}
              </span>
              <span class="font-semibold text-white">{{ trenutniKorisnik.korisnicko_ime }}</span>
            </div>

            <button
              type="button"
              @click="odjaviSe"
              class="bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium px-3 py-2 rounded-lg transition cursor-pointer"
            >
              Odjava
            </button>
          </template>

          <template v-else>
            <button
              type="button"
              @click="otvoriAuth('prijava')"
              class="bg-slate-800 hover:bg-slate-700 text-slate-100 text-xs font-medium px-3 py-2 rounded-lg transition cursor-pointer"
            >
              Prijava
            </button>
          </template>

          <button
            type="button"
            @click="otvoriModalNovogOglasa"
            class="bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs sm:text-sm font-semibold px-3.5 py-2 rounded-lg transition cursor-pointer"
          >
            + Objavi
          </button>
        </div>
      </div>
    </header>

    <main class="max-w-6xl mx-auto px-4 sm:px-6 py-6">
      <!-- PRIKAZ PORUKA -->
      <section v-if="aktivniTab === 'poruke'" class="space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="text-2xl font-bold text-white">Poruke</h2>
            <p class="text-sm text-slate-400">Razgovori otvoreni preko gumba Poruka na oglasima</p>
          </div>
          <button
            type="button"
            @click="idiNaDashboard"
            class="px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
          >
            ← Natrag na oglase
          </button>
        </div>

        <div
          v-if="razgovori.length === 0"
          class="bg-slate-900 border border-slate-800 rounded-2xl p-8 text-center space-y-3"
        >
          <p class="text-base font-semibold text-white">Još nema započetih poruka</p>
          <p class="text-sm text-slate-400 max-w-md mx-auto">
            Odi na oglase, klikni na željeni oglas i pritisni gumb <strong>Poruka</strong> da započneš razgovor.
          </p>
          <button
            type="button"
            @click="idiNaDashboard"
            class="mt-2 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-sm font-semibold transition cursor-pointer"
          >
            Pregledaj oglase
          </button>
        </div>

        <div v-else class="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <!-- Popis otvorenih razgovora -->
          <div class="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-xl p-3 space-y-2">
            <button
              v-for="r in razgovori"
              :key="r.id"
              type="button"
              @click="odaberiRazgovor(r)"
              class="w-full text-left p-3 rounded-lg border transition cursor-pointer"
              :class="
                aktivniRazgovor?.id === r.id
                  ? 'bg-slate-800 border-emerald-500/40'
                  : 'bg-slate-950/50 border-slate-800/80 hover:bg-slate-800/50'
              "
            >
              <div class="flex items-center justify-between gap-2 mb-1">
                <span class="text-sm font-semibold text-white">{{ r.korisnik }}</span>
                <span class="text-[11px] text-slate-400">{{ r.vrijeme }}</span>
              </div>
              <div class="text-xs text-emerald-300/90 mb-1 truncate">Oglas: {{ r.oglasNaslov }}</div>
              <p class="text-xs text-slate-400 truncate">
                {{ r.poruke[r.poruke.length - 1]?.tekst || "Nema poslanih poruka — napiši prvu poruku." }}
              </p>
            </button>
          </div>

          <!-- Aktivni chat -->
          <div class="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-xl p-5 flex flex-col justify-between gap-4">
            <div v-if="aktivniRazgovor" class="space-y-4">
              <div class="flex items-center justify-between gap-2 pb-3 border-b border-slate-800">
                <div>
                  <h3 class="text-base font-bold text-white">{{ aktivniRazgovor.korisnik }}</h3>
                  <p class="text-xs text-emerald-300">
                    Oglas: {{ aktivniRazgovor.oglasNaslov }} • {{ aktivniRazgovor.lokacija }}
                  </p>
                </div>
                <span class="text-xs text-slate-400">{{ aktivniRazgovor.vrijeme }}</span>
              </div>

              <div
                v-if="aktivniRazgovor.poruke.length === 0"
                class="rounded-xl bg-slate-950/60 border border-slate-800/80 p-4 text-xs text-slate-400"
              >
                Nema poruka u ovom razgovoru. Upiši poruku ispod i klikni <strong>Pošalji</strong>.
              </div>

              <div v-else class="space-y-2.5 max-h-80 overflow-y-auto pr-1">
                <div
                  v-for="m in aktivniRazgovor.poruke"
                  :key="m.id"
                  class="rounded-xl border p-3.5 text-sm leading-relaxed bg-emerald-500/10 border-emerald-500/25 ml-6 text-slate-100"
                >
                  <div class="flex items-center justify-between gap-2 text-[11px] text-slate-400 mb-1">
                    <span class="font-semibold text-emerald-300">{{ m.autor }}</span>
                    <span>{{ m.vrijeme }}</span>
                  </div>
                  <p>{{ m.tekst }}</p>
                </div>
              </div>
            </div>

            <form @submit.prevent="posaljiPoruku" class="flex gap-2 pt-3 border-t border-slate-800">
              <input
                v-model="novaPorukaTekst"
                type="text"
                required
                placeholder="Napiši poruku..."
                class="flex-1 rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white placeholder-slate-400"
              />
              <button
                type="submit"
                class="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-sm font-semibold transition cursor-pointer"
              >
                Pošalji
              </button>
            </form>
          </div>
        </div>
      </section>

      <!-- ADMIN: PRIJAVLJENI OGLASI -->
      <section v-else-if="aktivniTab === 'prijave'" class="space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="text-2xl font-bold text-white">Prijave oglasa</h2>
            <p class="text-sm text-slate-400">Oglasi koje su korisnici prijavili kao spam ili neprikladne</p>
          </div>
          <button
            type="button"
            @click="dohvatiPrijave"
            class="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
          >
            Osvježi
          </button>
        </div>

        <div
          v-if="prijaveGreska"
          class="rounded-lg bg-red-950/60 border border-red-700 px-4 py-3 text-sm text-red-200"
        >
          {{ prijaveGreska }}
        </div>
        <div v-else-if="ucitavanjePrijava" class="text-sm text-slate-400">Učitavanje prijava...</div>
        <div
          v-else-if="prijave.length === 0"
          class="rounded-xl border border-slate-800 bg-slate-900/70 p-8 text-center text-sm text-slate-400"
        >
          Nema prijavljenih oglasa. 🎉
        </div>

        <div v-else class="space-y-3">
          <article
            v-for="p in prijave"
            :key="p.id"
            class="rounded-xl border bg-slate-900 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
            :class="p.status === 'Otvorena' ? 'border-red-500/40' : 'border-slate-800 opacity-70'"
          >
            <div class="space-y-1.5 text-sm min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span
                  class="text-xs px-2 py-0.5 rounded-full font-medium"
                  :class="
                    p.status === 'Otvorena'
                      ? 'bg-red-500/15 text-red-300'
                      : p.status === 'Riješeno'
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : 'bg-slate-700/60 text-slate-300'
                  "
                >
                  {{ p.status }}
                </span>
                <span class="text-xs px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300">{{ p.razlog }}</span>
              </div>
              <button
                type="button"
                @click="otvoriOglasIzPrijave(p)"
                class="block font-semibold text-white hover:text-emerald-300 cursor-pointer text-left"
              >
                {{ p.oglas_naslov || "(oglas je obrisan)" }}
                <span v-if="p.oglas_autor" class="text-xs font-normal text-slate-400">· objavio {{ p.oglas_autor }}</span>
              </button>
              <p v-if="p.opis" class="text-slate-300 text-xs">„{{ p.opis }}“</p>
              <p class="text-[11px] text-slate-500">
                Prijavio: {{ p.prijavio_ime || "Korisnik" }} · {{ formatirajDatum(p.datum) }}
              </p>
            </div>

            <div v-if="p.status === 'Otvorena'" class="flex items-center gap-2 shrink-0 text-xs">
              <button
                type="button"
                @click="promijeniStatusPrijave(p, 'Riješeno')"
                class="px-3 py-1.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/30 text-emerald-300 font-medium cursor-pointer"
              >
                ✓ Riješeno
              </button>
              <button
                type="button"
                @click="promijeniStatusPrijave(p, 'Odbačeno')"
                class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-medium cursor-pointer"
              >
                Odbaci
              </button>
              <button
                v-if="p.oglas_naslov"
                type="button"
                @click="obrisiPrijavljeniOglas(p)"
                class="px-3 py-1.5 rounded-lg bg-red-500/15 hover:bg-red-500/25 border border-red-500/30 text-red-300 font-medium cursor-pointer"
              >
                Obriši oglas
              </button>
            </div>
          </article>
        </div>
      </section>

      <!-- DASHBOARD / MOJE OBJAVE PRIKAZ -->
      <template v-else>
        <!-- Hero sekcija i brze kategorije -->
        <section class="relative overflow-hidden rounded-2xl border border-slate-800 bg-gradient-to-br from-emerald-500/10 via-slate-900 to-slate-900 p-5 sm:p-6 mb-6">
          <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
            <div class="max-w-xl">
              <span class="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 px-2.5 py-1 rounded-full mb-3">
                {{ aktivniTab === "moje_objave" ? "Moje objave" : "Dashboard • Mostar" }}
              </span>
              <h2 class="text-2xl sm:text-3xl font-bold tracking-tight text-white mb-2">
                {{
                  aktivniTab === "moje_objave"
                    ? "Tvoji objavljeni oglasi"
                    : "Pokloni višak ili zamijeni ono što ti treba"
                }}
              </h2>
              <p class="text-sm text-slate-300 leading-relaxed">
                {{
                  aktivniTab === "moje_objave"
                    ? "Uredi status, promijeni podatke ili ukloni oglase koje si objavio."
                    : "Pronađi knjige za faks, opremu, namještaj ili sitnice u svom kvartu — brzo, jednostavno i bez posrednika."
                }}
              </p>
            </div>

            <!-- Brze statistike -->
            <div class="grid grid-cols-3 gap-2.5 sm:gap-3 shrink-0">
              <div class="rounded-xl bg-slate-950/70 border border-slate-800/90 px-3.5 py-3 text-center">
                <div class="text-lg sm:text-xl font-bold text-white">{{ aktivniOglasiBroj }}</div>
                <div class="text-[11px] text-slate-400">Aktivnih</div>
              </div>
              <div class="rounded-xl bg-slate-950/70 border border-slate-800/90 px-3.5 py-3 text-center">
                <div class="text-lg sm:text-xl font-bold text-emerald-400">{{ besplatniOglasiBroj }}</div>
                <div class="text-[11px] text-slate-400">Besplatno</div>
              </div>
              <div class="rounded-xl bg-slate-950/70 border border-slate-800/90 px-3.5 py-3 text-center">
                <div class="text-lg sm:text-xl font-bold text-sky-400">{{ razmjenaOglasiBroj }}</div>
                <div class="text-[11px] text-slate-400">Razmjena</div>
              </div>
            </div>
          </div>

          <!-- Brzi čipovi kategorija -->
          <div class="mt-5 pt-4 border-t border-slate-800/80 flex items-center gap-2 overflow-x-auto pb-1">
            <button
              type="button"
              @click="odabranaKategorija = 'Sve'"
              class="px-3 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition cursor-pointer"
              :class="
                odabranaKategorija === 'Sve'
                  ? 'bg-emerald-500 text-slate-950 font-semibold'
                  : 'bg-slate-800/80 text-slate-300 hover:bg-slate-800 border border-slate-700/70'
              "
            >
              Sve
            </button>
            <button
              v-for="kat in kategorije"
              :key="kat"
              type="button"
              @click="odabranaKategorija = kat"
              class="px-3 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition cursor-pointer"
              :class="
                odabranaKategorija === kat
                  ? 'bg-emerald-500 text-slate-950 font-semibold'
                  : 'bg-slate-800/80 text-slate-300 hover:bg-slate-800 border border-slate-700/70'
              "
            >
              {{ kat }}
            </button>
          </div>
        </section>

        <!-- Traka za pretragu i filtere -->
        <section
          ref="sekcijaPretrageRef"
          class="bg-slate-900/70 border border-slate-800 rounded-xl p-4 mb-6"
        >
          <div class="grid grid-cols-1 md:grid-cols-12 gap-3 items-center">
            <div class="md:col-span-3">
              <input
                ref="inputPretrageRef"
                v-model="pojamPretrage"
                type="text"
                placeholder="Pretraži predmete u Mostaru..."
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white placeholder-slate-400"
              />
            </div>

            <div class="md:col-span-3">
              <select
                v-model="odabranaKategorija"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option value="Sve">Sve kategorije</option>
                <option v-for="kat in kategorije" :key="kat" :value="kat">{{ kat }}</option>
              </select>
            </div>

            <div class="md:col-span-2">
              <select
                v-model="odabraniTip"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option value="Svi">Svi tipovi</option>
                <option value="Besplatno">Besplatno</option>
                <option value="Razmjena">Razmjena</option>
              </select>
            </div>

            <div class="md:col-span-2">
              <select
                v-model="odabraniStatus"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option value="Svi">Svi statusi</option>
                <option value="Aktivan">Aktivan</option>
                <option value="Završeno">Završeno</option>
              </select>
            </div>

            <div class="md:col-span-2">
              <select
                v-model="odabraniKvart"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option value="Svi">Svi kvartovi</option>
                <option v-for="kvart in kvartoviZaFilter" :key="kvart" :value="kvart">{{ kvart }}</option>
              </select>
            </div>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-3 mt-3 pt-3 border-t border-slate-800/80 text-xs">
            <div class="flex flex-wrap items-center gap-4">
              <span class="text-slate-400">
                Prikazano <strong class="text-slate-200">{{ filtriraniOglasi.length }}</strong> od
                <strong class="text-slate-200">{{ oglasi.length }}</strong> oglasa
              </span>

              <label
                v-if="trenutniKorisnik"
                class="inline-flex items-center gap-2 text-slate-300 cursor-pointer select-none"
              >
                <input
                  v-model="samoMojiOglasi"
                  type="checkbox"
                  class="rounded border-slate-600 bg-slate-800 text-emerald-500 cursor-pointer"
                />
                <span>Samo moji oglasi</span>
              </label>
            </div>

            <button
              v-if="aktivniFilteri"
              @click="ocistiFiltere"
              class="text-emerald-400 hover:text-emerald-300 font-medium cursor-pointer"
            >
              Očisti filtere
            </button>
          </div>
        </section>

        <!-- Poruka o grešci -->
        <div
          v-if="greska"
          class="mb-4 rounded-lg bg-red-950/60 border border-red-700 px-4 py-3 text-sm text-red-200"
        >
          {{ greska }}
        </div>

        <!-- Stanje učitavanja ili popis oglasa -->
        <div v-if="ucitavanje" class="text-slate-400">Učitavanje oglasa...</div>

        <div v-else-if="oglasi.length === 0" class="text-slate-400">
          Trenutno nema objavljenih oglasa. Klikni na <strong>+ Objavi</strong> i dodaj prvi!
        </div>

        <div v-else-if="filtriraniOglasi.length === 0" class="text-slate-400">
          Nema oglasa koji odgovaraju odabranim filterima.
          <button
            @click="ocistiFiltere"
            class="text-emerald-400 hover:underline ml-1 cursor-pointer"
          >
            Prikaži sve oglase
          </button>
        </div>

        <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <article
            v-for="oglas in filtriraniOglasi"
            :key="oglas.id"
            @click="otvoriDetaljeOglasa(oglas)"
            class="group bg-slate-900 hover:bg-slate-900/95 border border-slate-800 hover:border-slate-700 rounded-xl p-4 flex flex-col justify-between gap-3 transition cursor-pointer"
          >
            <div>
              <img
                :src="slikaOglasa(oglas)"
                :alt="oglas.naslov"
                @error="oznaciGreskuSlike(oglas.id)"
                class="w-full h-40 object-cover rounded-lg mb-3 bg-slate-800"
              />

              <div class="flex items-center justify-between gap-2 mb-2">
                <div class="flex items-center gap-1.5 flex-wrap">
                  <span class="text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 font-medium">
                    {{ oglas.tip }}
                  </span>
                  <span
                    class="text-xs px-2 py-0.5 rounded-full font-medium"
                    :class="
                      (oglas.status || 'Aktivan') === 'Završeno'
                        ? 'bg-slate-700/70 text-slate-300'
                        : 'bg-sky-500/15 text-sky-300'
                    "
                  >
                    {{ oglas.status || "Aktivan" }}
                  </span>
                </div>
                <span class="text-xs text-slate-400">{{ oglas.kategorija }}</span>
              </div>

              <h2 class="text-lg font-semibold text-white group-hover:text-emerald-300 transition mb-1">
                {{ oglas.naslov }}
              </h2>
              <p class="text-sm text-slate-300 mb-2 line-clamp-2">{{ oglas.opis }}</p>

              <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span class="text-emerald-400/90">
                  Objavio: <strong class="font-medium">{{ oglas.autor_ime || "Korisnik" }}</strong>
                  <span v-if="oglas.autor_broj_ocjena > 0" class="text-amber-300 ml-1" title="Prosječna ocjena korisnika">
                    ⭐ {{ oglas.autor_prosjek }} ({{ oglas.autor_broj_ocjena }})
                  </span>
                </span>
                <span class="text-slate-400">
                  Stanje: <strong class="text-slate-200 font-medium">{{ oglas.stanje || "Korišteno" }}</strong>
                </span>
              </div>
            </div>

            <div class="border-t border-slate-800 pt-3 text-xs text-slate-400 flex items-center justify-between gap-2">
              <span class="truncate">{{ oglas.lokacija }}</span>
              <div class="flex items-center gap-2.5 shrink-0">
                <button
                  type="button"
                  @click.stop="zapocniPorukuZaOglas(oglas)"
                  class="px-2.5 py-1 rounded-md bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/30 text-emerald-300 font-medium transition cursor-pointer"
                >
                  Poruka
                </button>
                <template v-if="imaPravoNaOglas(oglas)">
                  <button
                    type="button"
                    @click.stop="otvoriModalUredjivanja(oglas)"
                    class="text-amber-300 hover:text-amber-200 font-medium cursor-pointer"
                  >
                    Uredi
                  </button>
                  <button
                    type="button"
                    @click.stop="obrisiOglas(oglas.id)"
                    class="text-red-400 hover:text-red-300 font-medium cursor-pointer"
                  >
                    Obriši
                  </button>
                </template>
              </div>
            </div>
          </article>
        </div>
      </template>
    </main>

    <!-- Modal za detaljni pregled oglasa -->
    <div
      v-if="odabraniOglas"
      @click.self="zatvoriModale"
      class="fixed inset-0 bg-black/75 flex items-center justify-center p-4 z-50"
    >
      <div class="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-2xl p-5 sm:p-6 max-h-[90vh] overflow-y-auto">
        <div class="flex items-start justify-between gap-4 mb-4">
          <div>
            <div class="flex items-center gap-2 flex-wrap mb-2">
              <span class="text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 font-medium">
                {{ odabraniOglas.tip }}
              </span>
              <span
                class="text-xs px-2.5 py-1 rounded-full font-medium"
                :class="
                  (odabraniOglas.status || 'Aktivan') === 'Završeno'
                    ? 'bg-slate-700/70 text-slate-300'
                    : 'bg-sky-500/15 text-sky-300'
                "
              >
                {{ odabraniOglas.status || "Aktivan" }}
              </span>
              <span class="text-xs px-2.5 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
                {{ odabraniOglas.kategorija }}
              </span>
            </div>
            <h2 class="text-2xl font-bold text-white">{{ odabraniOglas.naslov }}</h2>
          </div>

          <button
            type="button"
            @click="zatvoriModale"
            aria-label="Zatvori detalje"
            class="w-8 h-8 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 flex items-center justify-center text-sm cursor-pointer shrink-0"
          >
            ✕
          </button>
        </div>

        <img
          :src="slikaOglasa(odabraniOglas)"
          :alt="odabraniOglas.naslov"
          @error="oznaciGreskuSlike(odabraniOglas.id)"
          class="w-full h-64 sm:h-72 object-cover rounded-xl mb-4 bg-slate-800 border border-slate-800"
        />

        <p class="text-sm sm:text-base text-slate-200 whitespace-pre-line leading-relaxed mb-5">
          {{ odabraniOglas.opis }}
        </p>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 rounded-xl bg-slate-950/60 border border-slate-800 p-3.5 mb-5 text-xs">
          <div>
            <div class="text-slate-400 mb-0.5">Objavio</div>
            <div class="text-slate-100 font-semibold">{{ odabraniOglas.autor_ime || "Korisnik" }}</div>
          </div>
          <div>
            <div class="text-slate-400 mb-0.5">Stanje predmeta</div>
            <div class="text-slate-100 font-semibold">{{ odabraniOglas.stanje || "Korišteno" }}</div>
          </div>
          <div>
            <div class="text-slate-400 mb-0.5">Lokacija</div>
            <div class="text-slate-100 font-semibold">{{ odabraniOglas.lokacija }}</div>
          </div>
        </div>

        <!-- Ocjene korisnika + prijava oglasa -->
        <div class="rounded-xl bg-slate-950/60 border border-slate-800 p-3.5 mb-5 text-xs space-y-3">
          <div class="flex items-start justify-between gap-2 flex-wrap">
            <div>
              <div class="text-slate-400 mb-0.5">Ocjena korisnika {{ odabraniOglas.autor_ime || "Korisnik" }}</div>
              <div v-if="ocjeneKorisnika.broj > 0" class="text-amber-300 font-semibold text-sm">
                ⭐ {{ ocjeneKorisnika.prosjek }} / 5
                <span class="text-slate-400 font-normal">({{ ocjeneKorisnika.broj }} ocjena)</span>
              </div>
              <div v-else class="text-slate-500">Još nema ocjena</div>
            </div>
            <button
              v-if="!jeMojOglas(odabraniOglas)"
              type="button"
              @click="otvoriPrijavuOglasa"
              class="text-red-300 hover:text-red-200 font-medium cursor-pointer"
            >
              🚩 Prijavi oglas
            </button>
          </div>

          <div v-if="ocjeneKorisnika.lista.length" class="space-y-1.5 max-h-32 overflow-y-auto">
            <div v-for="o in ocjeneKorisnika.lista" :key="o.id" class="text-slate-300">
              <span class="text-amber-300">{{ "★".repeat(o.ocjena) }}</span><span class="text-slate-600">{{ "★".repeat(5 - o.ocjena) }}</span>
              <strong class="ml-1 text-slate-200">{{ o.ocjenjivac_ime || "Korisnik" }}</strong>
              <span v-if="o.komentar" class="text-slate-400"> — {{ o.komentar }}</span>
            </div>
          </div>

          <template v-if="!jeMojOglas(odabraniOglas)">
            <div
              v-if="(odabraniOglas.status || 'Aktivan') !== 'Završeno'"
              class="text-slate-500 border-t border-slate-800 pt-3"
            >
              Ocjenjivanje je moguće nakon razmjene, kad vlasnik označi oglas kao
              <strong class="text-slate-300">Završeno</strong>.
            </div>
            <div v-else-if="!trenutniKorisnik" class="text-slate-400 border-t border-slate-800 pt-3">
              <button
                type="button"
                @click="otvoriAuth('prijava')"
                class="text-emerald-400 hover:text-emerald-300 font-medium cursor-pointer"
              >
                Prijavi se
              </button>
              da ocijeniš ovog korisnika.
            </div>
            <div v-else class="border-t border-slate-800 pt-3 space-y-2">
              <div class="text-slate-400">Kako je prošla razmjena? Ocijeni korisnika:</div>
              <div class="flex items-center gap-1" @mouseleave="hoverOcjena = 0">
                <button
                  v-for="n in 5"
                  :key="n"
                  type="button"
                  @click="odabranaOcjena = n"
                  @mouseenter="hoverOcjena = n"
                  class="text-2xl leading-none cursor-pointer transition"
                  :class="n <= (hoverOcjena || odabranaOcjena) ? 'text-amber-400' : 'text-slate-600'"
                >
                  ★
                </button>
              </div>
              <div class="flex gap-2">
                <input
                  v-model="komentarOcjene"
                  maxlength="300"
                  type="text"
                  placeholder="Kratak komentar (opcionalno)"
                  class="flex-1 rounded-lg bg-slate-800 border border-slate-700 px-3 py-1.5 text-xs text-white placeholder-slate-500"
                />
                <button
                  type="button"
                  :disabled="!odabranaOcjena || slanjeOcjene"
                  @click="posaljiOcjenu"
                  class="px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 disabled:opacity-40 disabled:cursor-not-allowed text-slate-950 font-semibold cursor-pointer"
                >
                  {{ slanjeOcjene ? "Slanje..." : "Ocijeni" }}
                </button>
              </div>
            </div>
          </template>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-800">
          <div class="flex items-center gap-2.5 flex-wrap">
            <div>
              <div class="text-[11px] text-slate-400">Kontakt</div>
              <div class="text-sm font-semibold text-emerald-300">{{ odabraniOglas.kontakt }}</div>
            </div>
            <button
              type="button"
              @click="kopirajKontakt(odabraniOglas.kontakt)"
              class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
            >
              Kopiraj
            </button>
            <button
              type="button"
              @click="zapocniPorukuZaOglas(odabraniOglas)"
              class="px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-semibold transition cursor-pointer"
            >
              Poruka
            </button>
          </div>

          <div class="flex items-center gap-2">
            <template v-if="imaPravoNaOglas(odabraniOglas)">
              <button
                type="button"
                @click="otvoriModalUredjivanja(odabraniOglas)"
                class="px-3.5 py-2 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/30 text-amber-300 text-xs sm:text-sm font-medium transition cursor-pointer"
              >
                Uredi
              </button>
              <button
                type="button"
                @click="obrisiOglas(odabraniOglas.id)"
                class="px-3.5 py-2 rounded-lg bg-red-500/15 hover:bg-red-500/25 border border-red-500/30 text-red-300 text-xs sm:text-sm font-medium transition cursor-pointer"
              >
                Obriši
              </button>
            </template>

            <button
              type="button"
              @click="zatvoriModale"
              class="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs sm:text-sm font-medium text-slate-200 transition cursor-pointer"
            >
              Zatvori
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal za prijavu i registraciju -->
    <div
      v-if="otvorenAuthModal"
      @click.self="zatvoriModale"
      class="fixed inset-0 bg-black/70 flex items-center justify-center p-4 z-50"
    >
      <div class="bg-slate-900 border border-slate-700 rounded-xl w-full max-w-md p-6">
        <div class="flex gap-2 mb-4 bg-slate-800 p-1 rounded-lg">
          <button
            type="button"
            @click="authNacin = 'prijava'; authGreska = ''"
            class="flex-1 py-1.5 text-xs font-semibold rounded-md cursor-pointer"
            :class="authNacin === 'prijava' ? 'bg-emerald-500 text-slate-950' : 'text-slate-300'"
          >
            Prijava
          </button>
          <button
            type="button"
            @click="authNacin = 'registracija'; authGreska = ''"
            class="flex-1 py-1.5 text-xs font-semibold rounded-md cursor-pointer"
            :class="authNacin === 'registracija' ? 'bg-emerald-500 text-slate-950' : 'text-slate-300'"
          >
            Registracija
          </button>
        </div>

        <h2 class="text-xl font-bold text-white mb-3">{{ naslovModalaAuth }}</h2>

        <p class="text-[11px] text-slate-400 bg-slate-800/70 border border-slate-700/80 rounded-lg p-2.5 mb-3">
          Test računi: <strong class="text-slate-200">admin</strong> / <strong class="text-slate-200">admin123</strong> (admin) ili <strong class="text-slate-200">Korisnik123</strong> / <strong class="text-slate-200">lozinka123</strong> (korisnik)
        </p>

        <div
          v-if="authGreska"
          class="mb-3 rounded-lg bg-red-950/70 border border-red-700 px-3 py-2 text-xs text-red-200"
        >
          {{ authGreska }}
        </div>

        <form @submit.prevent="posaljiAuth" class="space-y-3">
          <div>
            <label class="block text-xs text-slate-400 mb-1">Korisničko ime</label>
            <input
              v-model="authForma.korisnicko_ime"
              type="text"
              required
              placeholder="npr. Korisnik123"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label class="block text-xs text-slate-400 mb-1">Lozinka</label>
            <input
              v-model="authForma.lozinka"
              type="password"
              required
              placeholder="••••••••"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
          </div>

          <div class="flex justify-end gap-2 pt-3">
            <button
              type="button"
              @click="zatvoriModale"
              class="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm text-slate-300 cursor-pointer"
            >
              Odustani
            </button>
            <button
              type="submit"
              :disabled="authSlanje"
              class="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-semibold text-sm cursor-pointer disabled:opacity-50"
            >
              {{ authSlanje ? "Slanje..." : authNacin === "prijava" ? "Prijavi se" : "Registriraj se" }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- Modal za objavu ili uređivanje oglasa -->
    <div
      v-if="otvorenModal"
      @click.self="zatvoriModale"
      class="fixed inset-0 bg-black/70 flex items-center justify-center p-4 z-50"
    >
      <div class="bg-slate-900 border border-slate-700 rounded-xl w-full max-w-md p-6 max-h-[90vh] overflow-y-auto">
        <h2 class="text-xl font-bold text-white mb-4">
          {{ uredjivanjeId !== null ? "Uredi oglas" : "Novi oglas" }}
        </h2>

        <form @submit.prevent="spremiOglas" class="space-y-3">
          <div>
            <label class="block text-xs text-slate-400 mb-1">Naslov</label>
            <input
              v-model="formaOglasa.naslov"
              type="text"
              required
              placeholder="npr. Stolna lampa"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label class="block text-xs text-slate-400 mb-1">Opis</label>
            <textarea
              v-model="formaOglasa.opis"
              required
              rows="3"
              placeholder="Kratak opis predmeta i što tražiš u razmjeni..."
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            ></textarea>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label class="block text-xs text-slate-400 mb-1">Kategorija</label>
              <select
                v-model="formaOglasa.kategorija"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option v-for="kat in kategorije" :key="kat" :value="kat">{{ kat }}</option>
              </select>
            </div>

            <div>
              <label class="block text-xs text-slate-400 mb-1">Tip</label>
              <select
                v-model="formaOglasa.tip"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option>Besplatno</option>
                <option>Razmjena</option>
              </select>
            </div>

            <div>
              <label class="block text-xs text-slate-400 mb-1">Stanje</label>
              <select
                v-model="formaOglasa.stanje"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option>Novo</option>
                <option>Kao novo</option>
                <option>Korišteno</option>
              </select>
            </div>
          </div>

          <div>
            <label class="block text-xs text-slate-400 mb-1">URL slike (opcionalno)</label>
            <input
              v-model="formaOglasa.slika_url"
              type="url"
              placeholder="https://..."
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
            <p v-if="!formaOglasa.slika_url" class="text-[11px] text-slate-500 mt-1">
              Ako ne uneseš URL, oglas automatski dobija sliku kategorije:
            </p>
            <img
              :src="formaOglasa.slika_url || defaultSlika(formaOglasa.kategorija)"
              alt="Pregled slike"
              class="w-full h-32 object-cover rounded-lg mt-2 bg-slate-800 border border-slate-700"
            />
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs text-slate-400 mb-1">Lokacija (Mostar)</label>
              <input
                v-model="formaOglasa.lokacija"
                list="kvartovi-lista"
                type="text"
                required
                placeholder="npr. Mostar - Centar, Rondo..."
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              />
            </div>

            <div>
              <label class="block text-xs text-slate-400 mb-1">Status oglasa</label>
              <select
                v-model="formaOglasa.status"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option>Aktivan</option>
                <option>Završeno</option>
              </select>
            </div>
          </div>

          <div>
            <label class="block text-xs text-slate-400 mb-1">Kontakt</label>
            <input
              v-model="formaOglasa.kontakt"
              type="text"
              required
              placeholder="npr. 063 123 456 ili @korisnik"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
          </div>

          <div class="flex justify-end gap-2 pt-3">
            <button
              type="button"
              @click="zatvoriModale"
              class="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm text-slate-300 cursor-pointer"
            >
              Odustani
            </button>
            <button
              type="submit"
              :disabled="spremanje"
              class="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-semibold text-sm cursor-pointer disabled:opacity-50"
            >
              {{
                spremanje
                  ? "Spremanje..."
                  : uredjivanjeId !== null
                  ? "Spremi promjene"
                  : "Objavi"
              }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <datalist id="kvartovi-lista">
      <option v-for="kvart in ponudeniKvartovi" :key="kvart" :value="`Mostar - ${kvart}`" />
    </datalist>

    <!-- Modal za prijavu oglasa (spam / neprikladno) -->
    <div
      v-if="otvorenaPrijavaModal && odabraniOglas"
      @click.self="otvorenaPrijavaModal = false"
      class="fixed inset-0 bg-black/75 flex items-center justify-center p-4 z-[60]"
    >
      <form
        @submit.prevent="posaljiPrijavu"
        class="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-md p-5 space-y-4"
      >
        <div>
          <h3 class="text-lg font-bold text-white">🚩 Prijavi oglas</h3>
          <p class="text-xs text-slate-400 mt-1">„{{ odabraniOglas.naslov }}“ — admin će pregledati prijavu.</p>
        </div>

        <div>
          <label class="block text-xs text-slate-400 mb-1">Razlog</label>
          <select
            v-model="formaPrijave.razlog"
            class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
          >
            <option v-for="r in razloziPrijave" :key="r" :value="r">{{ r }}</option>
          </select>
        </div>

        <div>
          <label class="block text-xs text-slate-400 mb-1">Dodatni opis (opcionalno)</label>
          <textarea
            v-model="formaPrijave.opis"
            rows="3"
            maxlength="500"
            placeholder="Šta nije u redu s ovim oglasom?"
            class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white placeholder-slate-500"
          ></textarea>
        </div>

        <div class="flex justify-end gap-2">
          <button
            type="button"
            @click="otvorenaPrijavaModal = false"
            class="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm text-slate-200 cursor-pointer"
          >
            Odustani
          </button>
          <button
            type="submit"
            :disabled="slanjePrijave"
            class="px-4 py-2 rounded-lg bg-red-500 hover:bg-red-400 disabled:opacity-50 text-sm font-semibold text-white cursor-pointer"
          >
            {{ slanjePrijave ? "Slanje..." : "Pošalji prijavu" }}
          </button>
        </div>
      </form>
    </div>

    <!-- Snackbar obavijest -->
    <Transition
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="translate-y-4 opacity-0"
      enter-to-class="translate-y-0 opacity-100"
      leave-active-class="transition duration-150 ease-in"
      leave-from-class="translate-y-0 opacity-100"
      leave-to-class="translate-y-4 opacity-0"
    >
      <div
        v-if="obavijest.vidljiva"
        :class="
          obavijest.tip === 'greska'
            ? 'bg-red-900/95 border-red-600 text-red-100'
            : 'bg-emerald-900/95 border-emerald-500 text-emerald-100'
        "
        class="fixed bottom-6 right-6 z-50 flex items-center gap-3 rounded-xl border px-4 py-3 text-sm font-medium shadow-xl"
      >
        <span>{{ obavijest.tip === "greska" ? "⚠️" : "✓" }}</span>
        <span>{{ obavijest.tekst }}</span>
      </div>
    </Transition>
  </div>
</template>