<script setup>
import { ref, computed, watch } from "vue";
import {
  API_BASE,
  prikaziObavijest,
  spremiSesiju,
} from "../composables/useEchoTradeApi";

const props = defineProps({
  otvoren: { type: Boolean, required: true },
  pocetniNacin: { type: String, default: "prijava" },
  vanjskaGreska: { type: String, default: "" },
});

const emit = defineEmits(["zatvori", "uspjesno"]);

const authNacin = ref("prijava");
const authSlanje = ref(false);
const authGreska = ref("");
const authForma = ref({
  korisnicko_ime: "",
  lozinka: "",
});

watch(
  () => [props.otvoren, props.pocetniNacin, props.vanjskaGreska],
  ([jeOtvoren, nacin, vanjska]) => {
    if (!jeOtvoren) return;
    authNacin.value = nacin || "prijava";
    authGreska.value = vanjska || "";
    authForma.value = { korisnicko_ime: "", lozinka: "" };
  },
  { immediate: true }
);

const naslovModalaAuth = computed(() =>
  authNacin.value === "prijava" ? "Prijava u EchoTrade" : "Registracija korisnika"
);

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
    authForma.value = { korisnicko_ime: "", lozinka: "" };

    const poruka =
      authNacin.value === "prijava"
        ? `Dobrodošao, ${podaci.korisnik.korisnicko_ime}!`
        : `Račun ${podaci.korisnik.korisnicko_ime} je uspješno kreiran!`;
    prikaziObavijest(poruka, "uspjeh");
    emit("uspjesno", podaci.korisnik);
    emit("zatvori");
  } catch (err) {
    authGreska.value = err.message || "Nije uspjela prijava/registracija.";
  } finally {
    authSlanje.value = false;
  }
}
</script>

<template>
  <div
    v-if="otvoren"
    @click.self="$emit('zatvori')"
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
            @click="$emit('zatvori')"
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
</template>