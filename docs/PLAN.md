# Portalul de educație civică: planul de lucru

Promisiunea: în două minute afli ce s-a hotărât la tine, ce înseamnă și ce poți face. Treptele: văd, înțeleg, particip, urmăresc. Regulile de conținut și temeiurile legale sunt în EDUCATIE.md, iar strategia pe localitate în LOCALITATI.md.

Se ia primul punct nebifat. Un punct se bifează doar după ce e verificat pe site.

- [x] Cele 13 municipii aprobate la 24.12.2026, pe public.
- [x] Exemplele din „Învață pe viu”, verificate pe 25 de localități reale (fluxul „Învață pe viu - proba exemplelor”).
- [x] „Localitatea mea”: anul în cartonașe, cinci misiuni după profil, pașaport, diplomă, afiș cu cod QR (LOCALITATI.md).
- [x] „Localitatea mea”, verificată pe zece localități reale din fiecare profil: cifre, exemple, misiuni, afiș (fluxul „Localitatea mea - proba pe localități reale”).
- [x] Hotărâri cu subiect la localitățile mici: obiectul și data, citite zilnic din antetul celor mai noi 30 de hotărâri ale fiecărei localități (fluxul „Județe - subiectul hotărârilor”, JUDETE.md). Localități cu cel puțin 8 hotărâri limpezi: 660, față de 310.
- [ ] **Colectarea, pe primul loc (cerut de Luca la 25.12.2026).** La 27.12: 2.095 din 3.186 de localități au hotărâri (1.947 dimineață), 1.311 au din 2026 (1.206), 2.365 au notă. Pe grupe, câte una pe zi, cu numărul de localități câștigate scris în jurnal:
  - (a) site-uri citite fără nicio hotărâre: prima parte făcută la 27.12 (registrele pe alt site, forme noi de publicare). Au rămas 261, din care 117 cu 0-2 pagini deschise. Urmează cityon.ro (10), mol.edigitalizare.ro (9), monitor-local.ro (4, certificat greșit), hotărârile puse pe luni, fără număr. Pe emol.ro (190) și citymanager.online (55) nu avem voie să citim automat: rămân cu legătura;
  - (b) 448 de localități fără site oficial găsit;
  - (c) 784 de localități cu hotărâri, dar fără niciuna din 2026: **următoarea**. Întâi fluxul „Județe - recitirea localităților fără hotărâri” cu `fara_an` (regulile noi pot aduce singure o parte), apoi ce rămâne: site părăsit sau an necitit?
  - (d) 36 care nu au răspuns și 25 necitite.
  Cele care refuză citirea automată (anti-robot, robots.txt) rămân în pace. Cifrele: fluxul „Învață pe viu - proba exemplelor”, cu „stadiu”.
- [x] Banii atrași (cerut de Luca la 26.12.2026): PNRR, Anghel Saligny, PNDL, AFM, fonduri europene, pe fiecare localitate, cu „putea să ceară? a primit?” (docs/FINANTARI.md, fluxul finantari.yml, duminica).
- [ ] Banii atrași, partea a doua: fondurile 2014-2020; AFIR și CNI doar dacă publică liste care se pot citi automat; un program nou deschis = un rând în surse/finantari/deschise.json, doar cu ghidul oficial citit.
- [ ] Calendar abonabil pentru fiecare localitate (textele din cetateni.py, rss() și ics(), spun „Rădăuți”).
- [x] Contorul comun al misiunilor, pornit doar în județele lansate (lansare.php).
- [x] Județul de probă: Suceava, lansat la 25.12.2026 cu acordul lui Luca (fără noindex, adresă principală, sitemap, contor). Alt județ: doar cu acordul lui.
- [ ] Întrebarea zilei: o hotărâre reală pe zi, cu răspuns a doua zi, aceeași pentru tot județul.
- [ ] Harta județului cu cele patru profiluri: ce se vede din fiecare localitate.
- [ ] Afișul lunii pentru școli și biblioteci (varianta pe o lună, nu pe an).
- [ ] Pagina „Ce poți influența acum”: proiectele care primesc propuneri, pe județ, cu zilele rămase.
- [ ] Explicarea termenilor chiar în lista de hotărâri (GLOSAR din app.js).
- [ ] Bugetul pe înțelesul tuturor (sezonul începe după legea bugetului de stat).
- [ ] Fișa de lecție „Cererea de informații”.
- [ ] Fișa de lecție „Bugetul clasei”.
- [ ] „Ce s-a ales de asta?”: firul unei lucrări, probă pe un oraș.
- [ ] Comparația cu localități asemănătoare.
- [ ] În căutare, și hotărârile cu subiect, dar fără dată (cele mai vechi de 30 pe localitate, de exemplu la Sebeș): așezate după an și număr.
- [ ] Orașele de reîncercat: Motru, Urziceni, Salonta, Calafat (`_de_reincercat` din sectiuni.json).
- [ ] Cititoare pentru registrele cu JavaScript: Craiova, Brașov, Constanța, Galați, apoi restul.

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
