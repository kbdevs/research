(() => {
  const root = document.documentElement;
  const storageKey = "kbdevs-research-theme";
  const saved = localStorage.getItem(storageKey);
  if (saved === "light" || saved === "dark") {
    root.setAttribute("data-theme", saved);
  }

  const toggle = document.querySelector("[data-theme-toggle]");
  const updateToggleLabel = () => {
    if (!toggle) return;
    const explicit = root.getAttribute("data-theme");
    const isDark = explicit
      ? explicit === "dark"
      : window.matchMedia("(prefers-color-scheme: dark)").matches;
    toggle.textContent = isDark ? "Light theme" : "Dark theme";
    toggle.setAttribute("aria-label", isDark ? "Switch to light theme" : "Switch to dark theme");
  };
  updateToggleLabel();

  if (toggle) {
    toggle.addEventListener("click", () => {
      const explicit = root.getAttribute("data-theme");
      const currentlyDark = explicit
        ? explicit === "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches;
      const next = currentlyDark ? "light" : "dark";
      root.classList.add("theme-switching");
      root.setAttribute("data-theme", next);
      localStorage.setItem(storageKey, next);
      updateToggleLabel();
      void root.offsetHeight;
      requestAnimationFrame(() => root.classList.remove("theme-switching"));
    });
  }

  // Shareable URL track filter
  const filterBtns = Array.from(document.querySelectorAll("[data-filter]"));
  const paperRows = Array.from(document.querySelectorAll("[data-track]"));
  const applyFilter = (track, pushUrl) => {
    const valid = filterBtns.some((b) => b.dataset.filter === track) ? track : "all";
    filterBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filter === valid)));
    paperRows.forEach((row) => {
      row.hidden = valid !== "all" && row.dataset.track !== valid;
    });
    if (pushUrl) {
      const url = new URL(window.location.href);
      if (valid === "all") url.searchParams.delete("track");
      else url.searchParams.set("track", valid);
      window.history.replaceState({}, "", url);
    }
  };
  if (filterBtns.length > 0) {
    const initial = new URLSearchParams(window.location.search).get("track") || "all";
    applyFilter(initial, false);
    filterBtns.forEach((btn) => {
      btn.addEventListener("click", () => applyFilter(btn.dataset.filter || "all", true));
    });
  }

  // Copy BibTeX action with immediate state feedback
  document.querySelectorAll("[data-copy-bibtex]").forEach((btn) => {
    let resetTimer = null;
    btn.addEventListener("click", async () => {
      const targetId = btn.getAttribute("data-copy-bibtex");
      const el = targetId ? document.getElementById(targetId) : null;
      const text = el ? el.textContent : "";
      if (!text) return;
      const original = btn.dataset.originalLabel || btn.textContent;
      btn.dataset.originalLabel = original;
      try {
        await navigator.clipboard.writeText(text.trim());
        btn.textContent = "BibTeX copied";
      } catch {
        const ta = document.createElement("textarea");
        ta.value = text.trim();
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
        btn.textContent = "BibTeX copied";
      }
      if (resetTimer) clearTimeout(resetTimer);
      resetTimer = setTimeout(() => {
        btn.textContent = original;
      }, 2200);
    });
  });
})();
