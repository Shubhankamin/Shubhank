import vuetify, { transformAssetUrls } from "vite-plugin-vuetify";

export default defineNuxtConfig({
  app: {
    head: {
      meta: [
        {
          name: "google-site-verification",
          content: "flbEJ5ZyRz1oaec5BneWOlw_BC3lUiK64w133NMAzDo",
        },
      ],
    },
  },

  css: ["vuetify/styles", "@/assets/css/style.css"],

  build: {
    transpile: ["vuetify"],
  },

  modules: ["nuxt-aos", "nuxt-simple-sitemap", "@nuxtjs/robots", "nuxt-gtag"],

  sitemap: {
    exclude: ["/about-old", "/dummy"],
  },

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
