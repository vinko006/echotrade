<script setup>
import { ref, computed, watch } from "vue";
import {
  API_BASE,
  authZaglavlja,
  formatirajDatum,
  prikaziObavijest,
} from "../composables/useEchoTradeApi";

const props = defineProps({
  jeAdmin: { type: Boolean, required: true },
  oglasi: { type: Array, required: true },
  onIsteklaSesija: { type: Function, required: true },
});

const emit = defineEmits([
  "otvori-oglas",
  "obrisi-oglas",
  "otvori-profil",
  "osvjezi-oglase",
  "azuriraj-otvorene-prijave",
]);

const adminPodtab = ref("prijave");
const adminStatistika = ref(null);
const adminKorisnici = ref([]);
const prijave = ref([]);
const ucitavanjePrijava = ref(false);
const prijaveGreska = ref("");

const otvorenePrijaveBroj = computed(
  () => prijave.value.filter((p) => p.status === "Otvorena").length
);

watch(
  otvorenePrijaveBroj,
  (broj) => {
    emit("azuriraj-otvorene-prijave", broj);
  },
  { immediate: true }
);

async function dohvatiPrijave() {
  if (!props.jeAdmin) return;
  ucitavanjePrijava.value = true;
  prijaveGreska.value = "";
  try {
    const odgovor = await fetch(`${API_BASE}/prijave`, { headers: authZaglavlja() });
    const podaci = await odgovor.json().catch(() => []);
    if (!odgovor.ok) {
      if (odgovor.status === 401) props.onIsteklaSesija();
      throw new Error(podaci.detail || "Prijave nije moguće dohvatiti.");
    }
    prijave.value = podaci;
  } catch (err) {
    prijaveGreska.value = err.message;
  } finally {
    ucitavanjePrijava.value = false;
  }
}

async function dohvatiAdminStatistiku() {
  if (!props.jeAdmin) return;
  try {
    const odgovor = await fetch(`${API_BASE}/admin/statistika`, { headers: authZaglavlja() });
    if (odgovor.ok) adminStatistika.value = await odgovor.json();
  } catch {
    // Prikazuje se samo kad radi
  }
}

async function dohvatiAdminKorisnike() {
  if (!props.jeAdmin) return;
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

async function promijeniStatusPrijave(prijava, status) {
  try {
    const odgovor = await fetch(`${API_BASE}/prijave/${prijava.id}`, {
      method: "PUT",
      headers: authZaglavlja(),
      body: JSON.stringify({ status }),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) props.onIsteklaSesija();
      throw new Error(podaci.detail || "Status prijave nije promijenjen.");
    }
    prijava.status = status;
    prikaziObavijest(`Prijava označena: ${status}`, "uspjeh");
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  }
}

async function obrisiPrijavljeniOglas(prijava) {
  emit("obrisi-oglas", prijava.oglas_id);
  await dohvatiPrijave();
}

function otvoriOglasIzPrijave(prijava) {
  const oglas = props.oglasi.find((o) => o.id === prijava.oglas_id);
  if (oglas) {
    emit("otvori-oglas", oglas);
  } else {
    prikaziObavijest("Taj oglas više ne postoji.", "greska");
  }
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
      if (odgovor.status === 401) props.onIsteklaSesija();
      throw new Error(podaci.detail || "Promjena nije uspjela.");
    }
    prikaziObavijest(
      blokiran ? `Korisnik ${ime} je blokiran.` : `Korisnik ${ime} je odblokiran.`,
      "uspjeh"
    );
    await osvjeziAdmin();
    emit("osvjezi-oglase");
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  }
}

watch(
  () => props.jeAdmin,
  (admin) => {
    if (admin) {
      osvjeziAdmin();
    } else {
      prijave.value = [];
      adminStatistika.value = null;
      adminKorisnici.value = [];
    }
  },
  { immediate: true }
);

defineExpose({ osvjeziAdmin });
</script>

<template>
  <section class="space-y-4">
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

          <div v-if="p.status === 'Otvorena'" class="flex items-center gap-2 shrink-0 text-xs flex-wrap">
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
              @click="$emit('otvori-profil', k.id)"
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
</template>