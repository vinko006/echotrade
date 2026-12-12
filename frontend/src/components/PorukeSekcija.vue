<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from "vue";
import {
  API_BASE,
  authZaglavlja,
  formatirajDatum,
  prikaziObavijest,
} from "../composables/useEchoTradeApi";

const props = defineProps({
  aktivno: { type: Boolean, required: true },
  trenutniKorisnik: { type: Object, default: null },
  pocetniRazgovor: { type: Object, default: null },
  onIsteklaSesija: { type: Function, required: true },
});

const emit = defineEmits(["nazad", "azuriraj-neprocitano"]);

const razgovori = ref([]);
const odabraniRazgovorKljuc = ref(null);
const aktivnePoruke = ref([]);
const novaPorukaTekst = ref("");
const slanjePoruke = ref(false);
const porukeKontejnerRef = ref(null);
let tajmerPoruka = null;

function kljucRazgovora(oglasId, sugovornikId) {
  return `${oglasId}-${sugovornikId}`;
}

const aktivniRazgovor = computed(
  () =>
    razgovori.value.find((r) => r.kljuc === odabraniRazgovorKljuc.value) ||
    razgovori.value[0] ||
    null
);

watch(
  razgovori,
  (lista) => {
    const ukupno = lista.reduce((zbir, r) => zbir + (r.neprocitane || 0), 0);
    emit("azuriraj-neprocitano", ukupno);
  },
  { deep: true, immediate: true }
);

function osigurajPocetniRazgovor(oglas) {
  if (!oglas || !oglas.korisnik_id || !props.trenutniKorisnik) return;
  const kljuc = kljucRazgovora(oglas.id, oglas.korisnik_id);
  if (!razgovori.value.some((r) => r.kljuc === kljuc)) {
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
  novaPorukaTekst.value = "";
}

async function skrolajNaDnoPoruka() {
  await nextTick();
  const el = porukeKontejnerRef.value;
  if (el) el.scrollTop = el.scrollHeight;
}

async function dohvatiRazgovore() {
  if (!props.trenutniKorisnik) return;
  try {
    const odgovor = await fetch(`${API_BASE}/razgovori`, {
      headers: authZaglavlja(),
    });
    if (odgovor.status === 401) {
      props.onIsteklaSesija();
      return;
    }
    if (!odgovor.ok) return;
    const saServera = (await odgovor.json()).map((r) => ({
      ...r,
      kljuc: kljucRazgovora(r.oglas_id, r.sugovornik_id),
    }));
    const lokalniNovi = razgovori.value.filter(
      (r) => !r.zadnja_poruka && !saServera.some((s) => s.kljuc === r.kljuc)
    );
    saServera.forEach((r) => {
      if (props.aktivno && r.kljuc === aktivniRazgovor.value?.kljuc) {
        r.neprocitane = 0;
      }
    });
    razgovori.value = [...lokalniNovi, ...saServera];
    if (props.pocetniRazgovor) {
      osigurajPocetniRazgovor(props.pocetniRazgovor);
    }
  } catch {
    // Backend trenutno nije dostupan
  }
}

async function dohvatiPorukeRazgovora({ skrolaj = false } = {}) {
  const razgovor = aktivniRazgovor.value;
  if (!razgovor || !props.trenutniKorisnik) {
    aktivnePoruke.value = [];
    return;
  }
  try {
    const odgovor = await fetch(
      `${API_BASE}/razgovori/${razgovor.oglas_id}/${razgovor.sugovornik_id}`,
      { headers: authZaglavlja() }
    );
    if (odgovor.status === 401) {
      props.onIsteklaSesija();
      return;
    }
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

function odaberiRazgovor(razgovor) {
  odabraniRazgovorKljuc.value = razgovor.kljuc;
}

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
      if (odgovor.status === 401) props.onIsteklaSesija();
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

watch(
  () => props.pocetniRazgovor,
  (oglas) => {
    osigurajPocetniRazgovor(oglas);
  },
  { immediate: true }
);

watch(
  () => aktivniRazgovor.value?.kljuc,
  () => {
    aktivnePoruke.value = [];
    if (props.aktivno) dohvatiPorukeRazgovora({ skrolaj: true });
  }
);

watch(
  () => props.aktivno,
  (akt) => {
    if (akt) {
      osigurajPocetniRazgovor(props.pocetniRazgovor);
      dohvatiRazgovore().then(() => {
        dohvatiPorukeRazgovora({ skrolaj: true });
      });
    }
  },
  { immediate: true }
);

watch(
  () => props.trenutniKorisnik?.id,
  (noviId) => {
    razgovori.value = [];
    aktivnePoruke.value = [];
    odabraniRazgovorKljuc.value = null;
    if (noviId) {
      dohvatiRazgovore().then(() => {
        if (props.aktivno && props.pocetniRazgovor) {
          osigurajPocetniRazgovor(props.pocetniRazgovor);
        }
      });
    }
  },
  { immediate: true }
);

onMounted(() => {
  tajmerPoruka = setInterval(() => {
    if (!props.trenutniKorisnik) return;
    dohvatiRazgovore();
    if (props.aktivno) dohvatiPorukeRazgovora();
  }, 5000);
});

onUnmounted(() => {
  if (tajmerPoruka) clearInterval(tajmerPoruka);
});
</script>

<template>
  <section class="space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="text-2xl font-bold text-white">Poruke</h2>
        <p class="text-sm text-slate-400">Tvoji razgovori s drugim korisnicima o oglasima</p>
      </div>
      <button
        type="button"
        @click="$emit('nazad')"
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
        @click="$emit('nazad')"
        class="mt-2 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-sm font-semibold transition cursor-pointer"
      >
        Pregledaj oglase
      </button>
    </div>

    <div v-else class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <div class="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-xl p-3 space-y-2 max-h-128 overflow-y-auto">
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
                <p class="whitespace-pre-line wrap-break-words">{{ m.tekst }}</p>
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
</template>