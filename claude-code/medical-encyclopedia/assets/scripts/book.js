/* Medical Encyclopedia — small, dependency-free UI helpers. */
(function () {
  "use strict";

  var root = document.documentElement;

  // Theme: auto -> explicit choice stored per browser.
  try {
    var saved = localStorage.getItem("med-theme");
    if (saved === "light" || saved === "dark") root.dataset.theme = saved;
  } catch (e) { /* private mode */ }

  function currentTheme() {
    if (root.dataset.theme === "light" || root.dataset.theme === "dark") {
      return root.dataset.theme;
    }
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark" : "light";
  }

  document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try { localStorage.setItem("med-theme", next); } catch (e) { /* ignore */ }
      btn.setAttribute("aria-label", next === "dark" ? "Passa al tema chiaro" : "Passa al tema scuro");
    });
  });

  document.querySelectorAll("[data-print]").forEach(function (btn) {
    btn.addEventListener("click", function () { window.print(); });
  });

  // Collapsible left navigation. The choice is remembered per browser; with
  // no stored choice the sidebar starts expanded.
  var sidebarCollapsed = false;
  try { sidebarCollapsed = localStorage.getItem("med-sidebar") === "collapsed"; }
  catch (e) { /* private mode */ }

  function applySidebar() {
    document.body.classList.toggle("sidebar-collapsed", sidebarCollapsed);
    document.querySelectorAll("[data-sidebar-toggle]").forEach(function (btn) {
      btn.setAttribute("aria-expanded", sidebarCollapsed ? "false" : "true");
    });
  }
  applySidebar();

  document.querySelectorAll("[data-sidebar-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      sidebarCollapsed = !sidebarCollapsed;
      try {
        localStorage.setItem("med-sidebar", sidebarCollapsed ? "collapsed" : "expanded");
      } catch (e) { /* ignore */ }
      applySidebar();
    });
  });

  // On phones, start with the TOC collapsed so content is immediately visible.
  try {
    if (window.matchMedia && window.matchMedia("(max-width: 980px)").matches) {
      document.querySelectorAll("details.toc-details").forEach(function (d) {
        d.open = false;
      });
    }
  } catch (e) { /* ignore */ }

  // TOC filter.
  var search = document.querySelector("[data-toc-search]");
  if (search) {
    search.addEventListener("input", function () {
      var q = search.value.trim().toLowerCase();
      var visible = 0;
      document.querySelectorAll(".toc-link").forEach(function (a) {
        var text = (a.textContent + " " + (a.dataset.search || "")).toLowerCase();
        var show = !q || text.indexOf(q) !== -1;
        a.style.display = show ? "" : "none";
        if (show) visible += 1;
      });
      var empty = document.querySelector(".toc-empty");
      if (empty) empty.style.display = visible ? "none" : "block";
    });
  }

  // Highlight the current chapter in the sidebar (site mode).
  var here = location.pathname.split("/").pop() || "index.html";
  document.querySelectorAll(".toc-link").forEach(function (a) {
    var href = a.getAttribute("href") || "";
    var target = href.split("#")[0];
    if (target && target === here) a.classList.add("is-active");
  });

  // Scrollspy for the monolithic book.
  if (document.body.classList.contains("monolithic") && "IntersectionObserver" in window) {
    var links = {};
    document.querySelectorAll('.toc-link[href^="#ch-"]').forEach(function (a) {
      links[a.getAttribute("href").slice(1)] = a;
    });
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        Object.keys(links).forEach(function (k) { links[k].classList.remove("is-active"); });
        var link = links[entry.target.id];
        if (link) link.classList.add("is-active");
      });
    }, { rootMargin: "-20% 0px -70% 0px", threshold: 0 });
    document.querySelectorAll("section.chapter[id]").forEach(function (s) {
      observer.observe(s);
    });
  }
})();
