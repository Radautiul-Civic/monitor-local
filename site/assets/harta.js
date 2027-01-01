/* Harta din capul paginii: România pe prima pagină, județul pe monitorul județean. Se aprind locurile în care am găsit hotărâri noi.
   Harta(el, { l, h, contur, parti: [{ s, d, c, nume, href, n }], et: [{ x, y, t, m }], ce: "în ultimele șapte zile", cifre: true, indemn }) */
(function () {
  "use strict";
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function cate(n) { return n === 1 ? "o hotărâre nouă" : n.toLocaleString("ro-RO") + (n % 100 > 19 || n % 100 === 0 ? " de" : "") + " hotărâri noi"; }
  window.Harta = function (el, o) {
    if (!el) return;
    var V = o.parti.map(function (p) { return p.n || 0; }).filter(Boolean).sort(function (a, b) { return a - b; }), prag = o.cifre && V.length > 3 ? Math.max(2, V[Math.floor(V.length * .6)]) : 1e9, P = {};
    o.parti.forEach(function (p) { P[p.s] = p; });
    el.innerHTML = '<svg viewBox="-10 -10 ' + (o.l + 20) + " " + (o.h + 20) + '" role="img" aria-label="' + esc(o.nume) + '">' + o.parti.map(function (p) {
      var d = '<path class="' + (!p.n ? "" : p.n >= prag || prag === 1e9 ? "h2" : "h1") + '" d="' + p.d + '"/>'; return p.href ? '<a tabindex="-1" href="' + esc(p.href) + '" data-s="' + esc(p.s) + '">' + d + "</a>" : d;
    }).join("") + (o.contur ? '<path class="ct" d="' + o.contur + '"/>' : "") + (o.et || []).map(function (e) { var p = P[e.s]; return '<text x="' + e.x + '" y="' + e.y + '" class="' + (e.m ? "m" : "") + (p && p.n ? " pe" : "") + '">' + esc(e.t) + "</text>"; }).join("") + "</svg>" +
      (o.fara ? "" : '<p class="ht" aria-live="polite"></p>');
    var T = el.querySelector(".ht"), ales = ""; if (!T) return;
    var leg = V.length ? '<span class="hl1">' + esc(o.leg) + (prag < 1e9 ? ': <i class="h1"></i>câteva <i class="h2"></i>multe' : ' <i class="h2"></i>') + "</span>" : esc(o.indemn);
    function arata(s, deschis) { var p = P[s]; T.innerHTML = p ? "<b>" + esc(p.nume) + "</b>" + (p.n ? (o.cifre ? ": " + cate(p.n) + " " + esc(o.ce) : ": am găsit hotărâri noi") : o.leg ? ": nimic nou găsit " + esc(o.ce) : "") + (deschis ? '. <a href="' + esc(p.href) + '">Deschide</a>' : "") : leg; }
    arata("");
    el.addEventListener("mouseover", function (e) { var a = e.target.closest("a[data-s]"); if (a) arata(a.getAttribute("data-s")); });
    el.addEventListener("mouseleave", function () { if (!ales) arata(""); });
    el.addEventListener("click", function (e) {   // pe telefon, prima atingere spune ce loc e, ca să nu se deschidă vecinul
      var a = e.target.closest("a[data-s]"); if (!a || !window.matchMedia("(hover:none)").matches) return; var s = a.getAttribute("data-s");
      if (ales === s) return; e.preventDefault(); ales = s; Array.prototype.forEach.call(el.querySelectorAll("a.ales"), function (x) { x.removeAttribute("class"); }); a.setAttribute("class", "ales"); arata(s, true);
    });
  };
})();
