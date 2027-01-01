/* Paginile tematice deschise dintr-o localitate (?judet=...&loc=...): meniul duce înapoi la ea, iar sub el rămân legăturile cu aceeași localitate. */
(function () {
  "use strict";
  var P = new URLSearchParams(location.search), j = P.get("judet") || "", l = P.get("loc") || "", ok = /^[a-z0-9-]+$/; if (!ok.test(j) || !ok.test(l)) return;
  var B = /^sectorul-\d$/.test(l) ? "https://sector" + l.slice(-1) + ".accessinfo.ro/" : "https://" + j + ".accessinfo.ro/" + l + "/", q = "?judet=" + j + "&loc=" + l;
  function pune(c, h) { var a = document.querySelector("nav.meniu .m-" + c); if (a) a.href = B + h; }
  Array.prototype.forEach.call(document.querySelectorAll("nav.sub2 a"), function (a) { var h = a.getAttribute("href"); if (h !== "../verifica/") a.href = h + q; });
  fetch("../judete/localitati.json").then(function (r) { return r.ok ? r.json() : []; }).then(function (T) {
    var J = T.filter(function (x) { return x[0] === j; })[0], U = J && J[2].filter(function (u) { return u[1] === l; })[0]; if (!U) return;
    pune("acasa", ""); pune("hotarari", "#hotarari"); pune("bani", "#bani"); pune("implica", "#implica");
    var c = document.querySelector("nav.meniu .m-localitati"); if (c) { c.className = "m-consiliul"; c.textContent = "Consiliul"; c.href = B + "#consiliul"; }
    var b = document.createElement("a"); b.className = "inapoi-loc"; b.href = B; b.textContent = U[0]; b.title = "Înapoi la pagina localității"; document.querySelector("header").className = "cu-loc"; document.querySelector("header .brand").insertAdjacentElement("afterend", b);
  }).catch(function () {});
})();
