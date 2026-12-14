<script setup>
import { ref, watch } from "vue";
import {
  API_BASE,
  API_OGLASI,
  authZaglavlja,
  prikaziObavijest,
  slikaOglasa,
} from "../composables/useEchoTradeApi";

const props = defineProps({
  oglas: { type: Object, default: null },
  trenutniKorisnik: { type: Object, default: null },
  neispravneSlike: { type: Object, default: () => ({}) },
  jeFavorit: { type: Function, required: true },
  imaPravoNaOglas: { type: Function, required: true },
  jeMojOglas: { type: Function, required: true },
  onIsteklaSesija: { type: Function, required: true },
});

const emit = defineEmits([
  "zatvori",
  "greska-slike",
  "otvori-profil",
  "otvori-auth",
  "otvori-prijavu",
  "kopiraj-kontakt",
  "kopiraj-link",
  "favorit",
  "poruka",
  "uredi",
  "obrisi",
  "azuriran-prosjek",
]);

const ocjeneKorisnika = ref({ prosjek: null, broj: 0, lista: [] });
const odabranaOcjena = ref(0);
const hoverOcjena = ref(0);
const komentarOcjene = ref("");
const slanjeOcjene = ref(false);

async function dohvatiOcjeneKorisnika(oglasObj) {
  ocjeneKorisnika.value = { prosjek: null, broj: 0, lista: [] };
  if (!oglasObj?.korisnik_id) return;
  try {
    const odgovor = await fetch(`${API_BASE}/korisnici/${oglasObj.korisnik_id}/ocjene`);
    if (!odgovor.ok) return;
    ocjeneKorisnika.value = await odgovor.json();
    const moja = ocjeneKorisnika.value.lista.find(
      (o) =>
        o.oglas_id === oglasObj.id &&
        o.ocjenjivac_id === props.trenutniKorisnik?.id
    );
    if (moja) {
      odabranaOcjena.value = moja.ocjena;
      komentarOcjene.value = moja.komentar || "";
    }
  } catch {
    // Ocjene nisu ključne za prikaz oglasa
  }
}

watch(
  () => props.oglas,
  (noviOglas) => {
    odabranaOcjena.value = 0;
    hoverOcjena.value = 0;
    komentarOcjene.value = "";
    if (noviOglas) dohvatiOcjeneKorisnika(noviOglas);
  },
  { immediate: true }
);

async function posaljiOcjenu() {
  if (!props.oglas || !odabranaOcjena.value) return;
  slanjeOcjene.value = true;
  try {
    const odgovor = await fetch(`${API_OGLASI}/${props.oglas.id}/ocjena`, {
      method: "POST",
      headers: authZaglavlja(),
      body: JSON.stringify({
        ocjena: odabranaOcjena.value,
        komentar: komentarOcjene.value,
      }),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) props.onIsteklaSesija();
      throw new Error(podaci.detail || "Ocjena nije spremljena.");
    }

    emit("azuriran-prosjek", podaci);
    await dohvatiOcjeneKorisnika(props.oglas);
    prikaziObavijest("Hvala na ocjeni! ⭐", "uspjeh");
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  } finally {
    slanjeOcjene.value = false;
  }
}
</script>

<template>
  <div
    v-if="oglas"
    @click.self="$emit('zatvori')"
    class="fixed inset-0 bg-black/75 flex items-center justify-center p-4 z-50"
  >
    <div class="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-2xl p-5 sm:p-6 max-h-[90vh] overflow-y-auto">
      <div class="flex items-start justify-between gap-4 mb-4">
        <div>
          <div class="flex items-center gap-2 flex-wrap mb-2">
            <span class="text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 font-medium">
              {{ oglas.tip }}
            </span>
            <span
              class="text-xs px-2.5 py-1 rounded-full font-medium"
              :class="
                (oglas.status || 'Aktivan') === 'Završeno'
                  ? 'bg-slate-700/70 text-slate-300'
                  : 'bg-sky-500/15 text-sky-300'
              "
            >
              {{ oglas.status || "Aktivan" }}
            </span>
            <span class="text-xs px-2.5 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
              {{ oglas.kategorija }}
            </span>
          </div>
          <h2 class="text-2xl font-bold text-white">{{ oglas.naslov }}</h2>
        </div>

        <button
          type="button"
          @click="$emit('zatvori')"
          aria-label="Zatvori detalje"
          class="w-8 h-8 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 flex items-center justify-center text-sm cursor-pointer shrink-0"
        >
          ✕
        </button>
      </div>

      <img
        :src="slikaOglasa(oglas, neispravneSlike)"
        :alt="oglas.naslov"
        @error="$emit('greska-slike', oglas.id)"
        class="w-full h-64 sm:h-72 object-cover rounded-xl mb-4 bg-slate-800 border border-slate-800"
      />

      <p class="text-sm sm:text-base text-slate-200 whitespace-pre-line leading-relaxed mb-5">
        {{ oglas.opis }}
      </p>

      <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 rounded-xl bg-slate-950/60 border border-slate-800 p-3.5 mb-5 text-xs">
        <div>
          <div class="text-slate-400 mb-0.5">Objavio</div>
          <button
            type="button"
            @click="$emit('otvori-profil', oglas.korisnik_id)"
            class="text-slate-100 font-semibold hover:text-emerald-300 hover:underline cursor-pointer"
          >
            {{ oglas.autor_ime || "Korisnik" }} →
          </button>
        </div>
        <div>
          <div class="text-slate-400 mb-0.5">Stanje predmeta</div>
          <div class="text-slate-100 font-semibold">{{ oglas.stanje || "Korišteno" }}</div>
        </div>
        <div>
          <div class="text-slate-400 mb-0.5">Lokacija</div>
          <div class="text-slate-100 font-semibold">{{ oglas.lokacija }}</div>
        </div>
      </div>

      <div class="rounded-xl bg-slate-950/60 border border-slate-800 p-3.5 mb-5 text-xs space-y-3">
        <div class="flex items-start justify-between gap-2 flex-wrap">
          <div>
            <div class="text-slate-400 mb-0.5">Ocjena korisnika {{ oglas.autor_ime || "Korisnik" }}</div>
            <div v-if="ocjeneKorisnika.broj > 0" class="text-amber-300 font-semibold text-sm">
              ⭐ {{ ocjeneKorisnika.prosjek }} / 5
              <span class="text-slate-400 font-normal">({{ ocjeneKorisnika.broj }} ocjena)</span>
            </div>
            <div v-else class="text-slate-500">Još nema ocjena</div>
          </div>
          <button
            v-if="!jeMojOglas(oglas)"
            type="button"
            @click="$emit('otvori-prijavu')"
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

        <template v-if="!jeMojOglas(oglas)">
          <div
            v-if="(oglas.status || 'Aktivan') !== 'Završeno'"
            class="text-slate-500 border-t border-slate-800 pt-3"
          >
            Ocjenjivanje je moguće nakon razmjene, kad vlasnik označi oglas kao
            <strong class="text-slate-300">Završeno</strong>.
          </div>
          <div v-else-if="!trenutniKorisnik" class="text-slate-400 border-t border-slate-800 pt-3">
            <button
              type="button"
              @click="$emit('otvori-auth', 'prijava')"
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
          <template v-if="oglas.kontakt">
            <div>
              <div class="text-[11px] text-slate-400">Kontakt</div>
              <div class="text-sm font-semibold text-emerald-300">{{ oglas.kontakt }}</div>
            </div>
            <button
              type="button"
              @click="$emit('kopiraj-kontakt', oglas.kontakt)"
              class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
            >
              Kopiraj
            </button>
          </template>
          <button
            v-else
            type="button"
            @click="$emit('otvori-auth', 'prijava')"
            class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-300 transition cursor-pointer"
          >
            🔒 Prijavi se da vidiš kontakt
          </button>
          <button
            type="button"
            @click="$emit('kopiraj-link', oglas)"
            class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
          >
            Kopiraj link
          </button>
          <button
            type="button"
            @click="$emit('favorit', oglas)"
            class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
          >
            {{ jeFavorit(oglas.id) ? "❤️ Sačuvano" : "🤍 Sačuvaj" }}
          </button>
          <button
            type="button"
            @click="$emit('poruka', oglas)"
            class="px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-semibold transition cursor-pointer"
          >
            Poruka
          </button>
        </div>

        <div class="flex items-center gap-2">
          <template v-if="imaPravoNaOglas(oglas)">
            <button
              type="button"
              @click="$emit('uredi', oglas)"
              class="px-3.5 py-2 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/30 text-amber-300 text-xs sm:text-sm font-medium transition cursor-pointer"
            >
              Uredi
            </button>
            <button
              type="button"
              @click="$emit('obrisi', oglas.id)"
              class="px-3.5 py-2 rounded-lg bg-red-500/15 hover:bg-red-500/25 border border-red-500/30 text-red-300 text-xs sm:text-sm font-medium transition cursor-pointer"
            >
              Obriši
            </button>
          </template>

          <button
            type="button"
            @click="$emit('zatvori')"
            class="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs sm:text-sm font-medium text-slate-200 transition cursor-pointer"
          >
            Zatvori
          </button>
        </div>
      </div>
    </div>
  </div>
</template>