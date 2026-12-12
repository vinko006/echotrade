<script setup>
import { ref, watch } from "vue";
import {
  API_OGLASI,
  authZaglavlja,
  prikaziObavijest,
} from "../composables/useEchoTradeApi";

const props = defineProps({
  otvoren: { type: Boolean, required: true },
  oglas: { type: Object, default: null },
  onIsteklaSesija: { type: Function, required: true },
});

const emit = defineEmits(["zatvori", "prijavljeno"]);

const razloziPrijave = [
  "Spam",
  "Neprikladan sadržaj",
  "Prevara / sumnjiv oglas",
  "Pogrešna kategorija",
  "Ostalo",
];

const formaPrijave = ref({ razlog: "Spam", opis: "" });
const slanjePrijave = ref(false);

watch(
  () => props.otvoren,
  (jeOtvoren) => {
    if (jeOtvoren) {
      formaPrijave.value = { razlog: "Spam", opis: "" };
    }
  }
);

async function posaljiPrijavu() {
  if (!props.oglas) return;
  slanjePrijave.value = true;
  try {
    const odgovor = await fetch(`${API_OGLASI}/${props.oglas.id}/prijava`, {
      method: "POST",
      headers: authZaglavlja(),
      body: JSON.stringify(formaPrijave.value),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) props.onIsteklaSesija();
      throw new Error(podaci.detail || "Prijava nije poslana.");
    }
    prikaziObavijest("Hvala! Admin će pregledati prijavu.", "uspjeh");
    emit("prijavljeno");
    emit("zatvori");
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  } finally {
    slanjePrijave.value = false;
  }
}
</script>

<template>
  <div
    v-if="otvoren && oglas"
    @click.self="$emit('zatvori')"
    class="fixed inset-0 bg-black/75 flex items-center justify-center p-4 z-[60]"
  >
    <form
      @submit.prevent="posaljiPrijavu"
      class="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-md p-5 space-y-4"
    >
      <div>
        <h3 class="text-lg font-bold text-white">🚩 Prijavi oglas</h3>
        <p class="text-xs text-slate-400 mt-1">„{{ oglas.naslov }}“ — admin će pregledati prijavu.</p>
      </div>

      <div>
        <label class="block text-xs text-slate-400 mb-1">Razlog</label>
        <select
          v-model="formaPrijave.razlog"
          class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
        >
          <option v-for="r in razloziPrijave" :key="r" :value="r">{{ r }}</option>
        </select>
      </div>

      <div>
        <label class="block text-xs text-slate-400 mb-1">Dodatni opis (opcionalno)</label>
        <textarea
          v-model="formaPrijave.opis"
          rows="3"
          maxlength="500"
          placeholder="Šta nije u redu s ovim oglasom?"
          class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white placeholder-slate-500"
        ></textarea>
      </div>

      <div class="flex justify-end gap-2">
        <button
          type="button"
          @click="$emit('zatvori')"
          class="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm text-slate-200 cursor-pointer"
        >
          Odustani
        </button>
        <button
          type="submit"
          :disabled="slanjePrijave"
          class="px-4 py-2 rounded-lg bg-red-500 hover:bg-red-400 disabled:opacity-50 text-sm font-semibold text-white cursor-pointer"
        >
          {{ slanjePrijave ? "Slanje..." : "Pošalji prijavu" }}
        </button>
      </div>
    </form>
  </div>
</template>