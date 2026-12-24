/* Temele hotărârilor (aceleași chei ca TEME din monitor_colector/national.py): nume, culoare, desen. */
(function () {
  "use strict";
  var T = {
    taxe: ["Taxe și impozite", 6, '<circle cx="9" cy="9" r="5.5"/><path d="M14.5 8.6A5.5 5.5 0 1 1 8.6 14.5"/><path d="M9 6.5v5M7.3 9h3.4"/>'],
    drumuri: ["Drumuri și parcări", 1, '<path d="M8 3L4 21M16 3l4 18M12 4v3M12 10.5v3M12 17v3"/>'],
    scoli: ["Școli și grădinițe", 4, '<path d="M2.5 9L12 4.5 21.5 9 12 13.5z"/><path d="M6.5 11v5c1.6 1.5 3.5 2.2 5.5 2.2s3.9-.7 5.5-2.2v-5M21.5 9v5.5"/>'],
    sanatate: ["Sănătate", 5, '<rect x="3.5" y="5" width="17" height="15" rx="3"/><path d="M12 9v7M8.5 12.5h7"/>'],
    salubritate: ["Gunoi și curățenie", 3, '<path d="M4 7h16M9 7V4.5h6V7M6 7l1 13h10l1-13M10 11v5.5M14 11v5.5"/>'],
    apa: ["Apă și canalizare", 1, '<path d="M12 3.5c3.6 4.3 6 7.3 6 10.6a6 6 0 0 1-12 0c0-3.3 2.4-6.3 6-10.6z"/><path d="M9.5 15a2.7 2.7 0 0 0 2.2 2.3"/>'],
    energie: ["Iluminat și energie", 6, '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.7.6 1.1 1.3 1.1 2.2h5c0-.9.4-1.6 1.1-2.2A6 6 0 0 0 12 3z"/>'],
    terenuri: ["Terenuri și clădiri", 2, '<path d="M3.5 11L12 4l8.5 7M6 9.5V20h12V9.5"/><path d="M10 20v-5.5h4V20"/>'],
    urbanism: ["Urbanism", 2, '<path d="M4 20V9l6-3v14M10 20V4l10 4v12M3 20h18M14 11h2.5M14 15h2.5"/>'],
    investitii: ["Investiții", 3, '<path d="M4 19V5M4 19h16"/><path d="M7.5 15l3.5-4 3 2.5L19.5 7M15.5 7h4v4"/>'],
    buget: ["Buget", 6, '<rect x="3" y="6" width="18" height="13" rx="3"/><path d="M3 10.5h18M7 15h4"/>'],
    social: ["Sprijin social", 5, '<path d="M12 20s-7.5-4.5-7.5-10A4.2 4.2 0 0 1 12 7.3 4.2 4.2 0 0 1 19.5 10c0 5.5-7.5 10-7.5 10z"/>'],
    cultura: ["Cultură și sport", 4, '<path d="M4 6c5 2 11 2 16 0v7c0 4-3.5 7-8 7s-8-3-8-7z"/><path d="M8.5 11h.01M15.5 11h.01M9 15c1.8 1.5 4.2 1.5 6 0"/>'],
    ordine: ["Siguranță", 1, '<path d="M12 3l7 3v5c0 5-3.5 8.5-7 10-3.5-1.5-7-5-7-10V6z"/>'],
    personal: ["Angajații primăriei", 3, '<circle cx="9" cy="8.5" r="3.5"/><path d="M3 19.5c.5-3.5 2.8-5.5 6-5.5s5.5 2 6 5.5M15.5 5.5a3.3 3.3 0 0 1 0 6M17.5 14.3c2 .7 3.2 2.5 3.5 5.2"/>']
  };
  // aceleași expresii ca TEME și R_PROCEDURA din national.py (tests/test_localitate.py le compară); textul se caută fără diacritice
  var RX = [["taxe", /impozit\w*\b(?! pe venit)|\btax[ae]\w*\b(?! de participare| pe valoare)/], ["scoli", /\bscol|\bscoal|gradinit|\bliceu|\belev[iu]|\bcres[ae]\b|\bcrese|invatamant|\bburse/], ["sanatate", /\bspital|dispensar|cabinet\w* medical|\bmedic|sanat[ao]/], ["salubritate", /salubri|deseu|gunoi|depozit\w* ecolog/], ["apa", /\bapa\b|\bapei\b|canalizar|\bapa-canal|statie\w* de epurare|\bfose?\b/], ["energie", /iluminat|fotovolt|energetic|gaze? natural|termoficar|\benergie|energia/], ["drumuri", /\bdrum|\bstrazi|\bstrad[aei]|trotuar|asfalt|\bpod(ul|uri|et|ete|etul)?\b|parcar|circulat\w* rutier|transport\w* (public|local)|trafic/], ["urbanism", /\bp\.?u\.?[zdg]\b|plan\w* urbanistic|urbanism|nomenclator\w* stradal/], ["terenuri", /\bteren|concesion|inchiri|vanzar|domeniul\w* (public|privat)|\bimobil|parcel|\bizlaz|pasun|pajist/], ["cultura", /\bsport|cultur|festival|\bzilele\b|zilei\b|bibliotec|\bmuze|sarbator|cetatean de onoare|cetatenie de onoare|eveniment/], ["social", /asisten\w* social|servicii\w* social|actiuni\w* .*interes local|locuint|ajutor|handicap|varstnic|venitul\w* minim/], ["investitii", /investit|tehnico|p\.?n\.?r\.?r|nerambursab|fezabilitate|\bd\.?a\.?l\.?i\b|modernizar|reabilitar|construire|cofinantar|fonduri europene/], ["buget", /\bbuget|rectific|executi\w* bugetar|excedent|imprumut/], ["personal", /organigram|stat\w* de functii|functii\w* publice|salari|functionar/], ["ordine", /politi\w* local|camer\w* (video|de supraveghere)|supraveghere video|\bcaini|ordin\w* public|situatii de urgenta|p\.?s\.?i\b/]], PROC = /presedinte\w* de sedinta|alegerea\w* (unui )?presedinte|ordin\w+ de zi|proces\w*[- ]verbal\w* (al|a|de)|validarea|incetarea\w* (de drept|mandat)|comisi\w+ de specialitate/;
  function fara(t) { return String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  window.Teme = {
    RX: RX, din: function (t) { var n = fara(t); return PROC.test(n) ? [] : RX.filter(function (x) { return x[1].test(n); }).map(function (x) { return x[0]; }).slice(0, 2); },
    T: T, chei: Object.keys(T), nume: function (k) { return T[k] ? T[k][0] : k; },
    desen: function (k, m) { return '<svg width="' + (m || 22) + '" height="' + (m || 22) + '" viewBox="0 0 24 24" aria-hidden="true">' + T[k][2] + "</svg>"; },
    culoare: function (k) { return "--t:var(--t" + T[k][1] + ");--i:var(--i" + T[k][1] + ")"; }
  };
})();
