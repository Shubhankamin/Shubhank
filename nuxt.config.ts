import vuetify, { transformAssetUrls } from "vite-plugin-vuetify";

export default defineNuxtConfig({
  css: ["vuetify/styles", "@/assets/css/style.css"],

  build: {
    transpile: ["vuetify"],
  },

  modules: ["nuxt-aos", "nuxt-simple-sitemap", "@nuxtjs/robots", "nuxt-gtag"],

  sitemap: {},

  vite: {
    vue: {
      template: {
        transformAssetUrls,
      },
    },
    plugins: [vuetify({ autoImport: true })],
  },

  runtimeConfig: {
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE,
    },
  },

  gtag: {
    id: "G-TG3C1MXG0X",
  },

  compatibilityDate: "2025-11-24",
});
