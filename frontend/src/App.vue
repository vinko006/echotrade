<script setup>
import { ref } from 'vue'

const listings = ref([])
</script>

<template>
  <div class="min-h-screen bg-[#121514] text-gray-100 p-6">
    <header class="flex items-center justify-between border-b border-gray-800 pb-4 mb-6">
      <h1 class="text-2xl font-bold text-[#2ea073]">EchoTrade</h1>
    </header>

    <main>
      <p v-if="listings.length === 0" class="text-gray-400">
        Trenutno nema objavljenih oglasa u Mostaru.
      </p>
    </main>

    <button
      class="fixed bottom-6 right-6 z-50 bg-[#2ea073] hover:bg-[#25855f] text-white px-5 py-3 rounded-full font-medium shadow-lg cursor-pointer transition"
    >
      + Objavi oglas
    </button>
  </div>
</template>