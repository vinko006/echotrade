<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from "vue";
import {
  API_BASE,
  API_OGLASI,
  authZaglavlja,
  obavijest,
  ocistiSesiju,
  prikaziObavijest,
  token,
  trenutniKorisnik,
} from "./composables/useEchoTradeApi";
import Navbar from "./components/Navbar.vue";
import OglasiPregled from "./components/OglasiPregled.vue";
import PorukeSekcija from "./components/PorukeSekcija.vue";
import AdminPanel from "./components/AdminPanel.vue";
import OglasDetaljiModel from "./components/OglasDetaljiModel.vue";
import OglasFormaModel from "./components/OglasFormaModel.vue";
import AuthModel from "./components/AuthModel.vue";
import ProfilModel from "./components/ProfilModel.vue";
import PrijavaOglasaModel from "./components/PrijavaOglasaModel.vue";

// ================= STANJE OGLASA I NAVIGACIJE =================
const oglasi = ref([]);
const ucitavanje = ref(false);
const greska = ref("");
const neispravneSlike = ref({});

// Navigacija: "dashboard" | "moje_objave" | "favoriti" | "poruke" | "prijave"
const aktivniTab = ref("dashboard");
const oglasiPregledRef = ref(null);
const porukeSekcijaRef = ref(null);
const adminPanelRef = ref(null);

// Pretraga i filteri
const pojamPretrage = ref("");
const odabranaKategorija = ref("Sve");
const odabraniTip = ref("Svi");
const odabraniStatus = ref("Svi");
const odabraniKvart = ref("Svi");
const samoMojiOglasi = ref(false);

// Razgovori, prijave i favoriti
const pocetniRazgovorOglas = ref(null);
const neprocitanoUkupno = ref(0);
const otvorenePrijaveBroj = ref(0);
const favoriti = ref([]);
let tajmerNeprocitanih = null;

// Modeli
const odabraniOglas = ref(null);
const otvorenAuthModel = ref(false);
const authNacin = ref("prijava");
const authVanjskaGreska = ref("");
const otvorenFormaModel = ref(false);
const oglasZaUredjivanje = ref(null);
const otvorenProfilId = ref(null);
const otvorenaPrijavaModel = ref(false);

const jeAdmin = computed(() => trenutniKorisnik.value?.uloga === "admin");

// ================= POMOĆNE FUNKCIJE I SESIJA =================
function jeMojOglas(oglas) {
  return Boolean(
    trenutniKorisnik.value && oglas && oglas.korisnik_id === trenutniKorisnik.value.id
  );
}

function imaPravoNaOglas(oglas) {
  if (!trenutniKorisnik.value) return false;
  if (trenutniKorisnik.value.uloga === "admin") return true;
  return oglas.korisnik_id === trenutniKorisnik.value.id;
}

function oznaciGreskuSlike(id) {
  neispravneSlike.value = { ...neispravneSlike.value, [id]: true };
}

function ocistiGreskuSlike(id) {
  if (!neispravneSlike.value[id]) return;
  const kopija = { ...neispravneSlike.value };
  delete kopija[id];
  neispravneSlike.value = kopija;
}

function kvartOglasa(oglas) {
  const lokacija = (oglas?.lokacija || "").trim();
  const kvart = lokacija.replace(/^mostar\s*[-–,:]?\s*/i, "").trim();
  return kvart || "Mostar";
}

function ocistiPosljednjuSesiju() {
  ocistiSesiju();
  samoMojiOglasi.value = false;
  neprocitanoUkupno.value = 0;
  pocetniRazgovorOglas.value = null;
  if (aktivniTab.value === "moje_objave" || aktivniTab.value === "favoriti") {
    aktivniTab.value = "dashboard";
  }
}

function obradiIstekluSesiju() {
  ocistiPosljednjuSesiju();
  authNacin.value = "prijava";
  authVanjskaGreska.value = "Sesija je istekla, prijavi se ponovo.";
  otvorenAuthModel.value = true;
}

function otvoriAuth(nacin = "prijava") {
  authNacin.value = nacin;
  authVanjskaGreska.value = "";
  otvorenAuthModel.value = true;
}

function zatvoriModele() {
  otvorenFormaModel.value = false;
  otvorenAuthModel.value = false;
  otvorenaPrijavaModel.value = false;
  otvorenProfilId.value = null;
  odabraniOglas.value = null;
  oglasZaUredjivanje.value = null;
}

function rukujTipkom(e) {
  if (e.key === "Escape") {
    zatvoriModele();
  }
}

// ================= NAVIGACIJA I PORUKE =================
async function osvjeziNeprocitanePoruke() {
  if (!trenutniKorisnik.value) {
    neprocitanoUkupno.value = 0;
    return;
  }
  try {
    const odgovor = await fetch(`${API_BASE}/razgovori`, {
      headers: authZaglavlja(),
    });
    if (odgovor.status === 401) {
      obradiIstekluSesiju();
      return;
    }
    if (!odgovor.ok) return;
    const lista = await odgovor.json();
    neprocitanoUkupno.value = Array.isArray(lista)
      ? lista.reduce((zbir, r) => zbir + (r.neprocitane || 0), 0)
      : 0;
  } catch {
    // Backend trenutno nije dostupan
  }
}

function idiNaDashboard() {
  aktivniTab.value = "dashboard";
  samoMojiOglasi.value = false;
}

async function idiNaKategorije() {
  aktivniTab.value = "dashboard";
  await nextTick();
  oglasiPregledRef.value?.fokusirajPretragu();
}

function idiNaMojeObjave() {
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se za pregled svojih objava.", "greska");
    return;
  }
  aktivniTab.value = "moje_objave";
  samoMojiOglasi.value = true;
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

function idiNaPoruke() {
  odabraniOglas.value = null;
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se da vidiš svoje poruke.", "greska");
    return;
  }
  aktivniTab.value = "poruke";
}

function idiNaPrijave() {
  aktivniTab.value = "prijave";
  samoMojiOglasi.value = false;
  adminPanelRef.value?.osvjeziAdmin();
}

function zapocniPorukuZaOglas(oglas) {
  if (!oglas) return;
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se da bi poslao poruku.", "greska");
    return;
  }
  if (jeMojOglas(oglas)) {
    prikaziObavijest(
      "To je tvoj oglas. Poruke od zainteresovanih stižu ti u Poruke.",
      "greska"
    );
    return;
  }
  if (!oglas.korisnik_id) {
    prikaziObavijest("Ovaj oglas nema vlasnika kojem se može pisati.", "greska");
    return;
  }

  pocetniRazgovorOglas.value = { ...oglas, _ts: Date.now() };
  odabraniOglas.value = null;
  aktivniTab.value = "poruke";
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

async function kopirajLinkOglasa(oglas) {
  if (!oglas) return;
  const link = `${window.location.origin}/?oglas=${oglas.id}`;
  try {
    await navigator.clipboard.writeText(link);
    prikaziObavijest("Link oglasa je kopiran!", "uspjeh");
  } catch {
    prikaziObavijest(`Link: ${link}`, "uspjeh");
  }
}

// ================= CRUD OGLASA I AUTH =================
function otvoriModelNovogOglasa() {
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se kako bi objavio oglas.", "greska");
    return;
  }
  oglasZaUredjivanje.value = null;
  otvorenFormaModel.value = true;
}

function otvoriModelUredjivanja(oglas) {
  if (!imaPravoNaOglas(oglas)) {
    prikaziObavijest("Nemaš dozvolu za uređivanje ovog oglasa.", "greska");
    return;
  }
  odabraniOglas.value = null;
  oglasZaUredjivanje.value = oglas;
  otvorenFormaModel.value = true;
}

function rukujSpremljenimOglasom({ oglas, jeUredjivanje }) {
  ocistiGreskuSlike(oglas.id);
  if (jeUredjivanje) {
    const indeks = oglasi.value.findIndex((o) => o.id === oglas.id);
    if (indeks !== -1) {
      oglasi.value[indeks] = oglas;
    }
    if (odabraniOglas.value?.id === oglas.id) {
      odabraniOglas.value = oglas;
    }
    prikaziObavijest("Oglas je uspješno ažuriran!", "uspjeh");
  } else {
    oglasi.value.unshift(oglas);
    prikaziObavijest("Oglas je uspješno objavljen!", "uspjeh");
  }
  oglasZaUredjivanje.value = null;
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
    ocistiPosljednjuSesiju();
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
  } catch {
    greska.value =
      "Nije moguće dohvatiti oglase. Provjeri radi li backend na portu 8000.";
  } finally {
    ucitavanje.value = false;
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
    favoriti.value = favoriti.value.filter((favId) => favId !== id);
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

function azurirajProsjekOcjena(podaci) {
  oglasi.value.forEach((o) => {
    if (o.korisnik_id === podaci.korisnik_id) {
      o.autor_prosjek = podaci.autor_prosjek;
      o.autor_broj_ocjena = podaci.autor_broj_ocjena;
    }
  });
}

function otvoriPrijavuOglasa() {
  if (!trenutniKorisnik.value) {
    otvoriAuth("prijava");
    prikaziObavijest("Prijavi se da bi prijavio oglas.", "greska");
    return;
  }
  otvorenaPrijavaModel.value = true;
}

// ================= FAVORITI =================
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
    const odgovor = await fetch(`${API_BASE}/favoriti`, {
      headers: authZaglavlja(),
    });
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
    prikaziObavijest(
      bioFavorit ? "Uklonjeno iz favorita." : "Sačuvano u favorite ❤️",
      "uspjeh"
    );
  } catch {
    favoriti.value = prije;
    prikaziObavijest("Favorit nije sačuvan.", "greska");
  }
}

// ================= STATISTIKE, FILTERI I HERO =================
const kvartoviZaFilter = computed(() =>
  [...new Set(oglasi.value.map(kvartOglasa))].sort((a, b) => a.localeCompare(b, "bs"))
);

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
  return oglasi.value.filter((o) => o.korisnik_id === trenutniKorisnik.value.id)
    .length;
});

const aktivniFilteri = computed(
  () =>
    pojamPretrage.value.trim() !== "" ||
    odabranaKategorija.value !== "Sve" ||
    odabraniTip.value !== "Svi" ||
    odabraniStatus.value !== "Svi" ||
    odabraniKvart.value !== "Svi" ||
    samoMojiOglasi.value
);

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
      const tekst = `${oglas.naslov} ${oglas.opis} ${oglas.lokacija} ${
        oglas.autor_ime || ""
      } ${trenutniStatus} ${stanje}`.toLowerCase();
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

// ================= SINKRONIZACIJA I LIFECYCLE =================
watch(
  () => trenutniKorisnik.value?.id,
  (noviId, stariId) => {
    dohvatiFavorite();
    if (noviId !== stariId) {
      dohvatiOglase();
    }
    if (!noviId) {
      neprocitanoUkupno.value = 0;
      pocetniRazgovorOglas.value = null;
      if (aktivniTab.value === "favoriti" || aktivniTab.value === "poruke") {
        aktivniTab.value = "dashboard";
      }
    } else {
      osvjeziNeprocitanePoruke();
    }
  },
  { immediate: true }
);

watch(jeAdmin, (admin) => {
  if (!admin) {
    otvorenePrijaveBroj.value = 0;
    if (aktivniTab.value === "prijave") {
      aktivniTab.value = "dashboard";
    }
  }
});

onMounted(() => {
  dohvatiOglase();
  dohvatiFavorite();
  osvjeziNeprocitanePoruke();
  tajmerNeprocitanih = setInterval(() => {
    if (trenutniKorisnik.value && aktivniTab.value !== "poruke") {
      osvjeziNeprocitanePoruke();
    }
  }, 5000);
  window.addEventListener("keydown", rukujTipkom);
});

onUnmounted(() => {
  if (tajmerNeprocitanih) clearInterval(tajmerNeprocitanih);
  window.removeEventListener("keydown", rukujTipkom);
});
</script>

<template>
  <div class="min-h-screen bg-slate-950 text-slate-100">
    <Navbar
      :aktivni-tab="aktivniTab"
      :trenutni-korisnik="trenutniKorisnik"
      :moji-oglasi-broj="mojiOglasiBroj"
      :favoriti-broj="favoritiBroj"
      :neprocitano-ukupno="neprocitanoUkupno"
      :je-admin="jeAdmin"
      :otvorene-prijave-broj="otvorenePrijaveBroj"
      @dashboard="idiNaDashboard"
      @kategorije="idiNaKategorije"
      @moje-objave="idiNaMojeObjave"
      @favoriti="idiNaFavorite"
      @poruke="idiNaPoruke"
      @prijave="idiNaPrijave"
      @profil="otvorenProfilId = $event"
      @auth="otvoriAuth"
      @odjava="odjaviSe"
      @novi-oglas="otvoriModelNovogOglasa"
    />

    <main class="max-w-6xl mx-auto px-4 sm:px-6 py-6">
      <PorukeSekcija
        v-if="aktivniTab === 'poruke'"
        ref="porukeSekcijaRef"
        :aktivno="aktivniTab === 'poruke'"
        :trenutni-korisnik="trenutniKorisnik"
        :pocetni-razgovor="pocetniRazgovorOglas"
        :on-istekla-sesija="obradiIstekluSesiju"
        @nazad="idiNaDashboard"
        @azuriraj-neprocitano="neprocitanoUkupno = $event"
      />

      <AdminPanel
        v-else-if="aktivniTab === 'prijave'"
        ref="adminPanelRef"
        :je-admin="jeAdmin"
        :oglasi="oglasi"
        :on-istekla-sesija="obradiIstekluSesiju"
        @otvori-oglas="odabraniOglas = $event"
        @obrisi-oglas="obrisiOglas"
        @otvori-profil="otvorenProfilId = $event"
        @osvjezi-oglase="dohvatiOglase"
        @azuriraj-otvorene-prijave="otvorenePrijaveBroj = $event"
      />

      <OglasiPregled
        v-else
        ref="oglasiPregledRef"
        :aktivni-tab="aktivniTab"
        :hero-podaci="heroPodaci"
        :aktivni-oglasi-broj="aktivniOglasiBroj"
        :besplatni-oglasi-broj="besplatniOglasiBroj"
        :razmjena-oglasi-broj="razmjenaOglasiBroj"
        :pojam-pretrage="pojamPretrage"
        :odabrana-kategorija="odabranaKategorija"
        :odabrani-tip="odabraniTip"
        :odabrani-status="odabraniStatus"
        :odabrani-kvart="odabraniKvart"
        :samo-moji-oglasi="samoMojiOglasi"
        :kvartovi-za-filter="kvartoviZaFilter"
        :aktivni-filteri="aktivniFilteri"
        :oglasi="oglasi"
        :filtrirani-oglasi="filtriraniOglasi"
        :trenutni-korisnik="trenutniKorisnik"
        :ucitavanje="ucitavanje"
        :greska="greska"
        :neispravne-slike="neispravneSlike"
        :je-favorit="jeFavorit"
        :ima-pravo-na-oglas="imaPravoNaOglas"
        @update:pojam-pretrage="pojamPretrage = $event"
        @update:odabrana-kategorija="odabranaKategorija = $event"
        @update:odabrani-tip="odabraniTip = $event"
        @update:odabrani-status="odabraniStatus = $event"
        @update:odabrani-kvart="odabraniKvart = $event"
        @update:samo-moji-oglasi="samoMojiOglasi = $event"
        @ocisti-filtere="ocistiFiltere"
        @novi-oglas="otvoriModelNovogOglasa"
        @detalji="odabraniOglas = $event"
        @favorit="prebaciFavorit"
        @profil="otvorenProfilId = $event"
        @poruka="zapocniPorukuZaOglas"
        @uredi="otvoriModelUredjivanja"
        @obrisi="obrisiOglas"
        @greska-slike="oznaciGreskuSlike"
      />
    </main>

    <OglasDetaljiModel
      :oglas="odabraniOglas"
      :trenutni-korisnik="trenutniKorisnik"
      :neispravne-slike="neispravneSlike"
      :je-favorit="jeFavorit"
      :ima-pravo-na-oglas="imaPravoNaOglas"
      :je-moj-oglas="jeMojOglas"
      :on-istekla-sesija="obradiIstekluSesiju"
      @zatvori="odabraniOglas = null"
      @greska-slike="oznaciGreskuSlike"
      @otvori-profil="otvorenProfilId = $event"
      @otvori-auth="otvoriAuth"
      @otvori-prijavu="otvoriPrijavuOglasa"
      @kopiraj-kontakt="kopirajKontakt"
      @favorit="prebaciFavorit"
      @poruka="zapocniPorukuZaOglas"
      @uredi="otvoriModelUredjivanja"
      @obrisi="obrisiOglas"
      @azuriran-prosjek="azurirajProsjekOcjena"
      @kopiraj-link="kopirajLinkOglasa"
    />

    <OglasFormaModel
      :otvoren="otvorenFormaModel"
      :oglas-za-uredjivanje="oglasZaUredjivanje"
      :on-istekla-sesija="obradiIstekluSesiju"
      @zatvori="otvorenFormaModel = false; oglasZaUredjivanje = null"
      @spremljeno="rukujSpremljenimOglasom"
    />

    <AuthModel
      :otvoren="otvorenAuthModel"
      :pocetni-nacin="authNacin"
      :vanjska-greska="authVanjskaGreska"
      @zatvori="otvorenAuthModel = false"
    />

    <ProfilModel
      :korisnik-id="otvorenProfilId"
      :oglasi="oglasi"
      :neispravne-slike="neispravneSlike"
      @zatvori="otvorenProfilId = null"
      @otvori-oglas="odabraniOglas = $event"
    />

    <PrijavaOglasaModel
      :otvoren="otvorenaPrijavaModel"
      :oglas="odabraniOglas"
      :on-istekla-sesija="obradiIstekluSesiju"
      @zatvori="otvorenaPrijavaModal = false"
      @prijavljeno="adminPanelRef?.osvjeziAdmin()"
    />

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