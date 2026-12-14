<script setup>
import { ref, watch } from "vue";
import {
  API_BASE,
  API_OGLASI,
  authZaglavlja,
  defaultSlika,
  kategorije,
  ponudeniKvartovi,
  prikaziObavijest,
} from "../composables/useEchoTradeApi";

const props = defineProps({
  otvoren: { type: Boolean, required: true },
  oglasZaUredjivanje: { type: Object, default: null },
  onIsteklaSesija: { type: Function, required: true },
});

const emit = defineEmits(["zatvori", "spremljeno"]);

const spremanje = ref(false);
const uploadSlike = ref(false);
const slikaInputRef = ref(null);

function praznaForma() {
  return {
    naslov: "",
    opis: "",
    kategorija: "Dom i namještaj",
    tip: "Besplatno",
    stanje: "Korišteno",
    slika_url: "",
    lokacija: "Mostar - Centar",
    kontakt: "",
    status: "Aktivan",
  };
}

const formaOglasa = ref(praznaForma());

watch(
  () => [props.otvoren, props.oglasZaUredjivanje],
  ([jeOtvoren, oglas]) => {
    if (!jeOtvoren) return;
    if (oglas) {
      formaOglasa.value = {
        naslov: oglas.naslov,
        opis: oglas.opis,
        kategorija: oglas.kategorija,
        tip: oglas.tip,
        stanje: oglas.stanje || "Korišteno",
        slika_url: oglas.slika_url || "",
        lokacija: oglas.lokacija,
        kontakt: oglas.kontakt,
        status: oglas.status || "Aktivan",
      };
    } else {
      formaOglasa.value = praznaForma();
    }
  },
  { immediate: true }
);

function smanjiSliku(fajl, maxDimenzija = 1280, kvalitet = 0.85) {
  return new Promise((resolve, reject) => {
    const adresa = URL.createObjectURL(fajl);
    const slika = new Image();
    slika.onload = () => {
      const omjer = Math.min(1, maxDimenzija / Math.max(slika.width, slika.height));
      const platno = document.createElement("canvas");
      platno.width = Math.round(slika.width * omjer);
      platno.height = Math.round(slika.height * omjer);
      const ctx = platno.getContext("2d");
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, platno.width, platno.height);
      ctx.drawImage(slika, 0, 0, platno.width, platno.height);
      URL.revokeObjectURL(adresa);
      resolve(platno.toDataURL("image/jpeg", kvalitet));
    };
    slika.onerror = () => {
      URL.revokeObjectURL(adresa);
      reject(new Error("Ovu sliku browser ne može otvoriti. Probaj JPG ili PNG."));
    };
    slika.src = adresa;
  });
}

async function odaberiSliku(dogadjaj) {
  const fajl = dogadjaj.target.files?.[0];
  dogadjaj.target.value = "";
  if (!fajl) return;
  if (!fajl.type.startsWith("image/")) {
    prikaziObavijest("Odaberi sliku (JPG, PNG, WEBP).", "greska");
    return;
  }
  if (fajl.size > 20 * 1024 * 1024) {
    prikaziObavijest("Slika je prevelika (najviše 20 MB).", "greska");
    return;
  }

  uploadSlike.value = true;
  try {
    const podaciSlike = await smanjiSliku(fajl);
    const odgovor = await fetch(`${API_BASE}/slike`, {
      method: "POST",
      headers: authZaglavlja(),
      body: JSON.stringify({ slika: podaciSlike }),
    });
    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) props.onIsteklaSesija();
      throw new Error(podaci.detail || "Slika nije učitana.");
    }
    formaOglasa.value.slika_url = podaci.url;
    prikaziObavijest("Slika je učitana!", "uspjeh");
  } catch (err) {
    prikaziObavijest(err.message, "greska");
  } finally {
    uploadSlike.value = false;
  }
}

async function spremiOglas() {
  spremanje.value = true;
  const jeUredjivanje = props.oglasZaUredjivanje?.id != null;
  const url = jeUredjivanje
    ? `${API_OGLASI}/${props.oglasZaUredjivanje.id}`
    : API_OGLASI;
  const metoda = jeUredjivanje ? "PUT" : "POST";

  try {
    const odgovor = await fetch(url, {
      method: metoda,
      headers: authZaglavlja(),
      body: JSON.stringify(formaOglasa.value),
    });

    const podaci = await odgovor.json().catch(() => ({}));
    if (!odgovor.ok) {
      if (odgovor.status === 401) props.onIsteklaSesija();
      throw new Error(podaci.detail || "Greška pri spremanju oglasa.");
    }

    emit("spremljeno", { oglas: podaci, jeUredjivanje });
    emit("zatvori");
  } catch (err) {
    const poruka =
      err.message || "Oglas nije spremljen. Provjeri sva polja i vezu s backendom.";
    prikaziObavijest(poruka, "greska");
  } finally {
    spremanje.value = false;
  }
}
</script>

<template>
  <div
    v-if="otvoren"
    @click.self="!spremanje && $emit('zatvori')"
    class="fixed inset-0 bg-black/70 flex items-center justify-center p-4 z-50"
  >
    <div class="bg-slate-900 border border-slate-700 rounded-xl w-full max-w-md p-6 max-h-[90vh] overflow-y-auto">
      <h2 class="text-xl font-bold text-white mb-4">
        {{ oglasZaUredjivanje ? "Uredi oglas" : "Novi oglas" }}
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

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label class="block text-xs text-slate-400 mb-1">Kategorija</label>
            <select
              v-model="formaOglasa.kategorija"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            >
              <option v-for="kat in kategorije" :key="kat" :value="kat">{{ kat }}</option>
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

          <div>
            <label class="block text-xs text-slate-400 mb-1">Stanje</label>
            <select
              v-model="formaOglasa.stanje"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            >
              <option>Novo</option>
              <option>Kao novo</option>
              <option>Korišteno</option>
            </select>
          </div>
        </div>

        <div>
          <label class="block text-xs text-slate-400 mb-1">Slika (opcionalno)</label>
          <input
            ref="slikaInputRef"
            type="file"
            accept="image/*"
            class="hidden"
            @change="odaberiSliku"
          />
          <div class="flex flex-wrap items-center gap-2 mb-2">
            <button
              type="button"
              :disabled="uploadSlike || spremanje"
              @click="slikaInputRef?.click()"
              class="px-3 py-2 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/30 text-emerald-300 text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
            >
              {{ uploadSlike ? "Učitavanje..." : "📷 Učitaj sliku s uređaja" }}
            </button>
            <button
              v-if="formaOglasa.slika_url"
              type="button"
              :disabled="spremanje"
              @click="formaOglasa.slika_url = ''"
              class="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
            >
              Ukloni sliku
            </button>
          </div>
          <input
            v-model="formaOglasa.slika_url"
            type="url"
            placeholder="...ili zalijepi link slike (https://...)"
            class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
          />
          <p v-if="!formaOglasa.slika_url" class="text-[11px] text-slate-500 mt-1">
            Ako ne dodaš sliku, oglas automatski dobija sliku kategorije:
          </p>
          <img
            :src="formaOglasa.slika_url || defaultSlika(formaOglasa.kategorija)"
            alt="Pregled slike"
            class="w-full h-32 object-cover rounded-lg mt-2 bg-slate-800 border border-slate-700"
          />
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs text-slate-400 mb-1">Lokacija (Mostar)</label>
            <input
              v-model="formaOglasa.lokacija"
              list="kvartovi-lista"
              type="text"
              required
              placeholder="npr. Mostar - Centar, Rondo..."
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label class="block text-xs text-slate-400 mb-1">Status oglasa</label>
            <select
              v-model="formaOglasa.status"
              class="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            >
              <option>Aktivan</option>
              <option>Završeno</option>
            </select>
          </div>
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
            :disabled="spremanje"
            @click="$emit('zatvori')"
            class="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm text-slate-300 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Odustani
          </button>
          <button
            type="submit"
            :disabled="spremanje || uploadSlike"
            class="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-semibold text-sm cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {{
              spremanje
                ? "Spremanje..."
                : oglasZaUredjivanje
                ? "Spremi promjene"
                : "Objavi"
            }}
          </button>
        </div>
      </form>
    </div>

    <datalist id="kvartovi-lista">
      <option v-for="kvart in ponudeniKvartovi" :key="kvart" :value="`Mostar - ${kvart}`" />
    </datalist>
  </div>
</template>