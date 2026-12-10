/* Menu (7 Dec 2026): searching the menu opens the folded "Technik" group, so a match inside it is visible. */
(function () {
  const f = document.getElementById("nav-filter");
  if (!f) return;
  const open = () => document.querySelectorAll("#nav-sidebar details.tt-fold").forEach((d) => { if (f.value) d.open = true; });
  f.addEventListener("input", open);
  open();
})();

// Accessible names Django's admin leaves out (audit of 10 Dec 2026): the search fields made by select2 (device, share
// image) and the delete boxes in table rows. Runs after jQuery's ready handlers have built the select2 fields.
const ttNames = () => {
  document.querySelectorAll("select.admin-autocomplete").forEach(sel => {
    const lab = sel.id && document.querySelector(`label[for="${sel.id}"]`);
    const box = sel.parentElement && sel.parentElement.querySelector(".select2-selection");
    if (!lab || !box) return;
    const name = lab.textContent.replace(/:\s*$/, "").trim();
    // select2 names the box by its (empty) current value; name it by the field's label instead
    box.removeAttribute("aria-labelledby");
    box.setAttribute("aria-label", name);
    const shown = box.querySelector(".select2-selection__rendered");
    if (shown) shown.setAttribute("aria-label", name);
  });
  document.querySelectorAll("td.delete input[type=checkbox]").forEach(cb => {
    if (!cb.labels || !cb.labels.length) cb.setAttribute("aria-label", "Zeile löschen");
  });
};
if (window.django && django.jQuery) django.jQuery(() => setTimeout(ttNames, 0));  // after admin/js/autocomplete.js
window.addEventListener("load", ttNames);
