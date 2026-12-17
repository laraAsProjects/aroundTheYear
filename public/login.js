// Login page: one shared password. The server keeps this device logged in afterwards.
(function () {
  const ticks = document.getElementById("ticks");
  for (let i = 0; i < 12; i++) {
    const a = (i * 30 * Math.PI) / 180, s = Math.sin(a), c = Math.cos(a);
    const l = document.createElementNS("http://www.w3.org/2000/svg", "path");
    l.setAttribute("d", `M${60 + 34 * s} ${60 - 34 * c} L${60 + 52 * s} ${60 - 52 * c}`);
    ticks.appendChild(l);
  }
  const form = document.getElementById("login");
  const pw = document.getElementById("pw");
  const msg = document.getElementById("msg");
  const say = (t, shake) => {
    msg.textContent = t;
    if (shake) { form.classList.remove("shake"); void form.offsetWidth; form.classList.add("shake"); }
  };
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    say("");
    let r;
    try {
      r = await fetch("/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password: pw.value }) });
    } catch {
      return say("No connection right now. Please check the internet and try again.");
    }
    if (r.ok) return location.reload();
    if (r.status === 401) { say("That is not the password. Please try again.", true); pw.select(); return; }
    if (r.status === 429) return say("Too many tries. Please wait 15 minutes and try again.");
    let ref = "";
    try { ref = (await r.json()).ref || ""; } catch {}
    say("Something went wrong. Please tell the person who gave you the password" + (ref ? ` (code ${ref}).` : "."));
  });
})();
