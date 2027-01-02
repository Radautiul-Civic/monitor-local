# Portalul de educație civică: planul de lucru

Promisiunea: în două minute afli ce s-a hotărât la tine, ce înseamnă și ce poți face. Treptele: văd, înțeleg, particip, urmăresc. Regulile de conținut și temeiurile legale sunt în EDUCATIE.md, iar strategia pe localitate în LOCALITATI.md.

Un punct se bifează doar după ce e verificat pe site. Lucrul merge în trei runde automate (cerute de Luca la 29.12.2026: „programează-ți sarcini constant, vreau ca acest portal să fie the best, cu scop de informare și educație civică”). Fiecare rundă ia primul punct nebifat din partea ei; rundele nu se suprapun.

## Sprintul până pe 3 ianuarie 2027 (cerut de Luca la 31.12.2026: „plan accelerat”)

Are întâietate față de restul planului. Ținta: la 2 ianuarie seara, șase județe pot fi găsite pe Google (Bacău, Buzău, Vâlcea, Cluj, Botoșani, Olt, aprobate de Luca la 31.12); la 3 ianuarie portalul e
gata de anunțat, iar momentul anunțului și celelalte pagini naționale le hotărăște Luca. **Lista din lansare.php o schimbă doar chatul cu Luca, nu rundele automate.**

- [x] 2.01: prima pagină nouă („Monitor local”, cifre, ghid, strada), scala clară pe hartă; la județe: consiliul județean separat de primării, calendarul pe prima pagină, „Localități” duce la monitorul local (cerute de Luca; DESIGN.md).
- [x] 1.01: designul „Un singur portal” (DESIGN.md), aprobat de Luca: fără comutator, același meniu peste tot, fiecare hotărâre în trei pași. De urmărit de rundele automate: nu se adaugă secțiuni noi în meniu și nici cuvintele „Ziarul” și „Monitorul”.
- [x] 1.01: prima variantă a designului nou, „Ziarul” și „Monitorul”, înlocuită în aceeași zi; proba pe 25 de localități la întâmplare: 0 probleme. Urmează, cu acordul lui: articolele cu sume (calculatorul „cât plătește familia ta”), după ce hotărăște cine le aprobă.
- [x] 31.12: proba subdomeniilor nu mai socotește bună o pagină ținută de protecția găzduirii (toate cele 75 de adrese erau nevăzute, nu bune).
- [x] 31.12: pagina „Despre”: cine îl face, cum lucrăm, ce poate lipsi, datele personale, formularul de contact; legături din toate paginile. Clasamentul spune cât de sigur e.
- [x] 31.12: controlul celor șase județe (`control-judete.yml`): titluri curățate, nume de persoane scoase din paginile publice, registrele care numără rândurile (Câțcău) îndreptate.
- [x] 1.01, runda de dimineață: domeniile expirate, în toată țara (19 adrese îndreptate; niciuna din cele 2.224 de pagini citite nu mai duce la reclame sau la un vânzător de domenii); citirea adâncă a verificatorului e construită,
  probată și pornită pentru Suceava și cele șase județe (`judete.yml`).
- [x] 1.01, runda de prânz, fără funcție nouă: „Localitatea mea”, taxele, banii, „Participă” și „Ce înseamnă”, probate pe 24 de localități (patru din fiecare dintre cele șase județe). Reparat ce a ieșit greșit (jurnalul de mai jos);
  la comune scrie acum „comuna ta” și „banii comunei”.
- [x] 1.01, chatul: pe monitoarele publice ale celorlalte orașe (nu la Rădăuți și nu pe intern), din titlurile care numesc o persoană se scoate doar numele („[nume omis]”); văzut la Slatina. Rădăuțiul se încarcă neschimbat.
- [x] 1.01, chatul: noutățile au rulat cu regulile noi; controlul titlurilor repetat după reparații: sub 1% resturi în toate cele șase județe și în Suceava, niciun nume recunoscut; pagini văzute în browser.
  Numărul din titlu se ia doar la registre (`R_REGISTRU` din national.py): la site-urile obișnuite un titlu poate înșira mai multe hotărâri.
- [x] 1.01, chatul: recitirea celor 19 localități s-a scris; Bălș, Optași-Măgura, Sprâncenata și Beclean au din nou hotărârile, cu numerele bune (Bălș 2020 are doar două documente, fiecare cu mai multe hotărâri).
- [x] 1.01, chatul: reparate titlurile care începeau cu luna sau cu „H. 120”, proiectul urcat de două ori și data de la care se aplică o taxă, luată drept data anunțului (Baia). Văzute în browser: Vâlcea, Botoșani, Salcea.
- [ ] 2.01, chatul: la 1.01 proba subdomeniilor a văzut, de două ori, toate cele 64 de adrese, plus robots.txt și sitemap.xml; la 31.12 nu se vedea niciuna. Nu se știe cauza: se repetă la poartă.
- [x] 2.01, runda de dimineață: notele noi din cele șase județe și din Suceava, controlate (546 de descoperiri citite, 34 de dovezi deschise, toate schimbările de peste 15 puncte). Reparate patru greșeli ale verificatorului; 18 localități au
  primit notă, 15 o notă mai mare, pe drept. În cele șapte județe au rămas fără notă 52 de localități: cele mai multe au refuzat citirea azi și trec la rândul lor săptămânal.
- [x] 2.01, runda de prânz, fără funcție nouă: „Taxele pe 2027”, documentul original la 89 de localități din cele șase județe și la încă 159 din restul țării. 241 din 248 aveau răspunsul și documentul bune; restul, reparate (jurnalul de mai jos).
- [x] 2.01, chatul: poarta de lansare, trecută: 64 din 64 de adrese văzute, cu robots.txt și sitemap.xml; resturi în cel mult 0,25% din titluri, niciun nume; 25 din 27 de documente bune; testele trec. La cererea lui Luca („deschidem”),
  Bacău, Botoșani, Buzău, Cluj, Olt și Vâlcea sunt în lansare.php: pot fi găsite pe Google și au contorul misiunilor pornit.
- [x] 2.01, chatul: articolele cu sume (ARTICOLE.md): primele 12 ciorne, toate din Suceava, sunt în zona internă, la „Articole de aprobat”. Apar pe site doar după aprobarea lui Luca.
- [ ] 3.01, chatul: controlul final și textul anunțului, arătat lui Luca. Seara, controlul de duminică.

**Poarta de lansare**, toate patru: (1) robots.txt și sitemap.xml se văd din afară, fără pagina „One moment, please...” (excepția de la Romarg, cerută de Luca); (2) resturi în cel mult 1% din titlurile
afișate și niciun nume de persoană recunoscut; (3) cel puțin 9 din 10 documente originale au același număr și aceeași dată; (4) testele trec. Dacă lipsește prima, județele rămân pregătite și nu se deschid.

## Dimineața: datele (05:26, zilnic)

- [ ] **Colectarea, pe primul loc (cerut de Luca la 25.12.2026).** La 2.01, la prânz, după căutarea cerută de Luca: 2.538 au hotărâri, 1.805 au din 2026, 648 nu au nimic (735 în ajun), dintre care 265 pe eMOL sau CityManager și 35 fără site găsit. La 2.01, dimineața: 2.461 din 3.186 de localități au hotărâri (2.428 ieri), 1.749 au din 2026 (1.730 ieri), 2.578 au notă (2.493 ieri). Pe grupe, câte una pe zi, cu numărul de localități câștigate scris în jurnal:
  - (a) site-uri citite fără nicio hotărâre: făcută în trei părți (27.12, 29.12 și 30.12). Din 316 dimineața au rămas 220. Ce mai e de făcut acolo: moflocal.ro (Namoloasa,
    Văcăreni), Curtea de Argeș (site nou găsit, lista nu se vede în pagină), fișierele cu toate hotărârile unei luni sau ședințe (vezi c). O parte chiar nu au nimic publicat sau
    au pagina goală. La 2.01: mol.edigitalizare.ro se citește prin browser, dar cele mai multe documente de acolo nu au număr și dată, deci ies puține; softpublic.ro
    (Vrancea) cere dovada că ești om și rămâne în pace. Câteva site-uri își arată lista abia în browser: au câmpul `"browser":1` în surse/judete. Pe
    emol.ro (209) și citymanager.online (64) nu avem voie să citim automat: rămân cu legătura, iar mesajele către cele două platforme așteaptă acordul lui Luca;
  - (b) localități fără site oficial găsit: făcută la 29.12, completată la 30.12. Din 474 au rămas 121 (peste un sfert în Argeș); restul aveau site, dar la o adresă neobișnuită, cu scrierea veche
    („Rîmnicelu”) sau cu numele maghiar. Cele găsite azi care au refuzat citirea trec din nou la rândul lor săptămânal. Căutate din nou la 2.01 (motor de căutare, Wikipedia în engleză, certificate, spațiul comunelor pe judetularges.ro):
    rămân 35; multe din cele găsite atunci stau în spatele verificării „One moment, please” și intră la rândul lor când răspund;
  - (c) localități cu hotărâri, dar fără niciuna din 2026: făcută în două părți (28.12 și 31.12). Din 771 dimineața au rămas 701, citite toate la probă. Din cele 771: 276 își țin
    hotărârile pe emol.ro, citymanager.online sau edigitalizare.ro (nu avem voie să citim automat); vreo 40 au registrul pe regista.ro gol sau cu licența expirată; la restul
    paginile se opresc, de cele mai multe ori, la 2024 sau 2025. Documentele cu mai multe hotărâri la un loc se arată acum pe pagina localității, fără să fie numărate. Rămase: arhivele
    .zip pe ședințe (Zimnicea), articolele cu titlul „Hotărârile nr. 4 - 8 din ...” (Sâmbăta), hotărârile fără număr și fără dată, puse în dosarul anului (Chiochiș). Au refuzat
    citirea azi, deși la probă răspunseseră, și trec la rândul lor săptămânal: Craiva, Costești (Argeș), Corbasca, Havârna, Păltiniș (Botoșani), Sânpetru (Brașov), Borșa (Cluj), Leliceni,
    Ghindari, Suplac, Roznov, Fărcășele, Bogda;
  - (d) începută la 1.01: cele care nu au răspuns se recitesc cu `judete-reluare.yml`, „necitite” (143 de localități). Câștig mic: 7 localități, aproape toate prin adresa bună. Vreo 90 refuză prima pagină (403),
    câteva cer verificare anti-robot, 17 cer JavaScript, iar 16 nu răspund la timp: rămân în pace, se reîncearcă la rândul lor săptămânal;
  - (a), încă o dată: **următoarea** (3.01; la 2.01 rândul a fost al sprintului), cele 172 citite fără nicio hotărâre (`proba-goale.yml`), apoi cele 20 care cer JavaScript.
  Cele care refuză citirea automată (anti-robot, robots.txt) rămân în pace. Cifrele: fluxul „Învață pe viu - proba exemplelor”, cu „stadiu”.
- [ ] **Notele de transparență, în restul țării.** Verificatorul citește din 2.01 site-urile Hirama, pe cele care vin goale și pe cele cu bază scurtă (JUDETE.md). Județele citite înainte de 2.01 au încă note vechi, unele pe nedrept mici:
  se înnoiesc într-o săptămână, prin `judete.yml`. De controlat pe 3.01: Bihor, Bistrița-Năsăud, Brăila, Brașov, Caraș-Severin și Dâmbovița (recitite cu `note-reluare.yml` la 2.01). De văzut apoi: Vâlcea (20 fără notă, aproape toate au refuzat la 2.01) și Obârșia (Olt), a cărei notă a scăzut la recitire de la 48 la 34.
- [ ] **Verificatorul de transparență greșea prea des cu „nu am găsit”.** La 1.01.2027 are o a doua treaptă, doar pentru ce nu s-a găsit din prima: toate fișierele și articolele site-urilor WordPress, până la 250 de pagini,
  cadrele și butoanele care deschid pagina prin JavaScript (`adanc` în `motor.js`; la `judete.yml` are cel mult un minut și jumătate pe site). Potrivirile ei sunt mai stricte (`CONFUZII`), iar un document fără an nu face la zi unul
  vechi. Proba: `verificator.yml` cu „adanc”, care nu scrie nimic. Notele se înnoiesc odată cu fiecare județ, într-o săptămână. Rămase: cuvinte pe care regulile nu le știu („2026” sub „Procese-verbale”, documente fără titlu);
  notele orașelor înrolate (`verificator-noapte.yml`) folosesc încă doar prima treaptă.
- [ ] **Domenii expirate**, continuarea: proba pe toată lista e `proba-site-uri.yml` cu `domenii: da` (`tools/domenii.py`). La 1.01 două din șase mașini GitHub au primit cererea de verificare anti-robot, deci 652 de site-uri nu au fost văzute;
  de acum fiecare citire săptămânală recunoaște singură un domeniu pierdut (`domeniu.py`), iar „stadiu” le numește. De căutat adresa: cele pe care „stadiu” le arată. Fără site bun: Slava Cercheză (pagină de test), Vânju Mare și Pătulele
  (site-ul nu răspunde).
- [ ] Localitățile care publică anunțuri de consultare (87 la 30.12, lista e în `judete/date/<județ>/propuneri.json`): de recitit mai des de o dată pe săptămână, doar pagina lor cu proiecte. Un termen
  e de obicei de 10 zile, deci unele anunțuri se închid înainte să le vedem.
- [ ] Data din subiect luată drept data ședinței: la Horezu, hotărârea 139 („execuția bugetului ... la data de 30.06.2026”) apare ca adoptată pe 30 iunie 2026, iar pagina spune „ultima ședință: 30 iunie”. De verificat și la alte localități.
- [ ] Hotărârile altei localități (găsite la prânz, 2.01, cu `proba-invata.yml`, „dubluri 2”): Cilieni și Slobozia Conachi, reparate. De văzut: la Cilieni (Olt) recitirea nu a adus nicio hotărâre din 2026;
  Slobozia Conachi (Galați) a rămas cu patru documente din 2018; Dragomirești și Motăieni (Dâmbovița) au 12 documente la fel, iar Mașloc și Ortișoara (Timiș), trei: nu se știe ale cui sunt. Proba se reia lunar.
- [ ] Orașele de reîncercat: Motru, Urziceni, Salonta, Calafat (`_de_reincercat` din sectiuni.json).
- [ ] Cititoare pentru registrele cu JavaScript: Craiova, Brașov, Constanța, Galați, apoi restul.
- [ ] În căutare, și hotărârile cu subiect, dar fără dată (cele mai vechi de 30 pe localitate, de exemplu la Sebeș): așezate după an și număr.
- [ ] Banii atrași, partea a doua: fondurile 2014-2020; AFIR și CNI doar dacă publică liste care se pot citi automat; un program nou deschis = un rând în surse/finantari/deschise.json, doar cu ghidul oficial citit.

## La prânz: informare și educație civică (13:37, zilnic)

O singură funcție pe rundă, dusă până la capăt. Întâi se verifică pe date că se poate și cât de exact iese; sub 9 exemple corecte din 10, funcția nu apare pe site, iar cauza se notează aici.

- [ ] „Taxele pe 2027”, continuarea (pagina e publică din 29.12.2026; controlul pe documentul original, făcut la 2.01.2027): termenele de plată și reducerea de la 31 martie, după ce se citește Codul fiscal dintr-o sursă oficială (art. 462, 467, 472; la 2.01 legislatie.just.ro a dat eroare, mfinante.gov.ro nu a răspuns, iar pe static.anaf.ro s-a deschis doar forma din 2016). Se face la controlul de duminică, nu ține rândul funcțiilor noi.
- [ ] „Ce poți influența acum”, continuarea (pagina e publică din 30.12.2026, rândul funcțiilor noi trece mai departe): anunțurile puse ca pagină, nu ca document, nu intră încă; la anunțurile fără subiect în titlu (Iernut,
  Isaccea) obiectul se citește la prima deschidere reușită; textul din „Învață pe viu” despre propuneri să ducă la /participa/.
- [ ] „Ce înseamnă”, continuarea (publică din 31.12.2026, rândul funcțiilor noi trece mai departe): și în listele monitoarelor de oraș (app.js are GLOSAR-ul lui, scris pentru Rădăuți: „Municipiul Rădăuți”,
  „orașul”; de probat și pentru Rădăuți); cuvinte noi, pe măsură ce apar; confruntarea temeiurilor cu forma consolidată, când răspunde legislatie.just.ro.
- [ ] Calendar abonabil pentru fiecare localitate (textele din cetateni.py, rss() și ics(), spun „Rădăuți”).
- [ ] Banii atrași, câte o adresă pentru fiecare localitate (de exemplu /bani/suceava/bilca/), cu titlu și rezumat scrise de server: așa apare fiecare localitate pe Google și în previzualizarea de pe WhatsApp.
- [ ] Întrebarea zilei: o hotărâre reală pe zi, cu răspuns a doua zi, aceeași pentru tot județul.
- [ ] Comparația cu localități asemănătoare.
- [ ] Fișa de lecție „Cererea de informații”.
- [ ] Fișa de lecție „Bugetul clasei”.
- [ ] Afișul lunii pentru școli și biblioteci (varianta pe o lună, nu pe an).
- [ ] Bugetul pe înțelesul tuturor (sezonul începe după legea bugetului de stat).
- [ ] „Ce s-a ales de asta?”: firul unei lucrări, probă pe un oraș.
- [ ] Harta județului cu cele patru profiluri: ce se vede din fiecare localitate.

## Duminica: controlul (20:19)

Portalul văzut cu ochii unui cetățean: zece localități la întâmplare, pe telefon; cifrele și exemplele, comparate cu documentul original; temeiurile legale în forma în vigoare; texte greu de înțeles; pagini lente sau goale. Întâi se repară ce e greșit, apoi se scriu aici cel mult două idei noi. Ideile care schimbă ce e public, cine e contactat sau ce costă așteaptă acordul lui Luca.

## Făcute

- [x] „Ce înseamnă” (31.12.2026): cuvintele grele din titlurile hotărârilor, explicate chiar sub ele, cu ce poți face și temeiul: pe pagina localității, a județului și în căutarea națională; toate la un loc în
  monitor.accessinfo.ro/invata/#cuvinte (EDUCATIE.md; proba: proba-localitate.yml cu „termeni 12”).
- [x] „Ce poți influența acum” (30.12.2026): proiectele care primesc propuneri, până când, modelul de propunere și cererea de a primi proiectele (monitor.accessinfo.ro/participa/, EDUCATIE.md, fluxul
  propuneri.yml, zilnic; proba: proba-localitate.yml cu „participa”).
- [x] „Taxele pe 2027” (29.12.2026): hotărârea sau proiectul fiecărei localități, cu documentul, ce să cauți în el și regulile din OUG 52/2026 (monitor.accessinfo.ro/taxe/, EDUCATIE.md).
- [x] Cele 13 municipii aprobate la 24.12.2026, pe public.
- [x] Exemplele din „Învață pe viu”, verificate pe 25 de localități reale (fluxul „Învață pe viu - proba exemplelor”).
- [x] „Localitatea mea”: anul în cartonașe, cinci misiuni după profil, pașaport, diplomă, afiș cu cod QR (LOCALITATI.md).
- [x] „Localitatea mea”, verificată pe zece localități reale din fiecare profil: cifre, exemple, misiuni, afiș (fluxul „Localitatea mea - proba pe localități reale”).
- [x] Hotărâri cu subiect la localitățile mici: obiectul și data, citite zilnic din antetul celor mai noi 30 de hotărâri ale fiecărei localități (fluxul „Județe - subiectul hotărârilor”, JUDETE.md). Localități cu cel puțin 8 hotărâri limpezi: 660, față de 310.
- [x] Banii atrași (cerut de Luca la 26.12.2026): PNRR, Anghel Saligny, PNDL, AFM, fonduri europene, pe fiecare localitate, cu „putea să ceară? a primit?” (docs/FINANTARI.md, fluxul finantari.yml, duminica).
- [x] Contorul comun al misiunilor, pornit doar în județele lansate (lansare.php).
- [x] Județul de probă: Suceava, lansat la 25.12.2026 cu acordul lui Luca (fără noindex, adresă principală, sitemap, contor). Alt județ: doar cu acordul lui.

## Jurnal

- 24.12.2026: „Învață pe viu” construit: zece întrebări, drumul unei hotărâri, test, fișă de lecție.
- 24.12.2026: cele 13 municipii sunt publice; „Localitatea mea” construită pentru toate cele 3.186 de localități.
- 25.12.2026: Suceava e lansată (indexare și contor); toate cele 42 de județe au fost parcurse o dată (22-24.12); stadiul se vede cu fluxul „Învață pe viu - proba exemplelor”, intrarea „stadiu”.
- 25.12.2026, dimineața: „Localitatea mea”, probată în browser pe 40 de localități, câte zece din fiecare profil. Reparate: textul cererii de documente (era stricat unde nu știm data unei ședințe), afișul (ieșea pe două pagini), hotărârile de la sfârșitul anului trecut despre anul în curs (apăreau ca fiind din anul în curs), un expert numit într-un exemplu, resturile din titluri, numărul căutat scris chiar în titlu. Anii se îndreaptă în date la rularea zilnică a noutăților.
- 26.12.2026: hotărârile publicate doar cu număr au primit subiect și dată din documentul lor. Citite aproximativ 15.500 de documente (aproape 11.900 au dat un subiect), fără să se păstreze; 152 de localități nu permit citirea automată și au fost lăsate în pace; actele care numesc o persoană sau o locuință au rămas cu numărul. Căutarea națională: 64.598 de hotărâri din 1.355 de localități (înainte 50.668 din 893). Localități „doar cu numere”: 354, față de 797. Îndreptat și anul hotărârilor votate în decembrie, unde documentul îl spune. Noutățile zilnice lucrează acum la trei județe deodată (prima rulare de azi a durat aproape două ore). Proba în browser: 40 de localități din 40, fără probleme.
- 26.12.2026: misiunile nu se vedeau de pe pagina județului (semnalat de Luca). Acum sunt în meniu, sub căutare (cu alegerea localității), pe pagina fiecărei localități și pe prima pagină a monitoarelor de oraș.
- 26.12.2026: pe prima pagină, cele 12 orașe trecute pe public la 24.12 apăreau cu „Strângem datele” (lipsea fișierul de stadiu): reparat. Clasamentul transparenței se poate deschide pentru orice județ din verifica/. Subdomenii și pentru Bilca, Frătăuții Noi și Frătăuții Vechi.
- 27.12.2026: grupa (a), prima parte. Localități cu hotărâri: 2.095, față de 1.947 dimineața (+148); cu hotărâri din 2026: 1.311, față de 1.206; în căutarea națională: 75.574 de hotărâri din 1.461 de localități, față de 64.598 din 1.355. Câștigul vine din registrele regista.ro și regis-online.ro, din site-urile cu documentele la emitent.ro și cbn-aplicatie-comune și din forme de nume pe care nu le recunoșteam. La 245 de localități am aflat că hotărârile sunt pe emol.ro sau citymanager.online, care nu permit citirea automată: pagina lor spune acum unde sunt și dă legătura, în loc de „nu am găsit”.
- 27.12.2026: 22 de localități cu nume care se repetă în țară aveau site-ul altei localități (de exemplu Valea Lungă din Alba, pe cel din Dâmbovița), deci pagina lor arăta hotărârile altora; alte 6 aveau ca site un catalog sau o pagină a consiliului județean. Scoase cu tot cu notă; la 16 din cele 28 s-a găsit site-ul bun. De acum județul se verifică la fiecare adresă găsită automat.
- 27.12.2026: verificatorul de noapte nu mai urcase scoruri din 23.12 (cu 40 de orașe trecea de o oră și se oprea); acum merge pe patru părți.
- 28.12.2026: grupa (c), prima parte. Localități cu hotărâri din 2026: 1.401, față de 1.318 dimineața (+83); cu hotărâri: 2.099, față de 2.096; în căutarea națională: 89.887 de hotărâri din 1.531 de localități, față de 75.574 din 1.461 ieri. Recitirea a pornit la 1.395 de localități; la 551 mașina GitHub a primit cererea de verificare anti-robot și le-am lăsat pentru rândul lor. Forme noi: anul între „HCL” și număr, anul doar în numele fișierului, dosare pe an și lună, registrul cu linkul „Hotărâre” (JUDETE.md).
- 28.12.2026: un refuz ștergea ce știam despre o localitate (de exemplu legătura către registrul de pe emol.ro). Reparat; la 272 de localități am pus la loc citirea de ieri. Pagina unei localități fără hotărâri recente spune acum din ce an sunt cele mai noi și, unde e cazul, dă legătura către registrul de pe alt site.
- 28.12.2026, luni: exemplele din „Învață pe viu”, verificate pe zece localități. Găsită o hotărâre a Guvernului trecută drept a consiliului (Livezile, Bistrița-Năsăud): nu mai intră, iar cea veche iese la noutățile zilnice. „Localitatea mea”, în browser: 40 din 40 fără probleme.
- 29.12.2026: Luca a aprobat ca pagina „Banii atrași” să apară pe Google; celelalte pagini naționale rămân cu noindex. Lucrul automat s-a împărțit în trei runde: datele, funcțiile pentru cetățeni, controlul de duminică.
- 29.12.2026: a doua citire, adâncă, a site-urilor din județul Suceava (84 din 113 au răspuns). Adrese îndreptate: Cârlibaba și Grămești (domenii expirate, scoase din listă), Șaru Dornei (site găsit).
- 29.12.2026, dimineața: grupa (b). Localități fără site găsit: 141, față de 474. Adresele vin din lista publică a domeniilor .ro, Wikipedia, OpenStreetMap și paginile județelor, iar la numele care se repetă s-a verificat județul. Localități cu hotărâri: 2.218, față de 2.099 (+119, cu tot cu colectarea de noapte); din 2026: 1.502, față de 1.401 (+101); în căutarea națională: 99.050 de hotărâri din 1.609 localități, față de 89.887 din 1.531. O parte din câștig vine din două registre noi (site-urile Hirama și mol-uat.ro) și din legăturile ascunse în datele paginilor cu JavaScript. Citirea a pornit la 941 de localități: 410 nu au răspuns sau au cerut verificare anti-robot și le-am lăsat pentru rândul lor. În browser: 12 din 12 fără probleme.
- 29.12.2026: o localitate al cărei site tocmai se aflase, dar refuza citirea, rămânea cu „fără site oficial găsit”. Reparat: pagina ei dă acum legătura către site. Boțești (Argeș): adresa găsită avea telefoane din Teleorman și a fost scoasă.
- 29.12.2026, la prânz: „Taxele pe 2027”. Pagina spune la fiecare localitate dacă am găsit hotărârea (194 de localități), doar proiectul (242) sau nimic, cu legătura la document. Proba: titlurile celor aproximativ 190 de localități cu vot, citite toate, plus 60 de proiecte la întâmplare; greșelile găsite (taxa pe camioane, hotărâri revocate, un proiect trecut printre hotărâri, măsuri de încasare) au fost reparate și sunt în teste. Documentele originale nu s-au putut deschide din sesiune: control la duminică. Legile, după textul OUG 52/2026 de pe anaf.ro; legislatie.just.ro nu a răspuns.
- 30.12.2026, dimineața: grupa (a), partea a treia. Localități cu hotărâri: 2.407, față de 2.218 ieri (2.229 înainte de lucru); din 2026: 1.622, față de 1.502; în căutarea națională: 112.060 de hotărâri din 1.740 de localități, față de 99.050 din 1.609. Câștigul vine din liste care nu stau în legături obișnuite: registrul comunelor din Bihor, cityon.ro, emitent.ro, site-urile Hirama, cele din Olt, cele din Iași și Vaslui, plus prime pagini care doar trimit mai departe (JUDETE.md). Verificat: din 52 de documente deschise, unul singur avea alt număr decât pagina; „Localitatea mea” 12 din 12 fără probleme; pagina Asău, văzută în browser.
- 30.12.2026: șapte primării aveau la noi o adresă care nu mai era a lor (Curtea de Argeș și Heleșteni duceau la reclame de cazinou). Au adresele bune, iar alte 13 localități au primit site.
- 30.12.2026: robots.txt cu un semn invizibil în față nu era recunoscut, deci s-au citit și pagini care nu voiau (de exemplu registrul din Vețel). Reparat peste tot; acolo rămâne doar legătura.
- 30.12.2026: colectarea de noapte a pornit singură o rundă în plus, fiindcă site-ul nu a răspuns la întrebarea „ce județe au date”. Reparat și verificat: runda următoare s-a oprit singură.
- 30.12.2026, de văzut la controlul de duminică: în „Ce s-a hotărât prin vecini” apare, la Rădăuți, un titlu care e al unui proces-verbal de afișare („Proces verbal afișare HCL 234 - 236 ...”).
- 30.12.2026, la prânz: „Ce poți influența acum”. Proba: 1.015 documente din 306 localități; 182 spuneau termenul, citite toate cu ochiul, unul singur greșit (reparat, în teste). Azi: 13 proiecte deschise în
  7 localități. La Sebeș, anunțul taxelor primea propuneri până pe 4 ianuarie, dar taxele erau votate pe 21 decembrie: asemenea proiecte trec acum la „Par deja votate”. Pagina, văzută publicată la 390 și
  1280 px; ultima variantă, verificată cu datele publicate prin proba din depozit (25 de pagini din 25), fiindcă găzduirea a cerut verificare anti-robot la a doua captură.
- 30.12.2026: la prima citire de probă au răspuns aproape toate site-urile; la a doua, o oră mai târziu, 218 din 306 au refuzat mașina GitHub. Nu s-a insistat: s-au păstrat termenele citite prima dată, iar
  fluxul zilnic (04:23 UTC) reia. Când refuză peste 40%, refuzul nu se trece în contul site-urilor.
- 30.12.2026: legislatie.just.ro nu a răspuns nici azi. Legea nr. 52/2003 și Normele ei au fost citite din copiile publicate de două primării; de confruntat cu forma consolidată.
- 31.12.2026, dimineața: grupa (c), partea a doua. Localități cu hotărâri din 2026: 1.720, față de 1.622 ieri (1.643 înainte de lucru); cu hotărâri: 2.421, față de 2.407 (2.414 înainte); în
  căutarea națională: 123.778 de hotărâri din 1.818 localități, față de 112.060 din 1.740. Forme noi: registrele cu numărul, data și caracterul în coloane (multe site-uri din Bacău), dosarul
  dbmol (Beriu), „hotarare-2026-0001” (Sacu), „H 01 ...” (Eremitu). Citirea a pornit la 1.417 localități; 314 au refuzat sau nu au răspuns și au păstrat ce știam.
- 31.12.2026: documentele cu mai multe hotărâri la un loc sau fără număr în titlu apar pe pagina localității, la „Alte documente cu hotărâri” (de exemplu Fărăgău, Mureș). 17 localități
  fără nicio hotărâre numărată din 2026 au asemenea documente; cartonașul anului din „Localitatea mea” spune asta în loc de „Nicio hotărâre”. Nu se numără și nu intră în căutare.
- 31.12.2026, verificat: 25 de documente deschise (Beriu, Sacu, Eremitu); la 3 antetul nu s-a putut citi, la celelalte numărul e cel de pe pagină; „Localitatea mea”, în browser: 14 localități din 14 fără probleme. Paginile publicate au
  fost văzute o dată; după ultima schimbare de text, găzduirea a cerut verificare anti-robot, deci varianta finală e verificată doar cu proba din depozit, pe datele publicate.
- 31.12.2026: două rulări de ieri eșuaseră. Pagina AccessInfo: legătura FTP căzuse în timpul citirii; acum se deschide din nou singură, o dată. Propunerile: o greșeală de cod, reparată chiar ieri.
- 31.12.2026, la prânz: „Ce înseamnă”. 73 de cuvinte și expresii (deviz general, mandat special, excedent, PUZ), explicate sub titlul hotărârii. Proba: 6.400 de titluri din 1.818 localități; vreo 60%
  au cel puțin un cuvânt explicat. După reparațiile primei citiri (servitutea „de trecere”, AGA la asociații, PUG în loc de PUZ, plângeri respinse), 110 titluri la întâmplare din 110 localități și încă
  vreo 220 de pe paginile a 22 de localități: toate potrivite. Fișierele de pe hosting, comparate prin FTP cu cele din depozit: la fel; paginile, probate în browser cu datele publicate (28 de localități, telefon și calculator): fără probleme.
- 31.12.2026: pagina vie nu s-a putut fotografia: găzduirea a cerut verificare anti-robot la capturi. Nu s-a insistat.
- 31.12.2026: două titluri cu nume de persoane („DL.” lipit de nume, „numita, X”) treceau de filtru și se găseau în căutarea națională. Filtrul e strâns; ies din căutare la următoarele noutăți zilnice. Două
  jurnale ale probelor de azi, care scriseseră titluri cu nume, au fost șterse, iar proba nu le mai scrie.
- 31.12.2026, după-amiaza: sprintul de lansare. Controlul pe Bacău, Buzău, Vâlcea, Cluj, Botoșani și Olt: din aproximativ 13.000 de titluri afișate, vreo 630 aveau resturi (numărul în față, textul paginii,
  nume de fișier codate) și vreo 210 numeau o persoană; după reparații au rămas câteva zeci, respectiv 4, reparate și ele. În toată țara, titlurile care începeau cu „Î” sau „Ș” își pierdeau prima literă
  („Nființarea”): reparat. Titlul care numește o persoană nu se mai scrie pe paginile județelor și ale localităților; rămâne legătura la document.
- 31.12.2026: 58 de documente originale din cele șase județe, comparate cu ce arătăm: 55 bune (la trei, Poduri, Pâncești și Panticeu, cititorul automat recunoscuse greșit textul, iar documentul deschis ne
  dă dreptate). Trei greșite: la Câțcău arătam numărul rândului din registru (reparat), la Mădulari altă zi decât a ședinței, la Mihai Eminescu o hotărâre a biroului electoral.
- 1.01.2027, dimineața: domenii expirate, toată lista. Din 3.102 adrese, 2.224 s-au putut citi și sunt ale primăriilor; 652 au cerut verificare anti-robot (două mașini GitHub din șase) și rămân pentru rândul lor. Îndreptate 19 adrese:
  șase comune aveau la noi un site gol, cu numele lor, făcut de altcineva (Petrova, Coroieni, Mireșu Mare, Dumbrăvești, Bătarci, Moșnița Nouă), iar alte 13 o pagină mutată, goală sau veche. Localități cu hotărâri: 2.428, față de 2.421;
  din 2026: 1.730, față de 1.720; în căutarea națională: 127.996 de hotărâri din 1.857 de localități, față de 123.778 din 1.818. „Localitatea mea”, în browser: 10 din 10 fără probleme; pagina comunei Petrova, văzută pe site.
- 1.01.2027: nota de transparență se face acum în două trepte (JUDETE.md). La ultima probă, 26 din 29 de documente găsite în plus erau bune; la Fântânele (Suceava) nota ar urca de la 27 la 39. Pornită pentru Suceava și cele șase județe;
  notele noi apar în cursul zilei. Găsită și reparată o greșeală a noastră: verificatorul nu se uita la robots.txt. Site-urile care nu permit citirea (de exemplu Primăria Iași) nu mai primesc notă.
- 1.01.2027, schimbarea anului: bilanțul pe 2025 ar fi devenit „vechi” peste noapte, deși cel pe 2026 nu se poate face încă; reparat, se cere din mai. Cifrele „din anul în curs” numără până în martie anul 2026.
- 1.01.2027: „Județe - noutăți” de ieri după-amiază se oprise: mașina GitHub pierduse legătura. Rulată din nou, a mers în mai puțin de jumătate de oră, cu memorie puțină, deci cauza nu era la noi.
- 1.01.2027, verificarea lunară a temeiurilor (EDUCATIE.md): Codul administrativ citit în forma din august 2026, cu Legea nr. 52/2003 și OUG nr. 52/2026: textele de pe site sunt bune. Termenele de plată a impozitelor, citite; de pus în
  „Taxele pe 2027”. legislatie.just.ro nu a răspuns; Legile nr. 273/2006, 51/2006 și 448/2006 rămân de confruntat.
- 1.01.2027, tot de la schimbarea anului: hotărârile despre taxele pe 2027, fără dată în titlu, treceau la noi ca votate în 2027. Regula e reparată și pusă în teste, iar noutățile au fost pornite din nou.
- 1.01.2027, la prânz: citirea în două trepte a mers până la capăt în Suceava și în cele șase județe, iar noutățile lor au fost refăcute (14 hotărâri întoarse din 2027 în 2026). În căutarea națională: 130.724 de hotărâri din 1.858 de
  localități; taxele pe 2027, găsite votate la 352 de localități. Notele noi se controlează la runda de mâine dimineață.
- 1.01.2027, la prânz, runda funcțiilor: cele cinci funcții, probate în browser pe 24 de localități din cele șase județe. Reparate: pagina taxelor spunea și după 31 decembrie că hotărârea „se poate vota” (pe toate localitățile);
  la Horezu, vreo 50 de hotărâri urcate la început de an primeau anul urcării (173/2026 nu putea fi adoptată până pe 15 ianuarie, deci e 173/2025), la fel câteva hotărâri despre taxe (Concești, Negri, Dragoești); hotărârea taxelor apărea ca exemplu de buget (Topana),
  un referat ca „cel mai nou proiect” (Dărmănești), iar în titluri rămânea „Vezi document” (Horezu); o hotărâre cu dată din viitor (Huedin) nu se mai arată.
- 1.01.2027: monitoarele comunelor Bilca, Frătăuții Noi și Frătăuții Vechi spun „comuna ta”, „banii comunei” (`COMUNA` din app.js; la orașe și la Rădăuți nu rulează). Proba nouă: `proba-localitate.yml` cu „monitoare” (45 de pagini din 45
  fără probleme, cu Rădăuțiul și Slatina martori) și cu „taxe-bani” (96 din 96). La achiziții, pe telefon, butoanele de filtrare ieșeau din ecran pe toate monitoarele: reparat.
- 1.01.2027: jurnalul unei probe de azi scrisese numele unui fișier în care apărea o persoană. Jurnalul a fost șters, iar probele și noutățile nu mai scriu asemenea nume.
- 2.01.2027, dimineața: notele de transparență, controlate înainte de lansare. Din 546 de dovezi găsite de a doua treaptă în cele șapte județe, citite toate cu ochiul, cam una din patru era altceva (un formular în loc de lista certificatelor, o
  strategie de contractare în loc de strategia comunei): regulile sunt strânse, iar notele date au fost refăcute fără să se deschidă vreun site (scad, în medie, cu două puncte). Toate cele 17 schimbări de peste 15 puncte au explicație:
  Voineasa (Olt) avea nota altei comune, iar Municipiul Buzău fusese citit doar pe jumătate și a revenit la 83.
- 2.01.2027: la localitățile fără notă cauza era, de multe ori, la noi: verificatorul pierdea toate legăturile unor site-uri (multe comune din Vâlcea) și nu vedea meniul celor făcute cu JavaScript. Reparat. Note noi: Dăești 83,
  Titești 85, Râmnicelu (Buzău) 94, Asău 79, Satu Mare (Suceava) 79, Chiuiești 78; note care erau pe nedrept mici: Câțcău 25 > 76, Strejești 45 > 77, Icoana 38 > 67. Proba pe 21 de localități: 20 de dovezi deschise, 14 cu textul potrivit, 6 doar
  pagini cu liste, fără textul în ele. 86 de site-uri au refuzat azi citirea; nu s-a insistat.
- 2.01.2027: pagina „Verifică o primărie” avea textul închis la culoare pe fond albastru, după schimbarea de stil de ieri: reparată.
- 2.01.2027, colectarea de noapte (Bihor, Bistrița-Năsăud, Brăila, Brașov, Caraș-Severin, Dâmbovița): fără erori. Rulările eșuate din ultima zi erau probe, reluate cu bine în aceeași zi.
- 2.01.2027, la prânz: taxele pe 2027, controlate pe document, nu pe titlu. Deschise hotărârile a 331 din cele 406 localități la care spuneam că am găsit votul; la 248 s-a putut citi textul: 241 bune (în cele șase județe, 84 din 89). Greșite: la
  Hemeiuș, Aghireșu, Roma și Ormeniș documentul pus la hotărâri e un proiect; la Cilieni era hotărârea altei comune; la Robeasca, alt document era pus în față; la Căldăraru, o modificare a taxelor pe 2026. De acum documentul deschis are
  ultimul cuvânt: un proiect nu mai trece drept vot și nu mai dă cifre (TAXE.md).
- 2.01.2027: din 461 de hotărâri arătate la Cilieni (Olt, județ lansat), 332 erau ale comunei Giuvărăști, iar la Slobozia Conachi (Galați), 260 din 264 erau ale comunei Teliucu Inferior (Hunedoara): site-urile celor două primării trimit la ele.
  Scoase, cu regulă și teste. Proba pe toată țara (129.403 hotărâri, 1.887 de localități) nu a mai găsit alt caz mare.
- 2.01.2027: după reparații, 24 de pagini de taxe și 24 de bani, în browser, cu datele publicate: fără probleme. Pagina vie nu s-a putut fotografia (găzduirea a cerut verificare anti-robot); nu s-a insistat.
