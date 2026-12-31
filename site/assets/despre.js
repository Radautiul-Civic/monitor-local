/* monitor.accessinfo.ro/despre/: cifrele acoperirii și formularul de contact. */
(function () {
  "use strict";
  var $ = function (i) { return document.getElementById(i); }, nr = function (n) { return String(n).replace(/\B(?=(\d{3})+$)/g, "."); };
  fetch("../judete/index.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (d) {
    var J = d.judete || {}, n = 0, c = 0;
    Object.keys(J).forEach(function (k) { if (k === "consilii-judetene") return; n += J[k].numar || 0; c += J[k].cu_hotarari || 0; });
    if (!n || !c) return;
    $("ac").innerHTML = "<li><b>" + nr(n) + "</b>localități urmărite</li><li><b>" + nr(c) + "</b>cu hotărâri găsite</li><li><b>" + nr(n - c) + "</b>unde încă nu am putut citi nicio hotărâre</li>";
    $("ac").hidden = false;
  }).catch(function () { /* cifrele lipsesc, textul rămâne */ });

  var f = $("ct"), o = $("ct-o"), b = f.querySelector("button"), de = "";
  try { var u = new URL(document.referrer); if (/(^|\.)accessinfo\.ro$/.test(u.hostname)) de = u.href; } catch (e) { /* venit direct */ }
  f.addEventListener("submit", function (e) {
    e.preventDefault();
    var m = $("ct-m").value.trim();
    if (m.length < 5) { o.textContent = "Scrie mesajul, te rog."; $("ct-m").focus(); return; }
    b.disabled = true; o.textContent = "Se trimite...";
    fetch("mesaj.php", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mesaj: m, nume: $("ct-n").value, email: $("ct-e").value, site: $("ct-s").value, pagina: "AccessInfo: " + (de || location.href) }) })
      .then(function (r) { return r.json().then(function (d) { if (!r.ok || d.eroare) throw new Error(d.eroare || "încearcă din nou"); }); })
      .then(function () { f.innerHTML = '<p role="status">Mulțumim! Am primit mesajul.</p>'; })
      .catch(function (x) { b.disabled = false; o.textContent = "Nu s-a putut trimite: " + (x && x.message && !/JSON|fetch|network/i.test(x.message) ? x.message : "încearcă din nou sau scrie la radautiulcivic@gmail.com") + "."; });
  });
})();
