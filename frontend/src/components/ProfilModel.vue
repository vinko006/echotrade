<script setup>
import { ref, computed, watch } from "vue";
import {
  API_BASE,
  formatirajDatum,
  prikaziObavijest,
  slikaOglasa,
} from "../composables/useEchoTradeApi";

const props = defineProps({
  korisnikId: { type: Number, default: null },
  oglasi: { type: Array, required: true },
  neispravneSlike: { type: Object, default: () => ({}) },
});

const emit = defineEmits(["zatvori", "otvori-oglas"]);

const profilKorisnika = ref(null);
const ocjeneProfila = ref([]);

watch(
  () => props.korisnikId,
  async (id) => {
    if (!id) {
      profilKorisnika.value = null;
      ocjeneProfila.value = [];
      return;
    }
    profilKorisnika.value = { id, ucitava: true };
    ocjeneProfila.value = [];
    try {
      const [odgovorProfil, odgovorOcjene] = await Promise.all([
        fetch(`${API_BASE}/korisnici/${id}/profil`),
        fetch(`${API_BASE}/korisnici/${id}/ocjene`),
      ]);
      if (!odgovorProfil.ok) throw new Error("Profil nije pronađen.");
      profilKorisnika.value = await odgovorProfil.json();
      ocjeneProfila.value = odgovorOcjene.ok
        ? (await odgovorOcjene.json()).lista
        : [];
    } catch (err) {
      profilKorisnika.value = null;
      prikaziObavijest(err.message, "greska");
      emit("zatvori");
    }
  },
  { immediate: true }
);

const oglasiProfila = computed(() =>
  profilKorisnika.value && !profilKorisnika.value.ucitava
    ? props.oglasi.filter((o) => o.korisnik_id === profilKorisnika.value.id)
    : []
);

function otvoriOglasIzProfila(oglas) {
  emit("zatvori");
  emit("otvori-oglas", oglas);
}
</script>

<template>
  <div
    v-if="profilKorisnika"
    @click.self="$emit('zatvori')"
    class="fixed inset-0 bg-black/75 flex items-center justify-center p-4 z-[55]"
  >
    <div class="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-lg p-5 sm:p-6 max-h-[90vh] overflow-y-auto space-y-5">
      <div v-if="profilKorisnika.ucitava" class="text-sm text-slate-400 py-8 text-center">
        Učitavanje profila...
      </div>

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
            @click="$emit('zatvori')"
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
              <img :src="slikaOglasa(o, neispravneSlike)" alt="" class="w-12 h-12 rounded-md object-cover bg-slate-800 shrink-0" />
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
</template>