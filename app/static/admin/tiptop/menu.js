/* Menu (7 Dec 2026): searching the menu opens the folded "Technik" group, so a match inside it is visible. */
(function () {
  const f = document.getElementById("nav-filter");
  if (!f) return;
  const open = () => document.querySelectorAll("#nav-sidebar details.tt-fold").forEach((d) => { if (f.value) d.open = true; });
  f.addEventListener("input", open);
  open();
})();
