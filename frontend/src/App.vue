<script setup>
import { ref, onMounted, onUnmounted } from "vue";

const API_URL = "http://127.0.0.1:8000/api/oglasi";

const oglasi = ref([]);
const ucitavanje = ref(false);
const greska = ref("");
const otvorenModal = ref(false);
const spremanje = ref(false);

const noviOglas = ref({
  naslov: "",
  opis: "",
  kategorija: "Dom i namještaj",
  tip: "Besplatno",
  lokacija: "Mostar - Centar",
  kontakt: "",
});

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

function resetirajFormu() {
  noviOglas.value = {
    naslov: "",
    opis: "",
    kategorija: "Dom i namještaj",
    tip: "Besplatno",
    lokacija: "Mostar - Centar",
    kontakt: "",
  };
}

function zatvoriModal() {
  otvorenModal.value = false;
}

function rukujTipkom(e) {
  if (e.key === "Escape" && otvorenModal.value) {
    zatvoriModal();
  }
}

async function dohvatiOglase() {
  ucitavanje.value = true;
  greska.value = "";
  try {
    const odgovor = await fetch(API_URL);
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
  try {
    const odgovor = await fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(noviOglas.value),
    });

    if (!odgovor.ok) {
      throw new Error("Greška pri spremanju oglasa.");
    }

    const kreirani = await odgovor.json();
    oglasi.value.unshift(kreirani);

    resetirajFormu();
    zatvoriModal();
    prikaziObavijest("Oglas je uspješno objavljen!", "uspjeh");
  } catch (err) {
    const poruka = "Oglas nije spremljen. Provjeri sva polja i vezu s backendom.";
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
    const odgovor = await fetch(`${API_URL}/${id}`, {
      method: "DELETE",
    });

    if (!odgovor.ok) {
      throw new Error("Greška pri brisanju oglasa.");
    }

    oglasi.value = oglasi.value.filter((oglas) => oglas.id !== id);
    prikaziObavijest("Oglas je uspješno obrisan!", "uspjeh");
  } catch (err) {
    const poruka = "Oglas nije obrisan. Provjeri vezu s backendom.";
    greska.value = poruka;
    prikaziObavijest(poruka, "greska");
  }
}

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
      <header class="flex items-center justify-between border-b border-slate-800 pb-4 mb-6">
        <div>
          <h1 class="text-2xl font-bold text-emerald-400">EchoTrade</h1>
          <p class="text-sm text-slate-400">Lokalna razmjena i poklanjanje u Mostaru</p>
        </div>
        <button
          @click="otvorenModal = true"
          class="bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-semibold px-4 py-2 rounded-lg cursor-pointer"
        >
          + Objavi oglas
        </button>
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
            <p class="text-sm text-slate-300">{{ oglas.opis }}</p>
          </div>

          <div class="border-t border-slate-800 pt-3 text-xs text-slate-400 flex items-center justify-between gap-2">
            <span>{{ oglas.lokacija }}</span>
            <div class="flex items-center gap-3">
              <span class="text-slate-200 font-medium">{{ oglas.kontakt }}</span>
              <button
                @click="obrisiOglas(oglas.id)"
                class="text-red-400 hover:text-red-300 font-medium cursor-pointer"
              >
                Obriši
              </button>
            </div>
          </div>
        </article>
      </div>
    </div>

    <!-- Modal za objavu novog oglasa -->
    <div
      v-if="otvorenModal"
      @click.self="zatvoriModal"
      class="fixed inset-0 bg-black/70 flex items-center justify-center p-4 z-50"
    >
      <div class="bg-slate-900 border border-slate-700 rounded-xl w-full max-w-md p-6">
        <h2 class="text-xl font-bold text-white mb-4">Novi oglas</h2>

        <form @submit.prevent="spremiOglas" class="space-y-3">
          <div>
            <label class="block text-xs text-slate-400 mb-1">Naslov</label>
            <input
              v-model="noviOglas.naslov"
              type="text"
              required
              placeholder="npr. Stolna lampa"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label class="block text-xs text-slate-400 mb-1">Opis</label>
            <textarea
              v-model="noviOglas.opis"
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
                v-model="noviOglas.kategorija"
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
                v-model="noviOglas.tip"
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
              v-model="noviOglas.lokacija"
              type="text"
              required
              placeholder="npr. Mostar - Centar, Rondo, Bijeli Brijeg..."
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label class="block text-xs text-slate-400 mb-1">Kontakt</label>
            <input
              v-model="noviOglas.kontakt"
              type="text"
              required
              placeholder="npr. 063 123 456 ili @korisnik"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
          </div>

          <div class="flex justify-end gap-2 pt-3">
            <button
              type="button"
              @click="zatvoriModal"
              class="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm text-slate-300 cursor-pointer"
            >
              Odustani
            </button>
            <button
              type="submit"
              :disabled="spremanje"
              class="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-semibold text-sm cursor-pointer disabled:opacity-50"
            >
              {{ spremanje ? "Spremanje..." : "Objavi" }}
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