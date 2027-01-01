"use strict";
// Language setting shared by every page. Load it in <head>, before anything is drawn.
// Order: ?lang= in the URL, then the saved choice, then the browser language.
const Lang = (() => {
  const KEY = "gamelabs-lang", NAMES = { ja: "日本語", en: "English" };
  const ok = l => Object.hasOwn(NAMES, l ?? "");
  const saved = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
  const preferred = () => ok(saved()) ? saved() : /^ja\b/i.test(navigator.language) ? "ja" : "en";
  const fromUrl = new URLSearchParams(location.search).get("lang");
  let current = ok(fromUrl) ? fromUrl : preferred();
  document.documentElement.lang = current;
  return {
    get current() { return current; },
    // Value for ?lang= when the next page could not find the language by itself, otherwise "".
    get param() { return current === preferred() ? "" : current; },
    set(l) {
      current = l;
      try { localStorage.setItem(KEY, l); } catch { /* storage blocked: the URL carries it */ }
      document.documentElement.lang = l;
    },
    switcher: () => `<div class="lang" role="group" aria-label="${current === "ja" ? "言語設定" : "Language"}">${Object.entries(NAMES).map(([l, n]) =>
      `<button type="button" data-set-lang="${l}" lang="${l}" aria-pressed="${l === current}">${n}</button>`).join("")}</div>`,
    // Connect the buttons made by switcher(); focus is kept although the page is redrawn.
    bind(redraw) {
      document.querySelectorAll("[data-set-lang]").forEach(b => b.addEventListener("click", () => {
        Lang.set(b.dataset.setLang);
        redraw();
        document.querySelector(`[data-set-lang="${current}"]`).focus();
      }));
    }
  };
})();
