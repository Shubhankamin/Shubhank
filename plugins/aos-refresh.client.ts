/**
 * Keeps AOS in sync with the real layout.
 *
 * AOS measures where every [data-aos] element is once, then animates
 * each one when the page scrolls past that point. If the layout shifts
 * afterwards (loaders disappearing, lazy images loading, fonts, route
 * changes) those measurements are wrong: elements animate too late or,
 * near the bottom of the page, never appear at all.
 *
 * This plugin re-measures whenever the page height changes and after
 * every page navigation.
 */
export default defineNuxtPlugin((nuxtApp) => {
  let timer: ReturnType<typeof setTimeout> | undefined;

  const refresh = (hard = false) => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const aos = nuxtApp as unknown as {
        $refreshAos?: () => void;
        $refreshHardAos?: () => void;
      };
      if (hard) aos.$refreshHardAos?.();
      else aos.$refreshAos?.();
    }, 120);
  };

  // Page height changed (images loaded, loader removed, content toggled)
  if (typeof ResizeObserver !== "undefined") {
    const observer = new ResizeObserver(() => refresh());
    nuxtApp.hook("app:mounted", () => observer.observe(document.body));
  }

  // New page rendered: pick up its [data-aos] elements and positions
  nuxtApp.hook("page:finish", () => refresh(true));

  // Everything (images, fonts) finished loading
  window.addEventListener("load", () => refresh());
});
