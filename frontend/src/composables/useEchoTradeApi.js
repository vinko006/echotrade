import { ref } from "vue";

const API_HOST =
  typeof window !== "undefined" ? window.location.hostname : "127.0.0.1";
export const API_BASE = `http://${API_HOST}:8000/api`;
export const API_OGLASI = `${API_BASE}/oglasi`;

export const kategorije = [
  "Dom i namještaj",
  "Elektronika",
  "Knjige i faks",
  "Odjeća i obuća",
  "Ostalo",
];

export const ponudeniKvartovi = [
  "Centar",
  "Bijeli Brijeg",
  "Rondo",
  "Zahum",
  "Balinovac",
  "Cim",
  "Ilići",
  "Luka",
  "Zalik",
  "Carina",
  "Brankovac",
  "Donja Mahala",
  "Rudnik",
];

export const token = ref(localStorage.getItem("echotrade_token") || "");
export const trenutniKorisnik = ref(
  JSON.parse(localStorage.getItem("echotrade_korisnik") || "null")
);

export const obavijest = ref({
  vidljiva: false,
  tekst: "",
  tip: "uspjeh",
});

let tajmerObavijesti = null;

export function prikaziObavijest(tekst, tip = "uspjeh") {
  obavijest.value = { vidljiva: true, tekst, tip };
  if (tajmerObavijesti) {
    clearTimeout(tajmerObavijesti);
  }
  tajmerObavijesti = setTimeout(() => {
    obavijest.value.vidljiva = false;
  }, 3000);
}

export function authZaglavlja() {
  const zaglavlja = { "Content-Type": "application/json" };
  if (token.value) {
    zaglavlja.Authorization = `Bearer ${token.value}`;
  }
  return zaglavlja;
}

export function spremiSesiju(noviToken, korisnikPodaci) {
  token.value = noviToken;
  trenutniKorisnik.value = korisnikPodaci;
  localStorage.setItem("echotrade_token", noviToken);
  localStorage.setItem("echotrade_korisnik", JSON.stringify(korisnikPodaci));
}

export function ocistiSesiju() {
  token.value = "";
  trenutniKorisnik.value = null;
  localStorage.removeItem("echotrade_token");
  localStorage.removeItem("echotrade_korisnik");
}

export function formatirajDatum(datum) {
  if (!datum) return "";
  const d = new Date(String(datum).replace(" ", "T") + "Z");
  return isNaN(d)
    ? datum
    : d.toLocaleString("bs-BA", { dateStyle: "short", timeStyle: "short" });
}

const slikeKategorija = {
  "Dom i namještaj": { emoji: "🛋️", boje: ["#0f766e", "#134e4a"] },
  "Elektronika": { emoji: "💻", boje: ["#1d4ed8", "#1e3a8a"] },
  "Knjige i faks": { emoji: "📚", boje: ["#b45309", "#78350f"] },
  "Odjeća i obuća": { emoji: "👟", boje: ["#be185d", "#831843"] },
  "Ostalo": { emoji: "📦", boje: ["#4b5563", "#1f2937"] },
};

export function defaultSlika(kategorija) {
  const k = slikeKategorija[kategorija] || slikeKategorija["Ostalo"];
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="600" height="400">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="${k.boje[0]}"/>
          <stop offset="1" stop-color="${k.boje[1]}"/>
        </linearGradient>
      </defs>
      <rect width="600" height="400" fill="url(#g)"/>
      <text x="300" y="190" font-size="130" text-anchor="middle" dominant-baseline="middle">${k.emoji}</text>
      <text x="300" y="335" font-size="30" fill="white" opacity="0.85"
            text-anchor="middle" font-family="sans-serif">${kategorija || "Ostalo"}</text>
    </svg>`;
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
}

export function slikaOglasa(oglas, neispravneSlike = {}) {
  if (!oglas) return defaultSlika("Ostalo");
  const url = (oglas.slika_url || "").trim();
  if (!url || neispravneSlike[oglas.id]) {
    return defaultSlika(oglas.kategorija);
  }
  return url.replace("127.0.0.1", API_HOST).replace("localhost", API_HOST);
}