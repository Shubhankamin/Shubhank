import vuetify, { transformAssetUrls } from "vite-plugin-vuetify";

export default defineNuxtConfig({
  site: {
    url: "https://shubhankportfolio.netlify.app",
    name: "Shubhank Amin Portfolio",
  },

  app: {
    head: {
      title: "Shubhank Amin | Front-End Developer | Vue & Nuxt",
      htmlAttrs: {
        lang: "en",
      },
      meta: [
        {
          name: "description",
          content:
            "Explore Shubhank Amin's portfolio featuring web development projects, modern UI development, Vue.js, Nuxt 3, React, and full-stack applications.",
        },
        {
          name: "google-site-verification",
          content: "YOUR_EXISTING_VERIFICATION_CODE",
        },
      ],
    },
  },

  css: ["vuetify/styles", "@/assets/css/style.css"],

  build: {
    transpile: ["vuetify"],
  },

  modules: ["nuxt-aos", "nuxt-simple-sitemap", "@nuxtjs/robots", "nuxt-gtag"],

  aos: {
    // animate each element once; don't fade out again when scrolling up
    once: true,
    offset: 60,
  },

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
