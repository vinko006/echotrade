<script setup>
import { ref } from "vue";
import { kategorije, slikaOglasa } from "../composables/useEchoTradeApi";

defineProps({
  aktivniTab: { type: String, required: true },
  heroPodaci: { type: Object, required: true },
  aktivniOglasiBroj: { type: Number, required: true },
  besplatniOglasiBroj: { type: Number, required: true },
  razmjenaOglasiBroj: { type: Number, required: true },
  pojamPretrage: { type: String, required: true },
  odabranaKategorija: { type: String, required: true },
  odabraniTip: { type: String, required: true },
  odabraniStatus: { type: String, required: true },
  odabraniKvart: { type: String, required: true },
  samoMojiOglasi: { type: Boolean, required: true },
  kvartoviZaFilter: { type: Array, required: true },
  aktivniFilteri: { type: Boolean, required: true },
  oglasi: { type: Array, required: true },
  filtriraniOglasi: { type: Array, required: true },
  trenutniKorisnik: { type: Object, default: null },
  ucitavanje: { type: Boolean, default: false },
  greska: { type: String, default: "" },
  neispravneSlike: { type: Object, default: () => ({}) },
  jeFavorit: { type: Function, required: true },
  imaPravoNaOglas: { type: Function, required: true },
});

defineEmits([
  "update:pojamPretrage",
  "update:odabranaKategorija",
  "update:odabraniTip",
  "update:odabraniStatus",
  "update:odabraniKvart",
  "update:samoMojiOglasi",
  "ocisti-filtere",
  "novi-oglas",
  "detalji",
  "favorit",
  "profil",
  "poruka",
  "uredi",
  "obrisi",
  "greska-slike",
]);

const inputPretrageRef = ref(null);
const sekcijaPretrageRef = ref(null);

defineExpose({
  fokusirajPretragu() {
    sekcijaPretrageRef.value?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    inputPretrageRef.value?.focus();
  },
});
</script>

<template>
  <div>
    <section class="relative overflow-hidden rounded-2xl border border-slate-800 bg-linear-to-br from-emerald-500/10 via-slate-900 to-slate-900 p-5 sm:p-6 mb-6">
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

      <div class="mt-5 pt-4 border-t border-slate-800/80 flex items-center gap-2 overflow-x-auto pb-1">
        <button
          type="button"
          @click="$emit('update:odabranaKategorija', 'Sve')"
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
          @click="$emit('update:odabranaKategorija', kat)"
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

    <section
      ref="sekcijaPretrageRef"
      class="bg-slate-900/70 border border-slate-800 rounded-xl p-4 mb-6"
    >
      <div class="grid grid-cols-1 md:grid-cols-12 gap-3 items-center">
        <div class="md:col-span-3">
          <input
            ref="inputPretrageRef"
            :value="pojamPretrage"
            @input="$emit('update:pojamPretrage', $event.target.value)"
            type="text"
            placeholder="Pretraži predmete u Mostaru..."
            class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white placeholder-slate-400"
          />
        </div>

        <div class="md:col-span-3">
          <select
            :value="odabranaKategorija"
            @change="$emit('update:odabranaKategorija', $event.target.value)"
            class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
          >
            <option value="Sve">Sve kategorije</option>
            <option v-for="kat in kategorije" :key="kat" :value="kat">{{ kat }}</option>
          </select>
        </div>

        <div class="md:col-span-2">
          <select
            :value="odabraniTip"
            @change="$emit('update:odabraniTip', $event.target.value)"
            class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
          >
            <option value="Svi">Svi tipovi</option>
            <option value="Besplatno">Besplatno</option>
            <option value="Razmjena">Razmjena</option>
          </select>
        </div>

        <div class="md:col-span-2">
          <select
            :value="odabraniStatus"
            @change="$emit('update:odabraniStatus', $event.target.value)"
            class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
          >
            <option value="Svi">Svi statusi</option>
            <option value="Aktivan">Aktivan</option>
            <option value="Završeno">Završeno</option>
          </select>
        </div>

        <div class="md:col-span-2">
          <select
            :value="odabraniKvart"
            @change="$emit('update:odabraniKvart', $event.target.value)"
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
              :checked="samoMojiOglasi"
              @change="$emit('update:samoMojiOglasi', $event.target.checked)"
              type="checkbox"
              class="rounded border-slate-600 bg-slate-800 text-emerald-500 cursor-pointer"
            />
            <span>Samo moji oglasi</span>
          </label>
        </div>

        <button
          v-if="aktivniFilteri"
          type="button"
          @click="$emit('ocisti-filtere')"
          class="text-emerald-400 hover:text-emerald-300 font-medium transition cursor-pointer"
        >
          Očisti filtere
        </button>
      </div>
    </section>

    <div
      v-if="greska"
      class="mb-4 rounded-lg bg-red-950/60 border border-red-700 px-4 py-3 text-sm text-red-200"
    >
      {{ greska }}
    </div>

    <div v-if="ucitavanje" class="text-slate-400">Učitavanje oglasa...</div>

    <div
      v-else-if="oglasi.length === 0"
      class="bg-slate-900 border border-slate-800 rounded-2xl p-8 text-center space-y-3"
    >
      <p class="text-base font-semibold text-white">Trenutno nema objavljenih oglasa</p>
      <p class="text-sm text-slate-400">Klikni na dugme ispod i objavi prvi oglas!</p>
      <button
        type="button"
        @click="$emit('novi-oglas')"
        class="mt-2 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-sm font-semibold transition cursor-pointer"
      >
        + Objavi oglas
      </button>
    </div>

    <div
      v-else-if="filtriraniOglasi.length === 0"
      class="bg-slate-900 border border-slate-800 rounded-2xl p-8 text-center space-y-3"
    >
      <p class="text-base font-semibold text-white">
        {{
          aktivniTab === "favoriti"
            ? "Još nemaš sačuvanih oglasa"
            : "Nema oglasa za odabrane filtere"
        }}
      </p>
      <p class="text-sm text-slate-400 max-w-md mx-auto">
        {{
          aktivniTab === "favoriti"
            ? "Klikni 🤍 na oglasu koji ti se sviđa da ga sačuvaš ovdje."
            : "Pokušaj promijeniti pojam pretrage ili poništiti aktivne filtere."
        }}
      </p>
      <button
        v-if="aktivniFilteri"
        type="button"
        @click="$emit('ocisti-filtere')"
        class="mt-2 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-sm font-semibold transition cursor-pointer"
      >
        Očisti sve filtere
      </button>
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <article
        v-for="oglas in filtriraniOglasi"
        :key="oglas.id"
        @click="$emit('detalji', oglas)"
        class="group bg-slate-900 hover:bg-slate-900/95 border border-slate-800 hover:border-slate-700 rounded-xl p-4 flex flex-col justify-between gap-3 transition cursor-pointer"
      >
        <div>
          <div class="relative mb-3">
            <img
              :src="slikaOglasa(oglas, neispravneSlike)"
              :alt="oglas.naslov"
              @error="$emit('greska-slike', oglas.id)"
              class="w-full h-40 object-cover rounded-lg bg-slate-800"
            />
            <button
              type="button"
              @click.stop="$emit('favorit', oglas)"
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
                @click.stop="$emit('profil', oglas.korisnik_id)"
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
              @click.stop="$emit('poruka', oglas)"
              class="px-2.5 py-1 rounded-md bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/30 text-emerald-300 font-medium transition cursor-pointer"
            >
              Poruka
            </button>
            <template v-if="imaPravoNaOglas(oglas)">
              <button
                type="button"
                @click.stop="$emit('uredi', oglas)"
                class="text-amber-300 hover:text-amber-200 font-medium cursor-pointer"
              >
                Uredi
              </button>
              <button
                type="button"
                @click.stop="$emit('obrisi', oglas.id)"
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
</template>