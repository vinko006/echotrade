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

// Razgovori se čuvaju na backendu (tablica "poruke"), pa ih vide oba korisnika.
// Razgovor = jedan oglas + jedan sugovornik.
const razgovori = ref([]);
const odabraniRazgovorKljuc = ref(null);
const aktivnePoruke = ref([]);
const novaPorukaTekst = ref("");
const slanjePoruke = ref(false);
const porukeKontejnerRef = ref(null);
let tajmerPoruka = null;

// Stari razgovori iz localStorage više se ne koriste
localStorage.removeItem(STORAGE_RAZGOVORI);
localStorage.removeItem(STORAGE_AKTIVNI_RAZGOVOR);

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

function kljucRazgovora(oglasId, sugovornikId) {
  return `${oglasId}-${sugovornikId}`;
}

function idiNaPoruke() {
  odabraniOglas.value = null;
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se da vidiš svoje poruke.", "greska");
    return;
  }
  aktivniTab.value = "poruke";
  dohvatiRazgovore();
}

function zapocniPorukuZaOglas(oglas) {
  if (!oglas) return;
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se da bi poslao poruku.", "greska");
    return;
  }
  if (jeMojOglas(oglas)) {
    prikaziObavijest("To je tvoj oglas. Poruke od zainteresovanih stižu ti u Poruke.", "greska");
    return;
  }
  if (!oglas.korisnik_id) {
    prikaziObavijest("Ovaj oglas nema vlasnika kojem se može pisati.", "greska");
    return;
  }

  const kljuc = kljucRazgovora(oglas.id, oglas.korisnik_id);
  if (!razgovori.value.some((r) => r.kljuc === kljuc)) {
    // Novi razgovor postoji samo lokalno dok se ne pošalje prva poruka
    razgovori.value.unshift({
      kljuc,
      oglas_id: oglas.id,
      sugovornik_id: oglas.korisnik_id,
      sugovornik_ime: oglas.autor_ime || "Korisnik",
      oglas_naslov: oglas.naslov,
      lokacija: oglas.lokacija,
      zadnja_poruka: null,
      zadnje_vrijeme: null,
      neprocitane: 0,
    });
  }

  odabraniRazgovorKljuc.value = kljuc;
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
    razgovori.value.find((r) => r.kljuc === odabraniRazgovorKljuc.value) ||
    razgovori.value[0] ||
    null
);

const neprocitanoUkupno = computed(() =>
  razgovori.value.reduce((zbir, r) => zbir + (r.neprocitane || 0), 0)
);

async function dohvatiRazgovore() {
  if (!trenutniKorisnik.value) return;
  try {
    const odgovor = await fetch(`${API_BASE}/razgovori`, { headers: authZaglavlja() });
    if (odgovor.status === 401) return obradiIstekluSesiju();
    if (!odgovor.ok) return;
    const saServera = (await odgovor.json()).map((r) => ({
      ...r,
      kljuc: kljucRazgovora(r.oglas_id, r.sugovornik_id),
    }));
    // Zadrži novi (još prazan) razgovor koji je korisnik upravo otvorio
    const lokalniNovi = razgovori.value.filter(
      (r) => !r.zadnja_poruka && !saServera.some((s) => s.kljuc === r.kljuc)
    );
    // Otvoreni razgovor je već pročitan
    saServera.forEach((r) => {
      if (aktivniTab.value === "poruke" && r.kljuc === aktivniRazgovor.value?.kljuc) {
        r.neprocitane = 0;
      }
    });
    razgovori.value = [...lokalniNovi, ...saServera];
  } catch {
    // Backend trenutno nije dostupan, pokušaće ponovo
  }
}

async function dohvatiPorukeRazgovora({ skrolaj = false } = {}) {
  const razgovor = aktivniRazgovor.value;
  if (!razgovor || !trenutniKorisnik.value) {
    aktivnePoruke.value = [];
    return;
  }
  try {
    const odgovor = await fetch(
      `${API_BASE}/razgovori/${razgovor.oglas_id}/${razgovor.sugovornik_id}`,
      { headers: authZaglavlja() }
    );
    if (odgovor.status === 401) return obradiIstekluSesiju();
    if (!odgovor.ok) return;
    const poruke = await odgovor.json();
    if (aktivniRazgovor.value?.kljuc !== razgovor.kljuc) return;
    const imaNovih = poruke.length !== aktivnePoruke.value.length;
    aktivnePoruke.value = poruke;
    razgovor.neprocitane = 0;
    if (skrolaj || imaNovih) skrolajNaDnoPoruka();
  } catch {
    // Pokušaće ponovo kod sljedećeg osvježavanja
  }
}

async function skrolajNaDnoPoruka() {
  await nextTick();
  const el = porukeKontejnerRef.value;
  if (el) el.scrollTop = el.scrollHeight;
}

function odaberiRazgovor(razgovor) {
  odabraniRazgovorKljuc.value = razgovor.kljuc;
}

watch(
  () => aktivniRazgovor.value?.kljuc,
  () => {
    aktivnePoruke.value = [];
    if (aktivniTab.value === "poruke") dohvatiPorukeRazgovora({ skrolaj: true });
  }
);

watch(aktivniTab, (tab) => {
  if (tab === "poruke") dohvatiPorukeRazgovora({ skrolaj: true });
});

async function posaljiPoruku() {
  const tekst = novaPorukaTekst.value.trim();
  const razgovor = aktivniRazgovor.value;
  if (!tekst || !razgovor || slanjePoruke.value) return;

  slanjePoruke.value = true;
  try {
    const odgovor = await fetch(`${API_BASE}/poruke`, {
      method: "POST",
      headers: authZaglavlja(),
      body: JSON.stringify({
        oglas_id: razgovor.oglas_id,
        primalac_id: razgovor.sugovornik_id,
        tekst,
      }),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Poruka nije poslana.");
    }

    aktivnePoruke.value.push(podaci);
    razgovor.zadnja_poruka = podaci.tekst;
    razgovor.zadnje_vrijeme = podaci.datum;
    razgovor.zadnji_posiljalac_id = podaci.posiljalac_id;
    novaPorukaTekst.value = "";
    skrolajNaDnoPoruka();
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  } finally {
    slanjePoruke.value = false;
  }
}

// Kad se korisnik prijavi/odjavi, učitaj njegove razgovore ili ih očisti
watch(
  trenutniKorisnik,
  (korisnik) => {
    razgovori.value = [];
    aktivnePoruke.value = [];
    odabraniRazgovorKljuc.value = null;
    if (korisnik) {
      dohvatiRazgovore();
    } else if (aktivniTab.value === "poruke") {
      aktivniTab.value = "dashboard";
    }
  },
  { immediate: true }
);

// Nove poruke se provjeravaju svakih 5 sekundi
onMounted(() => {
  tajmerPoruka = setInterval(() => {
    if (!trenutniKorisnik.value) return;
    dohvatiRazgovore();
    if (aktivniTab.value === "poruke") dohvatiPorukeRazgovora();
  }, 5000);
});

onUnmounted(() => {
  if (tajmerPoruka) clearInterval(tajmerPoruka);
});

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

    if (aktivniTab.value === "favoriti" && !jeFavorit(oglas.id)) {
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
  profilKorisnika.value = null;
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
    const odgovor = await fetch(API_OGLASI, { headers: authZaglavlja() });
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
  osvjeziAdmin();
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

// ================= HERO TEKST PO TABU =================
const heroPodaci = computed(() => {
  if (aktivniTab.value === "moje_objave") {
    return {
      oznaka: "Moje objave",
      naslov: "Tvoji objavljeni oglasi",
      opis: "Uredi status, promijeni podatke ili ukloni oglase koje si objavio.",
    };
  }
  if (aktivniTab.value === "favoriti") {
    return {
      oznaka: "Favoriti ❤️",
      naslov: "Oglasi koje si sačuvao",
      opis: "Ovdje su svi oglasi kojima si dao srce. Klikni 🤍 na oglasu da ga dodaš ili ukloniš.",
    };
  }
  return {
    oznaka: "Dashboard • Mostar",
    naslov: "Pokloni višak ili zamijeni ono što ti treba",
    opis: "Pronađi knjige za faks, opremu, namještaj ili sitnice u svom kvartu — brzo, jednostavno i bez posrednika.",
  };
});

// ================= UPLOAD SLIKE =================
const uploadSlike = ref(false);
const slikaInputRef = ref(null);

// Smanji sliku u browseru (max 1280 px, JPEG) da upload bude brz i mali
function smanjiSliku(fajl, maxDimenzija = 1280, kvalitet = 0.85) {
  return new Promise((resolve, reject) => {
    const adresa = URL.createObjectURL(fajl);
    const slika = new Image();
    slika.onload = () => {
      const omjer = Math.min(1, maxDimenzija / Math.max(slika.width, slika.height));
      const platno = document.createElement("canvas");
      platno.width = Math.round(slika.width * omjer);
      platno.height = Math.round(slika.height * omjer);
      const ctx = platno.getContext("2d");
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, platno.width, platno.height);
      ctx.drawImage(slika, 0, 0, platno.width, platno.height);
      URL.revokeObjectURL(adresa);
      resolve(platno.toDataURL("image/jpeg", kvalitet));
    };
    slika.onerror = () => {
      URL.revokeObjectURL(adresa);
      reject(new Error("Ovu sliku browser ne može otvoriti. Probaj JPG ili PNG."));
    };
    slika.src = adresa;
  });
}

async function odaberiSliku(dogadjaj) {
  const fajl = dogadjaj.target.files?.[0];
  dogadjaj.target.value = "";
  if (!fajl) return;
  if (!fajl.type.startsWith("image/")) {
    prikaziObavijest("Odaberi sliku (JPG, PNG, WEBP).", "greska");
    return;
  }
  if (fajl.size > 20 * 1024 * 1024) {
    prikaziObavijest("Slika je prevelika (najviše 20 MB).", "greska");
    return;
  }

  uploadSlike.value = true;
  try {
    const podaciSlike = await smanjiSliku(fajl);
    const odgovor = await fetch(`${API_BASE}/slike`, {
      method: "POST",
      headers: authZaglavlja(),
      body: JSON.stringify({ slika: podaciSlike }),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Slika nije učitana.");
    }
    formaOglasa.value.slika_url = podaci.url;
    prikaziObavijest("Slika je učitana!", "uspjeh");
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  } finally {
    uploadSlike.value = false;
  }
}

// ================= FAVORITI =================
const favoriti = ref([]);

function jeFavorit(oglasId) {
  return favoriti.value.includes(oglasId);
}

const favoritiBroj = computed(
  () => favoriti.value.filter((id) => oglasi.value.some((o) => o.id === id)).length
);

async function dohvatiFavorite() {
  if (!trenutniKorisnik.value) {
    favoriti.value = [];
    return;
  }
  try {
    const odgovor = await fetch(`${API_BASE}/favoriti`, { headers: authZaglavlja() });
    if (odgovor.status === 401) return obradiIstekluSesiju();
    if (odgovor.ok) favoriti.value = await odgovor.json();
  } catch {
    // Favoriti nisu ključni
  }
}

async function prebaciFavorit(oglas) {
  if (!oglas) return;
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se da bi sačuvao oglas.", "greska");
    return;
  }
  const bioFavorit = jeFavorit(oglas.id);
  const prije = [...favoriti.value];
  favoriti.value = bioFavorit
    ? favoriti.value.filter((id) => id !== oglas.id)
    : [oglas.id, ...favoriti.value];

  try {
    const odgovor = await fetch(`${API_BASE}/favoriti/${oglas.id}`, {
      method: bioFavorit ? "DELETE" : "POST",
      headers: authZaglavlja(),
    });
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error();
    }
    prikaziObavijest(bioFavorit ? "Uklonjeno iz favorita." : "Sačuvano u favorite ❤️", "uspjeh");
  } catch {
    favoriti.value = prije;
    prikaziObavijest("Favorit nije sačuvan.", "greska");
  }
}

function idiNaFavorite() {
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se da vidiš sačuvane oglase.", "greska");
    return;
  }
  aktivniTab.value = "favoriti";
  samoMojiOglasi.value = false;
}

watch(trenutniKorisnik, () => dohvatiFavorite(), { immediate: true });

// Nakon prijave/odjave ponovo učitaj oglase (kontakt vide samo prijavljeni)
watch(trenutniKorisnik, (novi, stari) => {
  if (novi?.id !== stari?.id) dohvatiOglase();
  if (!novi && aktivniTab.value === "favoriti") aktivniTab.value = "dashboard";
});

// ================= PROFIL KORISNIKA =================
const profilKorisnika = ref(null);
const ocjeneProfila = ref([]);

async function otvoriProfil(korisnikId) {
  if (!korisnikId) {
    prikaziObavijest("Profil ovog korisnika nije dostupan.", "greska");
    return;
  }
  profilKorisnika.value = { id: korisnikId, ucitava: true };
  ocjeneProfila.value = [];
  try {
    const [odgovorProfil, odgovorOcjene] = await Promise.all([
      fetch(`${API_BASE}/korisnici/${korisnikId}/profil`),
      fetch(`${API_BASE}/korisnici/${korisnikId}/ocjene`),
    ]);
    if (!odgovorProfil.ok) throw new Error("Profil nije pronađen.");
    profilKorisnika.value = await odgovorProfil.json();
    ocjeneProfila.value = odgovorOcjene.ok ? (await odgovorOcjene.json()).lista : [];
  } catch (err) {
    profilKorisnika.value = null;
    prikaziObavijest(err.message, "greska");
  }
}

const oglasiProfila = computed(() =>
  profilKorisnika.value
    ? oglasi.value.filter((o) => o.korisnik_id === profilKorisnika.value.id)
    : []
);

function otvoriOglasIzProfila(oglas) {
  profilKorisnika.value = null;
  odabraniOglas.value = oglas;
}

// ================= ADMIN PANEL =================
const adminPodtab = ref("prijave"); // "prijave" | "korisnici"
const adminStatistika = ref(null);
const adminKorisnici = ref([]);

async function dohvatiAdminStatistiku() {
  if (!jeAdmin.value) return;
  try {
    const odgovor = await fetch(`${API_BASE}/admin/statistika`, { headers: authZaglavlja() });
    if (odgovor.ok) adminStatistika.value = await odgovor.json();
  } catch {
    // Prikazuje se samo kad radi
  }
}

async function dohvatiAdminKorisnike() {
  if (!jeAdmin.value) return;
  try {
    const odgovor = await fetch(`${API_BASE}/admin/korisnici`, { headers: authZaglavlja() });
    if (odgovor.ok) adminKorisnici.value = await odgovor.json();
  } catch {
    // Prikazuje se samo kad radi
  }
}

async function osvjeziAdmin() {
  await Promise.all([dohvatiPrijave(), dohvatiAdminStatistiku(), dohvatiAdminKorisnike()]);
}

async function postaviBlokadu(korisnikId, ime, blokiran) {
  if (
    blokiran &&
    !confirm(`Blokirati korisnika ${ime}? Biće odjavljen, a njegovi oglasi sakriveni.`)
  ) {
    return;
  }
  try {
    const odgovor = await fetch(`${API_BASE}/admin/korisnici/${korisnikId}/blokada`, {
      method: "PUT",
      headers: authZaglavlja(),
      body: JSON.stringify({ blokiran }),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) obradiIstekluSesiju();
      throw new Error(podaci.detail || "Promjena nije uspjela.");
    }
    prikaziObavijest(
      blokiran ? `Korisnik ${ime} je blokiran.` : `Korisnik ${ime} je odblokiran.`,
      "uspjeh"
    );
    await osvjeziAdmin();
    dohvatiOglase();
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  }
}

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
            @click="idiNaFavorite"
            class="px-3 py-2 text-xs sm:text-sm font-medium border-b-2 transition whitespace-nowrap cursor-pointer inline-flex items-center gap-1.5"
            :class="
              aktivniTab === 'favoriti'
                ? 'border-emerald-400 text-white'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            "
          >
            <span>Favoriti</span>
            <span
              v-if="trenutniKorisnik && favoritiBroj > 0"
              class="px-1.5 py-0.2 rounded-full text-[11px] bg-rose-500/20 text-rose-300"
            >
              {{ favoritiBroj }}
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
              v-if="neprocitanoUkupno > 0"
              class="px-1.5 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500 text-slate-950"
            >
              {{ neprocitanoUkupno }}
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
            <span>🛡️ Admin</span>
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
            <span
              v-if="neprocitanoUkupno > 0"
              class="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-red-500 text-white text-[10px] font-bold flex items-center justify-center"
            >
              {{ neprocitanoUkupno > 9 ? "9+" : neprocitanoUkupno }}
            </span>
          </button>

          <template v-if="trenutniKorisnik">
            <button
              type="button"
              @click="otvoriProfil(trenutniKorisnik.id)"
              title="Moj profil"
              class="hidden md:flex items-center gap-2 bg-slate-900 hover:bg-slate-800 border border-slate-800 px-3 py-1.5 rounded-full text-xs cursor-pointer transition"
            >
              <span class="w-5 h-5 rounded-full bg-slate-700 text-slate-200 flex items-center justify-center text-[11px] font-bold">
                {{ trenutniKorisnik.korisnicko_ime.charAt(0).toUpperCase() }}
              </span>
              <span class="font-semibold text-white">{{ trenutniKorisnik.korisnicko_ime }}</span>
            </button>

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
            <p class="text-sm text-slate-400">Tvoji razgovori s drugim korisnicima o oglasima</p>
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
          <p class="text-base font-semibold text-white">Još nema poruka</p>
          <p class="text-sm text-slate-400 max-w-md mx-auto">
            Otvori oglas koji te zanima i pritisni <strong>Poruka</strong>. Kad neko piše tebi, razgovor će se pojaviti ovdje.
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
          <!-- Popis razgovora -->
          <div class="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-xl p-3 space-y-2 max-h-[32rem] overflow-y-auto">
            <button
              v-for="r in razgovori"
              :key="r.kljuc"
              type="button"
              @click="odaberiRazgovor(r)"
              class="w-full text-left p-3 rounded-lg border transition cursor-pointer"
              :class="
                aktivniRazgovor?.kljuc === r.kljuc
                  ? 'bg-slate-800 border-emerald-500/40'
                  : 'bg-slate-950/50 border-slate-800/80 hover:bg-slate-800/50'
              "
            >
              <div class="flex items-center justify-between gap-2 mb-1">
                <span class="text-sm font-semibold text-white">{{ r.sugovornik_ime || "Korisnik" }}</span>
                <div class="flex items-center gap-1.5">
                  <span class="text-[11px] text-slate-400">
                    {{ r.zadnje_vrijeme ? formatirajDatum(r.zadnje_vrijeme) : "Novi razgovor" }}
                  </span>
                  <span
                    v-if="r.neprocitane > 0"
                    class="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500 text-slate-950"
                  >
                    {{ r.neprocitane }}
                  </span>
                </div>
              </div>
              <div class="text-xs text-emerald-300/90 mb-1 truncate">
                Oglas: {{ r.oglas_naslov || "(oglas je obrisan)" }}
              </div>
              <p
                v-if="r.zadnja_poruka"
                class="text-xs truncate"
                :class="r.neprocitane > 0 ? 'text-slate-100 font-semibold' : 'text-slate-400'"
              >
                <span v-if="r.zadnji_posiljalac_id === trenutniKorisnik?.id">Ti: </span>
                {{ r.zadnja_poruka }}
              </p>
            </button>
          </div>

          <!-- Aktivni chat -->
          <div class="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-xl p-5 flex flex-col justify-between gap-4">
            <div v-if="aktivniRazgovor" class="space-y-4">
              <div class="flex items-center justify-between gap-2 pb-3 border-b border-slate-800">
                <div>
                  <h3 class="text-base font-bold text-white">{{ aktivniRazgovor.sugovornik_ime || "Korisnik" }}</h3>
                  <p class="text-xs text-emerald-300">
                    Oglas: {{ aktivniRazgovor.oglas_naslov || "(oglas je obrisan)" }}
                    <span v-if="aktivniRazgovor.lokacija"> • {{ aktivniRazgovor.lokacija }}</span>
                  </p>
                </div>
              </div>

              <div
                v-if="aktivnePoruke.length === 0"
                class="rounded-xl bg-slate-950/60 border border-slate-800/80 p-4 text-xs text-slate-400"
              >
                Nema poruka u ovom razgovoru. Upiši poruku ispod i klikni <strong>Pošalji</strong>.
              </div>

              <div v-else ref="porukeKontejnerRef" class="space-y-2.5 max-h-80 overflow-y-auto pr-1">
                <div
                  v-for="m in aktivnePoruke"
                  :key="m.id"
                  class="flex"
                  :class="m.posiljalac_id === trenutniKorisnik?.id ? 'justify-end' : 'justify-start'"
                >
                  <div
                    class="max-w-[80%] rounded-xl border px-3.5 py-2.5 text-sm leading-relaxed"
                    :class="
                      m.posiljalac_id === trenutniKorisnik?.id
                        ? 'bg-emerald-500/15 border-emerald-500/30 text-slate-100'
                        : 'bg-slate-800 border-slate-700 text-slate-100'
                    "
                  >
                    <div class="flex items-center justify-between gap-3 text-[11px] text-slate-400 mb-0.5">
                      <span
                        class="font-semibold"
                        :class="m.posiljalac_id === trenutniKorisnik?.id ? 'text-emerald-300' : 'text-sky-300'"
                      >
                        {{ m.posiljalac_id === trenutniKorisnik?.id ? "Ti" : aktivniRazgovor.sugovornik_ime }}
                      </span>
                      <span>{{ formatirajDatum(m.datum) }}</span>
                    </div>
                    <p class="whitespace-pre-line break-words">{{ m.tekst }}</p>
                    <div
                      v-if="m.posiljalac_id === trenutniKorisnik?.id"
                      class="text-[10px] text-right mt-0.5"
                      :class="m.procitano ? 'text-emerald-400' : 'text-slate-500'"
                    >
                      {{ m.procitano ? "✓✓ Pročitano" : "✓ Poslano" }}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <form @submit.prevent="posaljiPoruku" class="flex gap-2 pt-3 border-t border-slate-800">
              <input
                v-model="novaPorukaTekst"
                type="text"
                required
                maxlength="1000"
                placeholder="Napiši poruku..."
                class="flex-1 rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white placeholder-slate-400"
              />
              <button
                type="submit"
                :disabled="slanjePoruke"
                class="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 text-sm font-semibold transition cursor-pointer"
              >
                {{ slanjePoruke ? "..." : "Pošalji" }}
              </button>
            </form>
          </div>
        </div>
      </section>

      <!-- ADMIN: PRIJAVLJENI OGLASI -->
      <section v-else-if="aktivniTab === 'prijave'" class="space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="text-2xl font-bold text-white">Admin panel</h2>
            <p class="text-sm text-slate-400">Statistika, prijavljeni oglasi i upravljanje korisnicima</p>
          </div>
          <button
            type="button"
            @click="osvjeziAdmin"
            class="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
          >
            Osvježi
          </button>
        </div>

        <!-- Statistika -->
        <div v-if="adminStatistika" class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div class="rounded-xl bg-slate-900 border border-slate-800 p-3">
            <div class="text-2xl font-bold text-white">{{ adminStatistika.korisnici }}</div>
            <div class="text-[11px] text-slate-400">Korisnika</div>
            <div class="text-[11px] text-emerald-400 mt-0.5">+{{ adminStatistika.novi_korisnici_7_dana }} ove sedmice</div>
          </div>
          <div class="rounded-xl bg-slate-900 border border-slate-800 p-3">
            <div class="text-2xl font-bold text-white">{{ adminStatistika.oglasi }}</div>
            <div class="text-[11px] text-slate-400">Oglasa</div>
            <div class="text-[11px] text-emerald-400 mt-0.5">{{ adminStatistika.aktivni_oglasi }} aktivnih</div>
          </div>
          <div class="rounded-xl bg-slate-900 border border-slate-800 p-3">
            <div class="text-2xl font-bold text-emerald-400">{{ adminStatistika.zavrsene_razmjene }}</div>
            <div class="text-[11px] text-slate-400">Završenih razmjena</div>
          </div>
          <div class="rounded-xl bg-slate-900 border border-slate-800 p-3">
            <div class="text-2xl font-bold text-white">{{ adminStatistika.poruke }}</div>
            <div class="text-[11px] text-slate-400">Poslanih poruka</div>
          </div>
          <div class="rounded-xl bg-slate-900 border border-slate-800 p-3">
            <div class="text-2xl font-bold text-amber-300">
              {{ adminStatistika.prosjecna_ocjena ? `⭐ ${adminStatistika.prosjecna_ocjena}` : "—" }}
            </div>
            <div class="text-[11px] text-slate-400">{{ adminStatistika.ocjene }} ocjena</div>
          </div>
          <div
            class="rounded-xl border p-3"
            :class="adminStatistika.otvorene_prijave > 0 ? 'bg-red-950/40 border-red-500/40' : 'bg-slate-900 border-slate-800'"
          >
            <div class="text-2xl font-bold" :class="adminStatistika.otvorene_prijave > 0 ? 'text-red-300' : 'text-white'">
              {{ adminStatistika.otvorene_prijave }}
            </div>
            <div class="text-[11px] text-slate-400">Otvorenih prijava</div>
            <div v-if="adminStatistika.blokirani_korisnici" class="text-[11px] text-red-400 mt-0.5">
              {{ adminStatistika.blokirani_korisnici }} blokiranih
            </div>
          </div>
        </div>

        <!-- Podtabovi -->
        <div class="flex gap-2 border-b border-slate-800">
          <button
            type="button"
            @click="adminPodtab = 'prijave'"
            class="px-3 py-2 text-sm font-medium border-b-2 -mb-px cursor-pointer"
            :class="adminPodtab === 'prijave' ? 'border-emerald-400 text-white' : 'border-transparent text-slate-400 hover:text-slate-200'"
          >
            🚩 Prijave
            <span v-if="otvorenePrijaveBroj" class="ml-1 px-1.5 rounded-full text-[10px] bg-red-500 text-white">{{ otvorenePrijaveBroj }}</span>
          </button>
          <button
            type="button"
            @click="adminPodtab = 'korisnici'"
            class="px-3 py-2 text-sm font-medium border-b-2 -mb-px cursor-pointer"
            :class="adminPodtab === 'korisnici' ? 'border-emerald-400 text-white' : 'border-transparent text-slate-400 hover:text-slate-200'"
          >
            👥 Korisnici ({{ adminKorisnici.length }})
          </button>
        </div>

        <template v-if="adminPodtab === 'prijave'">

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
              <button
                v-if="p.oglas_korisnik_id && !p.autor_blokiran"
                type="button"
                @click="postaviBlokadu(p.oglas_korisnik_id, p.oglas_autor, true)"
                class="px-3 py-1.5 rounded-lg bg-red-600 hover:bg-red-500 text-white font-medium cursor-pointer"
              >
                ⛔ Blokiraj autora
              </button>
            </div>
          </article>
        </div>
        </template>

        <!-- Upravljanje korisnicima -->
        <div v-else class="rounded-xl border border-slate-800 bg-slate-900 divide-y divide-slate-800">
          <div
            v-for="k in adminKorisnici"
            :key="k.id"
            class="p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
            :class="k.blokiran ? 'bg-red-950/20' : ''"
          >
            <div class="flex items-center gap-3 min-w-0">
              <span class="w-9 h-9 shrink-0 rounded-full bg-slate-700 text-slate-200 flex items-center justify-center text-sm font-bold">
                {{ k.korisnicko_ime.charAt(0).toUpperCase() }}
              </span>
              <div class="min-w-0">
                <button
                  type="button"
                  @click="otvoriProfil(k.id)"
                  class="font-semibold text-white hover:text-emerald-300 hover:underline cursor-pointer"
                >
                  {{ k.korisnicko_ime }}
                </button>
                <span v-if="k.uloga === 'admin'" class="ml-1.5 text-[10px] px-1.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300">admin</span>
                <span v-if="k.blokiran" class="ml-1.5 text-[10px] px-1.5 py-0.5 rounded-full bg-red-500/20 text-red-300">blokiran</span>
                <div class="text-[11px] text-slate-400">
                  Član od {{ formatirajDatum(k.datum_registracije) }} · {{ k.broj_oglasa }} oglasa
                  <span v-if="k.prosjek"> · ⭐ {{ k.prosjek }}</span>
                  <span v-if="k.broj_prijava" class="text-red-300"> · {{ k.broj_prijava }} prijava na oglase</span>
                </div>
              </div>
            </div>
            <div v-if="k.uloga !== 'admin'" class="shrink-0 text-xs">
              <button
                v-if="!k.blokiran"
                type="button"
                @click="postaviBlokadu(k.id, k.korisnicko_ime, true)"
                class="px-3 py-1.5 rounded-lg bg-red-500/15 hover:bg-red-500/25 border border-red-500/30 text-red-300 font-medium cursor-pointer"
              >
                ⛔ Blokiraj
              </button>
              <button
                v-else
                type="button"
                @click="postaviBlokadu(k.id, k.korisnicko_ime, false)"
                class="px-3 py-1.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/30 text-emerald-300 font-medium cursor-pointer"
              >
                Odblokiraj
              </button>
            </div>
          </div>
        </div>
      </section>

      <!-- DASHBOARD / MOJE OBJAVE PRIKAZ -->
      <template v-else>
        <!-- Hero sekcija i brze kategorije -->
        <section class="relative overflow-hidden rounded-2xl border border-slate-800 bg-gradient-to-br from-emerald-500/10 via-slate-900 to-slate-900 p-5 sm:p-6 mb-6">
          <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
            <div class="max-w-xl">
              <span class="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 px-2.5 py-1 rounded-full mb-3">
                {{ heroPodaci.oznaka }}
              </span>
              <h2 class="text-2xl sm:text-3xl font-bold tracking-tight text-white mb-2">
                {{ heroPodaci.naslov }}
              </h2>
              <p class="text-sm text-slate-300 leading-relaxed">
                {{ heroPodaci.opis }}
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
          {{
            aktivniTab === "favoriti"
              ? "Još nemaš sačuvanih oglasa. Klikni 🤍 na oglasu da ga sačuvaš."
              : "Nema oglasa koji odgovaraju odabranim filterima."
          }}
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
              <div class="relative mb-3">
                <img
                  :src="slikaOglasa(oglas)"
                  :alt="oglas.naslov"
                  @error="oznaciGreskuSlike(oglas.id)"
                  class="w-full h-40 object-cover rounded-lg bg-slate-800"
                />
                <button
                  type="button"
                  @click.stop="prebaciFavorit(oglas)"
                  :title="jeFavorit(oglas.id) ? 'Ukloni iz favorita' : 'Sačuvaj u favorite'"
                  class="absolute top-2 right-2 w-8 h-8 rounded-full bg-slate-950/70 hover:bg-slate-950/90 backdrop-blur flex items-center justify-center text-base transition cursor-pointer"
                >
                  {{ jeFavorit(oglas.id) ? "❤️" : "🤍" }}
                </button>
              </div>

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
                  Objavio:
                  <button
                    type="button"
                    @click.stop="otvoriProfil(oglas.korisnik_id)"
                    class="font-semibold hover:underline cursor-pointer"
                  >
                    {{ oglas.autor_ime || "Korisnik" }}
                  </button>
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
            <button
              type="button"
              @click="otvoriProfil(odabraniOglas.korisnik_id)"
              class="text-slate-100 font-semibold hover:text-emerald-300 hover:underline cursor-pointer"
            >
              {{ odabraniOglas.autor_ime || "Korisnik" }} →
            </button>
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
            <template v-if="odabraniOglas.kontakt">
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
            </template>
            <button
              v-else
              type="button"
              @click="otvoriAuth('prijava')"
              class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-300 transition cursor-pointer"
            >
              🔒 Prijavi se da vidiš kontakt
            </button>
            <button
              type="button"
              @click="prebaciFavorit(odabraniOglas)"
              class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
            >
              {{ jeFavorit(odabraniOglas.id) ? "❤️ Sačuvano" : "🤍 Sačuvaj" }}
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
            <label class="block text-xs text-slate-400 mb-1">Slika (opcionalno)</label>
            <input
              ref="slikaInputRef"
              type="file"
              accept="image/*"
              class="hidden"
              @change="odaberiSliku"
            />
            <div class="flex flex-wrap items-center gap-2 mb-2">
              <button
                type="button"
                :disabled="uploadSlike"
                @click="slikaInputRef?.click()"
                class="px-3 py-2 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/30 text-emerald-300 text-sm font-medium disabled:opacity-50 cursor-pointer"
              >
                {{ uploadSlike ? "Učitavanje..." : "📷 Učitaj sliku s uređaja" }}
              </button>
              <button
                v-if="formaOglasa.slika_url"
                type="button"
                @click="formaOglasa.slika_url = ''"
                class="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm cursor-pointer"
              >
                Ukloni sliku
              </button>
            </div>
            <input
              v-model="formaOglasa.slika_url"
              type="url"
              placeholder="...ili zalijepi link slike (https://...)"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
            <p v-if="!formaOglasa.slika_url" class="text-[11px] text-slate-500 mt-1">
              Ako ne dodaš sliku, oglas automatski dobija sliku kategorije:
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

    <!-- Modal profila korisnika -->
    <div
      v-if="profilKorisnika"
      @click.self="profilKorisnika = null"
      class="fixed inset-0 bg-black/75 flex items-center justify-center p-4 z-[55]"
    >
      <div class="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-lg p-5 sm:p-6 max-h-[90vh] overflow-y-auto space-y-5">
        <div v-if="profilKorisnika.ucitava" class="text-sm text-slate-400 py-8 text-center">Učitavanje profila...</div>

        <template v-else>
          <div class="flex items-start justify-between gap-3">
            <div class="flex items-center gap-3">
              <span class="w-14 h-14 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 flex items-center justify-center text-2xl font-bold">
                {{ profilKorisnika.korisnicko_ime.charAt(0).toUpperCase() }}
              </span>
              <div>
                <h3 class="text-xl font-bold text-white">
                  {{ profilKorisnika.korisnicko_ime }}
                  <span v-if="profilKorisnika.uloga === 'admin'" class="ml-1 align-middle text-[10px] px-1.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300">admin</span>
                  <span v-if="profilKorisnika.blokiran" class="ml-1 align-middle text-[10px] px-1.5 py-0.5 rounded-full bg-red-500/20 text-red-300">blokiran</span>
                </h3>
                <p class="text-xs text-slate-400">Član od {{ formatirajDatum(profilKorisnika.datum_registracije) }}</p>
              </div>
            </div>
            <button
              type="button"
              @click="profilKorisnika = null"
              class="w-8 h-8 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 flex items-center justify-center text-sm cursor-pointer shrink-0"
            >
              ✕
            </button>
          </div>

          <div class="grid grid-cols-3 gap-2.5 text-center">
            <div class="rounded-xl bg-slate-950/60 border border-slate-800 p-3">
              <div class="text-xl font-bold text-amber-300">
                {{ profilKorisnika.broj_ocjena ? `⭐ ${profilKorisnika.prosjek}` : "—" }}
              </div>
              <div class="text-[11px] text-slate-400">{{ profilKorisnika.broj_ocjena }} ocjena</div>
            </div>
            <div class="rounded-xl bg-slate-950/60 border border-slate-800 p-3">
              <div class="text-xl font-bold text-white">{{ profilKorisnika.aktivni_oglasi }}</div>
              <div class="text-[11px] text-slate-400">Aktivnih oglasa</div>
            </div>
            <div class="rounded-xl bg-slate-950/60 border border-slate-800 p-3">
              <div class="text-xl font-bold text-emerald-400">{{ profilKorisnika.zavrseni_oglasi }}</div>
              <div class="text-[11px] text-slate-400">Završenih razmjena</div>
            </div>
          </div>

          <div>
            <h4 class="text-sm font-semibold text-white mb-2">Oglasi</h4>
            <div v-if="oglasiProfila.length === 0" class="text-xs text-slate-500">Nema oglasa.</div>
            <div v-else class="space-y-1.5 max-h-48 overflow-y-auto">
              <button
                v-for="o in oglasiProfila"
                :key="o.id"
                type="button"
                @click="otvoriOglasIzProfila(o)"
                class="w-full flex items-center gap-3 p-2 rounded-lg bg-slate-950/50 hover:bg-slate-800 border border-slate-800 text-left cursor-pointer"
              >
                <img :src="slikaOglasa(o)" alt="" class="w-12 h-12 rounded-md object-cover bg-slate-800 shrink-0" />
                <div class="min-w-0 flex-1">
                  <div class="text-sm font-medium text-white truncate">{{ o.naslov }}</div>
                  <div class="text-[11px] text-slate-400">{{ o.kategorija }} · {{ o.tip }}</div>
                </div>
                <span
                  class="text-[10px] px-2 py-0.5 rounded-full shrink-0"
                  :class="(o.status || 'Aktivan') === 'Aktivan' ? 'bg-sky-500/15 text-sky-300' : 'bg-slate-700/60 text-slate-300'"
                >
                  {{ o.status || "Aktivan" }}
                </span>
              </button>
            </div>
          </div>

          <div>
            <h4 class="text-sm font-semibold text-white mb-2">Ocjene i komentari</h4>
            <div v-if="ocjeneProfila.length === 0" class="text-xs text-slate-500">Još nema ocjena.</div>
            <div v-else class="space-y-2 max-h-40 overflow-y-auto text-xs">
              <div v-for="o in ocjeneProfila" :key="o.id" class="rounded-lg bg-slate-950/50 border border-slate-800 p-2.5">
                <div class="flex items-center justify-between gap-2">
                  <span>
                    <span class="text-amber-300">{{ "★".repeat(o.ocjena) }}</span><span class="text-slate-600">{{ "★".repeat(5 - o.ocjena) }}</span>
                    <strong class="ml-1 text-slate-200">{{ o.ocjenjivac_ime || "Korisnik" }}</strong>
                  </span>
                  <span class="text-[10px] text-slate-500">{{ formatirajDatum(o.datum) }}</span>
                </div>
                <p v-if="o.komentar" class="text-slate-400 mt-1">{{ o.komentar }}</p>
              </div>
            </div>
          </div>
        </template>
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