<script setup>
import { ref, computed, onMounted, onUnmounted } from "vue";

const API_BASE = "http://127.0.0.1:8000/api";
const API_OGLASI = `${API_BASE}/oglasi`;

const oglasi = ref([]);
const ucitavanje = ref(false);
const greska = ref("");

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
const uredjivanjeId = ref(null); // null = novi oglas, broj = ID oglasa koji uređujemo
const formaOglasa = ref({
  naslov: "",
  opis: "",
  kategorija: "Dom i namještaj",
  tip: "Besplatno",
  lokacija: "Mostar - Centar",
  kontakt: "",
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
  localStorage.removeItem("echotrade_token");
  localStorage.removeItem("echotrade_korisnik");
}

function imaPravoNaOglas(oglas) {
  if (!trenutniKorisnik.value) return false;
  if (trenutniKorisnik.value.uloga === "admin") return true;
  return oglas.korisnik_id === trenutniKorisnik.value.id;
}

function resetirajFormu() {
  uredjivanjeId.value = null;
  formaOglasa.value = {
    naslov: "",
    opis: "",
    kategorija: "Dom i namještaj",
    tip: "Besplatno",
    lokacija: "Mostar - Centar",
    kontakt: "",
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
    lokacija: oglas.lokacija,
    kontakt: oglas.kontakt,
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
        ? `Dobrodošao, ${podaci.korisnik.korisnicko_ime}!`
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
  <div class="min-h-screen bg-slate-950 text-slate-100 p-6">
    <div class="max-w-5xl mx-auto">
      <!-- Zaglavlje -->
      <header class="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4 mb-6">
        <div>
          <h1 class="text-2xl font-bold text-emerald-400">EchoTrade</h1>
          <p class="text-sm text-slate-400">Lokalna razmjena i poklanjanje u Mostaru</p>
        </div>

        <div class="flex flex-wrap items-center gap-3">
          <template v-if="trenutniKorisnik">
            <div class="text-xs bg-slate-900 border border-slate-800 px-3 py-2 rounded-lg">
              <span class="text-slate-400">Prijavljen: </span>
              <span class="font-semibold text-white">{{ trenutniKorisnik.korisnicko_ime }}</span>
              <span
                class="ml-2 px-2 py-0.5 rounded-full text-[11px] font-medium"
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
              class="bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-medium px-3.5 py-2 rounded-lg cursor-pointer"
            >
              Odjava
            </button>
          </template>

          <template v-else>
            <button
              @click="otvoriAuth('prijava')"
              class="bg-slate-800 hover:bg-slate-700 text-slate-100 text-sm font-medium px-3.5 py-2 rounded-lg cursor-pointer"
            >
              Prijava
            </button>
            <button
              @click="otvoriAuth('registracija')"
              class="bg-slate-900 hover:bg-slate-800 border border-slate-700 text-emerald-300 text-sm font-medium px-3.5 py-2 rounded-lg cursor-pointer"
            >
              Registracija
            </button>
          </template>

          <button
            @click="otvoriModalNovogOglasa"
            class="bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-semibold px-4 py-2 rounded-lg cursor-pointer"
          >
            + Objavi oglas
          </button>
        </div>
      </header>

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

      <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <article
          v-for="oglas in oglasi"
          :key="oglas.id"
          class="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col justify-between gap-3"
        >
          <div>
            <div class="flex items-center justify-between gap-2 mb-2">
              <span class="text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 font-medium">
                {{ oglas.tip }}
              </span>
              <span class="text-xs text-slate-400">{{ oglas.kategorija }}</span>
            </div>
            <h2 class="text-lg font-semibold text-white mb-1">{{ oglas.naslov }}</h2>
            <p class="text-sm text-slate-300 mb-2">{{ oglas.opis }}</p>
            <p class="text-xs text-emerald-400/90">
              Objavio: <span class="font-medium">{{ oglas.autor_ime || "Korisnik" }}</span>
            </p>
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
      <div class="bg-slate-900 border border-slate-700 rounded-xl w-full max-w-md p-6">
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

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs text-slate-400 mb-1">Kategorija</label>
              <select
                v-model="formaOglasa.kategorija"
                class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
              >
                <option>Dom i namještaj</option>
                <option>Elektronika</option>
                <option>Knjige i faks</option>
                <option>Odjeća i obuća</option>
                <option>Ostalo</option>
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
          </div>

          <div>
            <label class="block text-xs text-slate-400 mb-1">Lokacija (Mostar)</label>
            <input
              v-model="formaOglasa.lokacija"
              type="text"
              required
              placeholder="npr. Mostar - Centar, Rondo, Bijeli Brijeg..."
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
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