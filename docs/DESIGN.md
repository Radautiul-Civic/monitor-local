# Designul portalului AccessInfo (1.01.2027)

Aprobat de Luca la 1.01.2027, pentru tot portalul: prima pagină, județele și toate localitățile. Două vederi ale aceluiași site:

- **Ziarul**: ce s-a hotărât, pe scurt, pentru oricine. Titlul zilei, alte trei hotărâri, ședințele, lucrările în curs, „Ce poți face”, presa locală.
- **Monitorul**: toate datele, cu căutare, filtre și descărcare. Fiecare hotărâre are pagina ei (`#h/<număr>-<an>`): ce înseamnă, ce să cauți în document, ce s-a mai votat în aceeași zi, întrebarea către primărie.

## Unde e fiecare lucru
- `site/assets/stil.css`: culori, fonturi, antet, indicatorul, butoane, piesele comune. Se încarcă primul pe toate paginile portalului.
- `site/assets/stil-oras.css`: aceleași culori pentru monitoarele de oraș (app.js), doar pe accessinfo.ro. **monitor.radautiulcivic.ro nu îl încarcă și nu se schimbă.**
- `site_accessinfo/judete/judet.html` + `site/assets/judet.js`: pagina județului și a localității, cu cele trei vederi.
- `site/assets/ziar.js`: titlul scurt și alegerea știrii din față. Testele: `tests/test_ziar.py`.
- `judete/index.php`: la orașele cu monitor complet, Ziarul e la `/ziar/` (deva.accessinfo.ro/ziar/), iar Monitorul rămâne monitorul lor.

## Reguli
- Titlul scurt nu spune nimic în plus față de titlul oficial, care apare întreg dedesubt când diferă. Când trecerea de la „aprobarea taxei” la „taxa” nu e sigură, rămâne forma din act.
- Fără sume scoase automat din documente. Un articol cu sume se scrie de om și se publică doar aprobat (regula rezumatelor).
- În față nu ajung: hotărârile de procedură, cele care numesc o persoană, cele mai vechi de 240 de zile.
- Culori: albastru #0b4296, galben #ffc21a, cerneală #14213a, cer #dcebf8. Font: Overpass; titlurile Ziarului: Sofia Sans Extra Condensed. Ambele sunt găzduite la noi (licență OFL).
- După o schimbare în `stil.css`, `ziar.js`, `titlu.js` sau `acasa.js`, crește numărul de la `?v=` în paginile naționale; paginile de județ îl calculează singure.
- Lucrul local: fluxul „Date de probă pentru pagini” (date-proba.yml) pune pe ramura `date-proba` datele publice ale localităților cerute. Proba pe localități la întâmplare: proba-localitate.yml cu „termeni 12”.
