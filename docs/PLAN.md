# Portalul de educație civică: planul de lucru

Promisiunea: în două minute afli ce s-a hotărât la tine, ce înseamnă și ce poți face. Treptele: văd, înțeleg, particip, urmăresc. Regulile de conținut și temeiurile legale sunt în EDUCATIE.md, iar strategia pe localitate în LOCALITATI.md.

Un punct se bifează doar după ce e verificat pe site. Lucrul merge în trei runde automate (cerute de Luca la 29.12.2026: „programează-ți sarcini constant, vreau ca acest portal să fie the best, cu scop de informare și educație civică”). Fiecare rundă ia primul punct nebifat din partea ei; rundele nu se suprapun.

## Dimineața: datele (05:26, zilnic)

- [ ] **Colectarea, pe primul loc (cerut de Luca la 25.12.2026).** La 29.12: 2.218 din 3.186 de localități au hotărâri (2.099 ieri), 1.502 au din 2026 (1.401 ieri), 2.384 au notă. Pe grupe, câte una pe zi, cu numărul de localități câștigate scris în jurnal:
  - (a) site-uri citite fără nicio hotărâre: prima parte făcută la 27.12 (registrele pe alt site, forme noi de publicare), a doua la 29.12 (site-urile Hirama și mol-uat.ro). Au rămas 318 (cu cele găsite la grupa b), din care 142 cu 0-2 pagini deschise: **următoarea**. Întâi cityon.ro (10, plus câteva din Bihor), mol.edigitalizare.ro (9), hotărârile puse pe categorii în site-urile Hirama, softpublic.ro (Vrancea; cere acordul lui Luca, fiindcă pagina folosește o cheie de acces), monitor-local.ro (4, certificat greșit), hotărârile puse pe luni, fără număr. Pe emol.ro (190) și citymanager.online (55) nu avem voie să citim automat: rămân cu legătura;
  - (b) localități fără site oficial găsit: făcută la 29.12. Din 474 au rămas 141 (peste un sfert în Argeș); restul aveau site, dar la o adresă neobișnuită, cu scrierea veche
    („Rîmnicelu”) sau cu numele maghiar. Cele găsite azi care au refuzat citirea trec din nou la rândul lor săptămânal. Rămân de căutat, de om sau cu altă sursă, cele 141;
  - (c) localități cu hotărâri, dar fără niciuna din 2026: prima parte făcută la 28.12 (778 dimineață, 698 seara). Din 320 luate la întâmplare: aproximativ un sfert își țin hotărârile pe emol.ro sau citymanager.online (nu avem voie să citim automat), restul fie nu publică pe site hotărâri din 2026, fie le pun fără număr. Multe au refuzat azi citirea; trec din nou la rândul lor săptămânal. De făcut: documentele cu toate hotărârile unei ședințe („HCL ședința 16.03”, „hotărâri ședința 20.11.2026”), arătate ca atare, fără să fie numărate;
  - (d) 36 care nu au răspuns și 25 necitite.
  Cele care refuză citirea automată (anti-robot, robots.txt) rămân în pace. Cifrele: fluxul „Învață pe viu - proba exemplelor”, cu „stadiu”.
- [ ] **Verificatorul de transparență greșește prea des cu „nu am găsit”.** La 29.12.2026, site-urile din Suceava au fost citite a doua oară, mult mai adânc (`tools/a_doua_citire.js`): cam un sfert din „nu am găsit” erau, de fapt, pe site (documente fără text pe legătură, pagini după primele 80, monitorul oficial ținut pe altă platformă, butoane care deschid pagina prin JavaScript). De făcut: citirea adâncă devine a doua treaptă a verificatorului, iar nota se schimbă doar după ea; până atunci, „nu am găsit” se arată ca atare, niciodată ca „lipsește”.
- [ ] **Domenii expirate.** Cârlibaba și Grămești aveau în listă adrese scoase la vânzare (la 29.12 s-au găsit site-urile noi ale amândurora). primarianucsoara.ro (Argeș) e ocupat de o reclamă la cazinou; de azi asemenea pagini nu mai sunt acceptate la căutare, dar lista veche nu a fost trecută prin regula nouă. De căutat în toată țara: pagini care duc la vânzători de domenii (nameshift, sedo, afternic, dan.com, „buy this domain”), și scoase din legături.
- [ ] La comune, textele spun „orașul tău” și „banii orașului” (monitoarele Bilca, Frătăuții Noi, Frătăuții Vechi): „comuna ta”, „banii comunei”.
- [ ] Orașele de reîncercat: Motru, Urziceni, Salonta, Calafat (`_de_reincercat` din sectiuni.json).
- [ ] Cititoare pentru registrele cu JavaScript: Craiova, Brașov, Constanța, Galați, apoi restul.
- [ ] În căutare, și hotărârile cu subiect, dar fără dată (cele mai vechi de 30 pe localitate, de exemplu la Sebeș): așezate după an și număr.
- [ ] Banii atrași, partea a doua: fondurile 2014-2020; AFIR și CNI doar dacă publică liste care se pot citi automat; un program nou deschis = un rând în surse/finantari/deschise.json, doar cu ghidul oficial citit.

## La prânz: informare și educație civică (13:37, zilnic)

O singură funcție pe rundă, dusă până la capăt. Întâi se verifică pe date că se poate și cât de exact iese; sub 9 exemple corecte din 10, funcția nu apare pe site, iar cauza se notează aici.

- [ ] „Taxele pe 2027”, continuarea (pagina e publică din 29.12.2026): un control pe documentul original la zece hotărâri (la 29.12 s-au citit doar titlurile); din ianuarie, textele trec singure la „termenul a fost”; termenele de plată și reducerea de la 31 martie, după ce se citește Codul fiscal în forma în vigoare (art. 462, 467, 472). Se face la controlul de duminică, nu ține rândul funcțiilor noi.
- [ ] Pagina „Ce poți influența acum”: proiectele care primesc propuneri, pe județ, cu zilele rămase. Zilele rămase se arată doar unde anunțul spune termenul; se spune cum trimiți o propunere, cu temei din Legea 52/2003.
- [ ] Explicarea termenilor chiar în lista de hotărâri (GLOSAR din app.js).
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
