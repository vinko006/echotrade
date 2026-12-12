<script setup>
defineProps({
  aktivniTab: { type: String, required: true },
  trenutniKorisnik: { type: Object, default: null },
  mojiOglasiBroj: { type: Number, default: 0 },
  favoritiBroj: { type: Number, default: 0 },
  neprocitanoUkupno: { type: Number, default: 0 },
  jeAdmin: { type: Boolean, default: false },
  otvorenePrijaveBroj: { type: Number, default: 0 },
});

defineEmits([
  "dashboard",
  "kategorije",
  "moje-objave",
  "favoriti",
  "poruke",
  "prijave",
  "profil",
  "auth",
  "odjava",
  "novi-oglas",
]);
</script>

<template>
  <header class="sticky top-0 z-30 border-b border-slate-800/90 bg-slate-950/90 backdrop-blur-md">
    <div class="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
      <button
        type="button"
        @click="$emit('dashboard')"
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

      <nav class="flex items-center gap-1 sm:gap-2 overflow-x-auto">
        <button
          type="button"
          @click="$emit('dashboard')"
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
          @click="$emit('kategorije')"
          class="px-3 py-2 text-xs sm:text-sm font-medium border-b-2 border-transparent text-slate-400 hover:text-slate-200 transition whitespace-nowrap cursor-pointer"
        >
          Kategorije
        </button>

        <button
          type="button"
          @click="$emit('moje-objave')"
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
          @click="$emit('favoriti')"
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
          @click="$emit('poruke')"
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
          @click="$emit('prijave')"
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

      <div class="flex items-center gap-2 sm:gap-2.5">
        <button
          type="button"
          @click="$emit('poruke')"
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
            @click="$emit('profil', trenutniKorisnik.id)"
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
            @click="$emit('odjava')"
            class="bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium px-3 py-2 rounded-lg transition cursor-pointer"
          >
            Odjava
          </button>
        </template>

        <template v-else>
          <button
            type="button"
            @click="$emit('auth', 'prijava')"
            class="bg-slate-800 hover:bg-slate-700 text-slate-100 text-xs font-medium px-3 py-2 rounded-lg transition cursor-pointer"
          >
            Prijava
          </button>
        </template>

        <button
          type="button"
          @click="$emit('novi-oglas')"
          class="bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs sm:text-sm font-semibold px-3.5 py-2 rounded-lg transition cursor-pointer"
        >
          + Objavi
        </button>
      </div>
    </div>
  </header>
</template>