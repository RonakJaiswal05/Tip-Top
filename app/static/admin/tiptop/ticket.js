/* Order page (7 Dec 2026): the status field takes the status colour of the start page's board. */
document.addEventListener("DOMContentLoaded", function () {
  const s = document.getElementById("id_status");
  if (!s) return;
  const set = () => { s.className = (s.className.replace(/\btt-s-\S+/g, "").replace(/\btt-sel\b/g, "").trim() + " tt-sel tt-s-" + s.value).trim(); };
  s.addEventListener("change", set);
  set();
});
