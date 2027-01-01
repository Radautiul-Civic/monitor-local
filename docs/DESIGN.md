# Designul portalului AccessInfo: „Un singur portal” (1.01.2027)

Aprobat de Luca la 1.01.2027, pentru tot portalul. Înlocuiește varianta din aceeași zi cu două vederi („Ziarul” și „Monitorul”), care îi punea pe oameni să aleagă între două feluri de a citi același lucru.

**Scopul, din strategie:** în două minute afli ce s-a hotărât la tine, ce înseamnă și ce poți face. Orice pagină nouă se judecă după întrebarea asta.

## Cum e făcut
- **O singură pagină pentru fiecare localitate**, fără comutator. Cine vrea mai mult apasă mai departe.
- **Același meniu peste tot:** Hotărâri, Bani, Consiliul, Implică-te (la județe, Localități în loc de Consiliul; pe paginile naționale, Județe). Pe telefon stă jos, cu „Acasă”. Nu se adaugă al cincilea cuvânt.
- **Fiecare hotărâre se citește în trei pași:** ce s-a hotărât, ce înseamnă, ce poți face. Aceiași pași pe prima pagină, pe pagina hotărârii (`#h/<număr>-<an>`) și la localitățile despre care știm puțin („Ce am găsit”).
- **Trei niveluri, trei înfățișări** (cerute de Luca la 1.01.2027: „la fiecare județ, să se înțeleagă că e monitor județean. Iar doar la localități punem semnul”):
  - **România** (prima pagină): câmp albastru, „Ce s-a hotărât la tine?” și harta țării; județele se aprind galben după hotărârile din ultimele șapte zile (`judete` din `judete/azi.json`). Apoi hotărârea zilei în trei pași, temele desenate, hotărâri recente, lista monitoarelor județene.
  - **Județul:** „Monitorul județean Suceava”, stema și harta localităților, pe fond de cer; întâi „De la Consiliul Județean”, apoi „De la primăriile din județ”. Fără indicator, fără peisaj, fără panoul cu chenar alb. La fel pagina consiliului județean și cea a tuturor consiliilor.
  - **Localitatea:** indicatorul rutier cu numele ei, peste peisaj. Semnul nu apare nicăieri altundeva (Bucureștiul și sectoarele sunt localități).
- **Prima pagină a localității:** indicatorul cu numele ei, „Ce vrei să afli?”, hotărârea din față, alte hotărâri recente, trei pași de implicare, pe ce se duc banii, cine hotărăște, presa locală.
- Cuvintele „Ziarul” și „Monitorul” nu apar în pagini ca nume de secțiuni.

## Unde e fiecare lucru
- `site/assets/stil.css`: culori, font, antet, meniu, indicatorul, drumul cu trei pași, listele. Se încarcă primul pe toate paginile portalului.
- `site_accessinfo/judete/judet.html` + `site/assets/judet.js`: pagina județului și a localității. Secțiunile sunt `#hotarari`, `#bani`, `#consiliul`, `#implica` (la județ, `#localitati`); adresele vechi (`#ziar`, `#monitor`, `#hcl`, `#clasament`...) duc la locul lor.
- `site/assets/harta.js`: harta din capul primei pagini și al monitorului județean. Pe telefon, prima atingere spune numele locului, a doua îl deschide.
- `judete/index.php`, `date/consiliu-noi.json`: cele mai noi 30 de hotărâri ale consiliului județean, pentru prima pagină a județului.
- `site/assets/img/teme/`: desenele temelor de pe prima pagină, făcute de noi.
- `site/assets/ziar.js`: titlul scurt, alegerea hotărârii din față, explicația generală a temei, pasul de făcut și căutarea pe înțelesul omului („gunoi” găsește și „salubrizare”). Testele: `tests/test_ziar.py`.
- `judete/index.php`: meniul și adresele. Orașele cu monitor complet au aceeași primă pagină; toate datele lor sunt la `/detalii/` (deva.accessinfo.ro/detalii/), unde duc Hotărâri, Bani și Consiliul. `/ziar/` duce la pagina localității.
- `monitor_colector/uat_intern.py` (`pagina_uat`, `meniu`) + `site/assets/stil-oras.css`: meniul și culorile din `/detalii/`. **monitor.radautiulcivic.ro nu le încarcă și nu se schimbă.**
- `site/assets/meniu.js`: paginile tematice deschise dintr-o localitate (`?judet=&loc=`) păstrează drumul înapoi la ea.

## Reguli
- Titlul scurt nu spune nimic în plus față de titlul oficial, care apare întreg când diferă mult. Când trecerea de la „aprobarea taxei” la „taxa” nu e sigură, rămâne forma din act.
- „Ce înseamnă” vine din dicționar (`termeni.js`); fără cuvânt potrivit, o explicație generală a temei, adevărată la orice hotărâre de felul ei. La consiliul județean, explicațiile vorbesc despre județ, nu despre primărie (`LA_JUDET`).
- Fără sume scoase automat din documente. Un articol cu sume se scrie de om și se publică doar aprobat.
- În față nu ajung: hotărârile de procedură, cele care numesc o persoană, cele mai vechi de 240 de zile.
- „Implică-te, începe de aici” arată cel mult trei pași; restul sunt la „Implică-te”.
- Culori: albastru #0b4296, galben #ffc21a, cerneală #14213a, cer #dcebf8. Font: Overpass, găzduit la noi (licență OFL).
- După o schimbare în `stil.css`, `ziar.js`, `titlu.js`, `acasa.js` sau `meniu.js`, crește numărul de la `?v=` în paginile naționale; paginile de județ îl calculează singure.
- Lucrul local: fluxul „Date de probă pentru pagini” (date-proba.yml) pune pe ramura `date-proba` datele publice ale localităților cerute. Proba pe localități la întâmplare: proba-localitate.yml cu „termeni 12”.

## Logoul „Monitor Local” (cerut de Luca la 1.01.2027)

- **Fiecare cifră e o casă.** Numărul e viu: câte hotărâri noi am găsit în ultimele șapte zile (`total.hotarari7` din `judete/azi.json`). Ultima casă e galbenă. Sub nume scrie mereu ce e numărul: „hotărâri noi în 7 zile”.
- **Fără număr** (date neîncărcate, săptămână fără hotărâri, iconiță, tipar): două case lipite, care fac litera „m”, cu o ușă luminată.
- Desenul: `site/assets/logo.js` (`Logo.intreg(n)`, `Logo.cifre(n)`, `Logo.semn`); culorile: `.logo` și `.lg` din stil.css. Nu se pune un număr fără explicația lui și nu se rotunjește numărul.
- Deocamdată doar pe prima pagină; pe restul paginilor rămâne AccessInfo, până hotărăște Luca.
