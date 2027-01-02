/* Harta din capul paginii: România pe prima pagină, județul pe monitorul județean. Se aprind locurile în care am găsit hotărâri noi.
   Harta(el, { l, h, contur, parti: [{ s, d, c, nume, href, n }], et: [{ x, y, t, m }], ce: "în ultimele șapte zile", cifre: true, trepte: [10, 30], indemn })
   Scala are patru trepte cu cifre, mereu la vedere: niciuna, sub prima treaptă, între ele, de la a doua în sus (cerută de Luca la 2.01.2027). */
(function () {
  "use strict";
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function cate(n) { return n === 1 ? "o hotărâre nouă" : n.toLocaleString("ro-RO") + (n % 100 > 19 || n % 100 === 0 ? " de" : "") + " hotărâri noi"; }
  window.Harta = function (el, o) {
    if (!el) return;
    var T0 = o.trepte || [10, 30], V = o.parti.some(function (p) { return p.n; }), P = {};
    o.parti.forEach(function (p) { P[p.s] = p; });
    el.innerHTML = '<svg viewBox="-10 -10 ' + (o.l + 20) + " " + (o.h + 20) + '" role="img" aria-label="' + esc(o.nume) + '">' + o.parti.map(function (p) {
      var d = '<path class="' + (!p.n ? "" : !o.cifre ? "h2" : p.n < T0[0] ? "h1" : p.n < T0[1] ? "h2" : "h3") + '" d="' + p.d + '"/>'; return p.href ? '<a tabindex="-1" href="' + esc(p.href) + '" data-s="' + esc(p.s) + '">' + d + "</a>" : d;
    }).join("") + (o.contur ? '<path class="ct" d="' + o.contur + '"/>' : "") + (o.et || []).map(function (e) { var p = P[e.s]; return '<text x="' + e.x + '" y="' + e.y + '" class="' + (e.m ? "m" : "") + (p && p.n ? " pe" : "") + '">' + esc(e.t) + "</text>"; }).join("") + "</svg>" +
      (o.fara ? "" : '<p class="ht" aria-live="polite"></p>' + (V && o.cifre ? '<ul class="scala"><li><i></i>niciuna găsită</li><li><i class="h1"></i>1 - ' + (T0[0] - 1) + '</li><li><i class="h2"></i>' + T0[0] + " - " + (T0[1] - 1) + '</li><li><i class="h3"></i>' + T0[1] + " și peste</li></ul>" : ""));
    var T = el.querySelector(".ht"), ales = ""; if (!T) return;
    var leg = esc(V ? o.leg : o.indemn);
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
