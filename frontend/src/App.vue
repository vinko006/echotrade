<script setup>
import { ref, computed, onMounted, onUnmounted } from "vue";

const API_BASE = "http://127.0.0.1:8000/api";
const API_OGLASI = `${API_BASE}/oglasi`;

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

// Pretraga i filteri
const pojamPretrage = ref("");
const odabranaKategorija = ref("Sve");
const odabraniTip = ref("Svi");
const odabraniStatus = ref("Svi");
const samoMojiOglasi = ref(false);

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

// Brze statistike za Hero sekciju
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

const aktivniFilteri = computed(() => {
  return (
    pojamPretrage.value.trim() !== "" ||
    odabranaKategorija.value !== "Sve" ||
    odabraniTip.value !== "Svi" ||
    odabraniStatus.value !== "Svi" ||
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
  samoMojiOglasi.value = false;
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
      throw new Error(podaci.detail || "Greška pri brisanju oglasa.");
    }

    oglasi.value = oglasi.value.filter((oglas) => oglas.id !== id);
    prikaziObavijest("Oglas je uspješno obrisan!", "uspjeh");
  } catch (err) {
    const poruka = err.message || "Oglas nije obrisan.";
    greska.value = poruka;
    prikaziObavijest(poruka, "greska");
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
    <!-- Ljepljiva navigacijska traka -->
    <header class="sticky top-0 z-30 border-b border-slate-800/90 bg-slate-950/85 backdrop-blur-md">
      <div class="max-w-5xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-3">
          <div class="w-9 h-9 rounded-xl bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400 font-bold text-sm">
            ⇄
          </div>
          <div>
            <div class="flex items-center gap-2">
              <h1 class="text-lg sm:text-xl font-bold tracking-tight text-white">
                Echo<span class="text-emerald-400">Trade</span>
              </h1>
              <span class="hidden sm:inline-block text-[11px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700/80">
                Mostar
              </span>
            </div>
            <p class="text-xs text-slate-400 hidden sm:block">Lokalna razmjena i poklanjanje</p>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-2 sm:gap-3">
          <template v-if="trenutniKorisnik">
            <div class="text-xs bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg flex items-center gap-1.5">
              <span class="text-slate-400 hidden md:inline">Prijavljen:</span>
              <span class="font-semibold text-white">{{ trenutniKorisnik.korisnicko_ime }}</span>
              <span
                class="px-2 py-0.5 rounded-full text-[11px] font-medium"
                :class="
                  trenutniKorisnik.uloga === 'admin'
                    ? 'bg-amber-500/20 text-amber-300'
                    : 'bg-sky-500/20 text-sky-300'
                "
              >
                {{ trenutniKorisnik.uloga }}
              </span>
            </div>

            <button
              @click="odjaviSe"
              class="bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs sm:text-sm font-medium px-3 py-2 rounded-lg transition cursor-pointer"
            >
              Odjava
            </button>
          </template>

          <template v-else>
            <button
              @click="otvoriAuth('prijava')"
              class="bg-slate-800 hover:bg-slate-700 text-slate-100 text-xs sm:text-sm font-medium px-3 py-2 rounded-lg transition cursor-pointer"
            >
              Prijava
            </button>
            <button
              @click="otvoriAuth('registracija')"
              class="bg-slate-900 hover:bg-slate-800 border border-slate-700 text-emerald-300 text-xs sm:text-sm font-medium px-3 py-2 rounded-lg transition cursor-pointer"
            >
              Registracija
            </button>
          </template>

          <button
            @click="otvoriModalNovogOglasa"
            class="bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs sm:text-sm font-semibold px-3.5 py-2 rounded-lg shadow-sm shadow-emerald-500/20 transition cursor-pointer"
          >
            + Objavi oglas
          </button>
        </div>
      </div>
    </header>

    <main class="max-w-5xl mx-auto px-4 sm:px-6 py-6">
      <!-- Hero sekcija i brze kategorije -->
      <section class="relative overflow-hidden rounded-2xl border border-slate-800 bg-gradient-to-br from-emerald-500/10 via-slate-900 to-slate-900 p-5 sm:p-6 mb-6">
        <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div class="max-w-xl">
            <span class="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 px-2.5 py-1 rounded-full mb-3">
              Zajednica u Mostaru
            </span>
            <h2 class="text-2xl sm:text-3xl font-bold tracking-tight text-white mb-2">
              Pokloni višak ili zamijeni ono što ti treba
            </h2>
            <p class="text-sm text-slate-300 leading-relaxed">
              Pronađi knjige za faks, opremu, namještaj ili sitnice u svom kvartu — brzo, jednostavno i bez posrednika.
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
      <section class="bg-slate-900/70 border border-slate-800 rounded-xl p-4 mb-6">
        <div class="grid grid-cols-1 md:grid-cols-12 gap-3 items-center">
          <div class="md:col-span-4">
            <input
              v-model="pojamPretrage"
              type="text"
              placeholder="Pretraži po naslovu, opisu, lokaciji ili autoru..."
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

          <div class="md:col-span-3">
            <select
              v-model="odabraniStatus"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            >
              <option value="Svi">Svi statusi</option>
              <option value="Aktivan">Aktivan</option>
              <option value="Završeno">Završeno</option>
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
        Trenutno nema objavljenih oglasa. Klikni na <strong>+ Objavi oglas</strong> i dodaj prvi!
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
          class="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col justify-between gap-3"
        >
          <div>
            <img
              v-if="oglas.slika_url && !neispravneSlike[oglas.id]"
              :src="oglas.slika_url"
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

            <h2 class="text-lg font-semibold text-white mb-1">{{ oglas.naslov }}</h2>
            <p class="text-sm text-slate-300 mb-2">{{ oglas.opis }}</p>

            <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span class="text-emerald-400/90">
                Objavio: <strong class="font-medium">{{ oglas.autor_ime || "Korisnik" }}</strong>
              </span>
              <span class="text-slate-400">
                Stanje: <strong class="text-slate-200 font-medium">{{ oglas.stanje || "Korišteno" }}</strong>
              </span>
            </div>
          </div>

          <div class="border-t border-slate-800 pt-3 text-xs text-slate-400 flex items-center justify-between gap-2">
            <span>{{ oglas.lokacija }}</span>
            <div class="flex items-center gap-3">
              <span class="text-slate-200 font-medium">{{ oglas.kontakt }}</span>
              <template v-if="imaPravoNaOglas(oglas)">
                <button
                  @click="otvoriModalUredjivanja(oglas)"
                  class="text-amber-300 hover:text-amber-200 font-medium cursor-pointer"
                >
                  Uredi
                </button>
                <button
                  @click="obrisiOglas(oglas.id)"
                  class="text-red-400 hover:text-red-300 font-medium cursor-pointer"
                >
                  Obriši
                </button>
              </template>
            </div>
          </div>
        </article>
      </div>
    </main>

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
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs text-slate-400 mb-1">Lokacija (Mostar)</label>
              <input
                v-model="formaOglasa.lokacija"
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