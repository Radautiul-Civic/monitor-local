# Designul portalului AccessInfo: „Un singur portal” (1.01.2027)

Aprobat de Luca la 1.01.2027, pentru tot portalul. Înlocuiește varianta din aceeași zi cu două vederi („Ziarul” și „Monitorul”), care îi punea pe oameni să aleagă între două feluri de a citi același lucru.

**Scopul, din strategie:** în două minute afli ce s-a hotărât la tine, ce înseamnă și ce poți face. Orice pagină nouă se judecă după întrebarea asta.

## Cum e făcut
- **O singură pagină pentru fiecare localitate**, fără comutator. Cine vrea mai mult apasă mai departe.
- **Același meniu peste tot:** Hotărâri, Bani, Consiliul, Implică-te (la județe, Localități în loc de Consiliul; pe paginile naționale, Județe). Pe telefon stă jos, cu „Acasă”. Nu se adaugă al cincilea cuvânt.
- **Fiecare hotărâre se citește în trei pași:** ce s-a hotărât, ce înseamnă, ce poți face. Aceiași pași pe prima pagină, pe pagina hotărârii (`#h/<număr>-<an>`) și la localitățile despre care știm puțin („Ce am găsit”).
- **Trei niveluri, trei înfățișări** (cerute de Luca la 1.01.2027: „la fiecare județ, să se înțeleagă că e monitor județean. Iar doar la localități punem semnul”):
  - **România** (prima pagină, refăcută la 2.01.2027 pentru cine intră prima dată): câmp albastru cu „Monitor local”, pe scurt ce găsești, căutarea și harta țării; banda galbenă „Ce e Monitor local?” cu trei cifre vii (localități, hotărâri, noi în șapte zile; din `judete/index.json` și `judete/azi.json`) și „ce găsești aici”; „Cum îl folosești”, în patru pași desenați; strada (`assets/img/strada.svg`) cu cele opt teme pe ea. Abia apoi hotărârea zilei, hotărârile recente, județele, știrile.
  - **Scala hărții** (`harta.js`): patru trepte cu cifre, mereu la vedere (niciuna găsită, 1 - 9, 10 - 29, 30 și peste; la județ 1 - 4, 5 - 14, 15 și peste). Nu „câteva / multe”.
  - **Județul**: consiliul județean are banda lui albastră, pe toată lățimea; „Primăriile din județ” vine după, cu titlu propriu. Calendarul ședințelor stă pe prima pagină a județului, cu butoanele Toate / Consiliul Județean / Consiliile locale.
  - **„Localități”** (la județ): întâi căutarea și lista, unde tot rândul duce la monitorul local; apoi harta; clasamentul transparenței e ultimul, iar numele din el duc tot la monitorul local.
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
- **Hotărârea din față** (refăcută la 2.01.2027; Luca: „Secțiunea 1 și 2 nu zic mare lucru”): în stânga, „Ce scrie în hotărâre”, una sau două fraze din articolele ei, cuvânt cu cuvânt, cu sumele marcate (`esential.json`, scris de `monitor_colector/esential.py`, fluxul esential.yml, zilnic); în dreapta, pe cine privește, ce înseamnă, ce poți face. Piesa e una singură, `Ziar.fata`, pentru prima pagină, județ și localitate. Când nu avem nimic concret, pagina o spune și arată ce să cauți în document.
- **Cum se alege**: subiectul, cât de nouă e, apoi dacă documentul spune ceva concret (`Ziar.alege`, `Ziar.inFata`). Nu se mai numește „cea mai importantă”; explicația stă sub ea, la „De ce vezi hotărârea asta aici?”.
- Sumele din documente apar singure doar în citate exacte; la scanări, numai dacă a doua recunoaștere dă aceleași cifre, iar frazele cu nume de persoane nu se iau. Un articol cu sume, scris de noi, apare doar după ce îl aprobă Luca (ARTICOLE.md); atunci ia locul citatului.
- În față nu ajung: hotărârile de procedură, cele care numesc o persoană, cele mai vechi de 240 de zile.
- „Implică-te, începe de aici” arată cel mult trei pași; restul sunt la „Implică-te”.
- Culori: albastru #0b4296, galben #ffc21a, cerneală #14213a, cer #dcebf8. Font: Overpass, găzduit la noi (licență OFL).
- După o schimbare în `stil.css`, `ziar.js`, `titlu.js`, `acasa.js` sau `meniu.js`, crește numărul de la `?v=` în paginile naționale; paginile de județ îl calculează singure.
- Lucrul local: fluxul „Date de probă pentru pagini” (date-proba.yml) pune pe ramura `date-proba` datele publice ale localităților cerute. Proba pe localități la întâmplare: proba-localitate.yml cu „termeni 12”.

## Logoul (hotărât de Luca la 1.01.2027)

- **Logoul AccessInfo**, pasărea cu „i”, același ca pe accessinfo.ro. Lângă el scrie „AccessInfo”, iar dedesubt, mic, „Monitor local”. Peste tot la fel: prima pagină, județe, localități, orașe, pagini tematice.
- Fișierul: `site/assets/img/accessinfo.svg`, desenul vectorial al lui `logo-accessinfo.png` din depozitul accessinfo-site (se deschide la culoare pe fond închis). Iconița: `accessinfo-icon.png`. Nu se redesenează și nu se pun cifre în el.
- Varianta cu casele și cifrele a fost respinsă de Luca („foarte urât logo-ul ăla mare”). Semnul e mic și subțire, iar antetul are o linie de 1 px.
