/* Dashboard: reload when a new request arrives (checked every 5 seconds) and notify the browser (A6).
   Not while someone types in a field (order search, menu search): then the reload waits until the field is left. */
(function () {
  let last = null, pending = false;
  const typing = () => { const a = document.activeElement; return !!a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName); };
  const reload = () => { if (typing()) { pending = true; return; } location.reload(); };
  document.addEventListener("focusout", () => setTimeout(() => { if (pending && !typing()) location.reload(); }, 0));
  async function poll() {
    try {
      const r = await fetch("/admin/dashboard/poll/", { credentials: "same-origin" }); if (!r.ok) return;
      const j = await r.json();
      if (last !== null && j.latest > last) {
        if ("Notification" in window && Notification.permission === "granted") new Notification("TipTop: neue Anfrage", { body: j.text || "" });
        reload();
      }
      last = j.latest;
    } catch (e) {}
  }
  document.addEventListener("click", () => { if ("Notification" in window && Notification.permission === "default") Notification.requestPermission(); }, { once: true });
  poll(); setInterval(poll, 5000);
})();
