# „Învață pe viu”: educație civică pe fapte din localitate

Pagini: `monitor.accessinfo.ro/invata/` (site_accessinfo/invata/, site/assets/invata.js) și „Întrebarea săptămânii” pe pagina fiecărei localități (site/assets/judet.js, `civicHtml`). Conținutul comun e în `site/assets/civic.js`, stilul în `site/assets/civic.css`.

## Reguli

1. Fiecare explicație răspunde la o întrebare pe care o pune un om, spune ce poate face și își arată temeiul.
2. Exemplul e un fapt din datele localității, cu trimitere la documentul primăriei. Fără exemplu potrivit, rămâne doar regula: nu se inventează și nu se împrumută de la altă localitate.
3. Hotărârile care numesc o persoană nu se dau ca exemplu.
4. Neutru politic: nu se laudă și nu se critică partide sau aleși. Un exemplu nu se alătură niciodată unei explicații despre nelegalitate.
5. Informații generale, nu consultanță juridică.
6. Răspunsurile la test nu se trimit și nu se păstrează.
7. Un temei nou se verifică în forma consolidată înainte de publicare și se trece în tabelul de mai jos.

## Verificarea exemplelor

Fluxul „Învață pe viu - proba exemplelor” (proba-invata.yml; `localitati`: „cluj/turda ilfov/otopeni” sau un număr) calculează exemplele pe datele publicate, fără să deschidă site-ul. Se citesc cu ochiul: nume de persoane, subiect nepotrivit, titluri stricate. Un exemplu e cel mult de 550 de zile, iar un proiect, de 60. Dacă protecția găzduirii cere verificare („One moment, please...”) în capturi.yml, nu se ocolește și nu se insistă.

O hotărâre despre taxele anului X, fără dată, nu se dă ca exemplu „din anul X”: de regulă s-a votat în anul dinainte. Un referat, un raport sau un amendament nu e „cel mai nou proiect”.

## Temeiuri, verificate la 24.12.2026

| Regula | Temeiul | Sursa |
|---|---|---|
| Ședință ordinară cel puțin o dată pe lună | Codul administrativ, art. 133 alin. (1) | infoinstitutii.ro, lege5.ro |
| Convocarea cuprinde data, ora și ordinea de zi | art. 134 alin. (5) | lege5.ro |
| Ședințe publice; cine locuiește în localitate poate asista ori urmări pe internet, potrivit regulamentului | art. 138 alin. (1), (2), (4) | tribonian.ro |
| Votul fiecărui consilier în procesul-verbal; publicare în 3 zile de la aprobare | art. 138 alin. (13), (17) | tribonian.ro |
| Două treimi pentru dobândirea sau înstrăinarea imobilelor; majoritate absolută pentru buget, taxe, patrimoniu; vot secret pentru persoane | art. 139 alin. (2), (3), (6) | lege5.ro |
| Consiliul aprobă taxele și documentațiile tehnico-economice | art. 129 alin. (4) lit. c), d) | lege5.ro |
| Hotărârile ajung la prefect în cel mult 10 zile lucrătoare; prefectul le poate ataca | art. 197 alin. (1), art. 255 | infoinstitutii.ro |
| Inițiativa cetățenească: semnături de cel puțin 5% din populația cu drept de vot | art. 247; Ordinul nr. 25/2021, art. 38 | lege5.ro |
| Anunț cu 30 de zile lucrătoare înainte de avizare; cel puțin 10 zile calendaristice pentru propuneri; dezbatere la cererea unei asociații legal constituite | Legea nr. 52/2003, art. 7 alin. (2), (4), (9) | lege5.ro |
| Răspuns în 10 sau cel mult 30 de zile; reclamație și plângere în 30 de zile; fără taxă de timbru | Legea nr. 544/2001, art. 7, 21, 22 | forma consolidată la 14.12.2026 |
| Contestații la proiectul de buget în 15 zile | Legea nr. 273/2006, art. 39 | lege5.ro |
| Plângere prealabilă în 30 de zile de la comunicarea actului | Legea nr. 554/2004, art. 7 | lege5.ro |
| Domeniul public e inalienabil | Constituția, art. 136 alin. (4) | - |

## „Taxele pe anul viitor” (29.12.2026)

Pagina: `monitor.accessinfo.ro/taxe/` (site_accessinfo/taxe/, site/assets/taxe.js), cu noindex. Datele: `monitor_colector/taxe_an.py`, scrise zilnic la noutăți în
`date/<județ>/taxe.json` și `judete/taxe.json`. Intrări: prima pagină, pagina județului și a localității, monitoarele de oraș (din noiembrie până în aprilie).

- Patru răspunsuri: votat, probabil (titlul nu spune anul), doar proiectul, nu am găsit. „Nu am găsit” nu devine niciodată „nu s-a votat”.
- Răspunsul vine din titlu, iar documentul deschis îl poate îndrepta: un proiect pus printre hotărâri nu e vot (TAXE.md, 2.01.2027). Sumele sunt treaba comparatorului.
- Nu răspund la întrebare: taxa pe camioane, scutirile, majorările pentru o singură clădire, hotărârile revocate. Taxele speciale (salubrizare) apar separat.
- La București, răspunsul e al Consiliului General, pentru toate sectoarele.
- Pagina vorbește din mai despre anul următor. Textele despre lege sunt în `LEGE` din taxe.js, pe ani: pentru 2028 se scriu abia după ce legea e citită; până atunci pagina arată doar regulile generale.
- După termenul de vot, textele trec la trecut („s-a putut vota până pe 31 decembrie 2026”). Un termen trecut, spus ca deschis, e căutat de `proba-localitate.yml` cu „taxe-bani” și localitățile.
- Proba: fluxul „Învață pe viu - proba exemplelor”, cu „taxe” (rândurile despre taxe din toată țara, în jurnal).

| Regula (verificată la 29.12.2026) | Temeiul | Sursa |
|---|---|---|
| Hotărârea pentru 2027 se adoptă sau se modifică până la 31 decembrie 2026 inclusiv | OUG nr. 52/2026 (M. Of. 1.019 din 11.12.2026), art. II alin. (3), (4), (5) | textul de pe anaf.ro |
| Impozitul pe clădiri, teren și mijloacele de transport nu se indexează pentru 2027; consiliul poate vota o cotă suplimentară de 7,3%, separată de cotele adiționale | art. II alin. (1), (2) | anaf.ro |
| Celelalte taxe se indexează prin hotărâre; fără ea, se aplică nivelurile maxime din Codul fiscal, indexate | art. II alin. (3) | anaf.ro |
| Cota pe clădiri nu poate fi mai mică decât cea din 2026 | art. I pct. 4-6 (Codul fiscal, art. 457, 458, 460) | anaf.ro |
| Din 2027, hotărârea se adoptă până la 30 aprilie, pentru anul următor | art. I pct. 12 (Codul fiscal, art. 489^2 alin. (1^1)) | anaf.ro |

De verificat, deci nescrise pe pagină: ce se aplică la casă, teren și mașină dacă nu există niciun vot (ordonanța nu spune); termenele de plată și reducerea pentru plata din timp
în 2027 (Codul fiscal, art. 462, 467, 472). La 29.12.2026, legislatie.just.ro nu a răspuns.

## „Ce poți influența acum” (30.12.2026)

Pagina: `monitor.accessinfo.ro/participa/` (site_accessinfo/participa/, site/assets/participa.js), cu noindex. Datele: `monitor_colector/propuneri.py`, fluxul „Județe - proiectele care primesc
propuneri” (propuneri.yml, zilnic): `judete/propuneri.json` (ce e deschis în țară) și `date/<județ>/propuneri.json`. Intrări: meniul, prima pagină, pagina județului și a localității (cardul apare doar când e ceva deschis).

- Se deschid documentele din ultimele 45 de zile, întâi anunțurile, și se păstrează doar termenul, obiectul și e-mailul primăriei. Documentul nu se păstrează.
- Zilele rămase se arată doar când anunțul spune data. „10 zile de la publicare” se arată ca atare, cu ziua publicării, fără socoteală în locul primăriei.
- Dacă anunțul spune două termene, se ia cel mai apropiat. Termenele de vot, de plată, de dezbatere sau de consultare a documentului nu sunt termene de propuneri.
- Un proiect după care găsim o hotărâre asemănătoare, adoptată de la publicarea lui încoace, trece la „Par deja votate”, cu legătura la ea, chiar dacă termenul din anunț nu a trecut
  (Sebeș: anunț până pe 4 ianuarie 2027, taxele votate pe 21 decembrie 2026). Unde hotărârile unei localități sunt doar cu număr, asta nu se poate vedea.
- Un proiect care privește o persoană sau o locuință nu apare. O adresă de e-mail care pare a unui om nu se preia.
- „Nu am găsit” nu devine niciodată „primăria nu a publicat”.
- Un site care refuză e lăsat în pace 7 zile. Dacă într-o zi refuză peste 40% dintre site-uri, refuzul e al mașinii GitHub și nu se notează.
- Ce scrie omul în modelul de propunere nu pleacă din pagină; „Deschide în e-mail” folosește programul lui de e-mail.
- Proba, 30.12.2026: 1.015 documente din 306 localități (comune, orașe, municipii). 182 cu termen, citite toate cu ochiul: unul singur greșit (termenul de vot al taxelor), reparat și pus în teste.
- Proba se reia cu `ce: proba`; `ce: aseaza` scrie din nou paginile din ce s-a citit deja, fără să deschidă vreun site.

| Regula (verificată la 30.12.2026) | Temeiul |
|---|---|
| Primăria trimite proiectele de acte normative tuturor celor care au depus o cerere pentru asta | Legea nr. 52/2003, art. 7 alin. (1) |
| Cel puțin 10 zile calendaristice pentru propuneri scrise | art. 7 alin. (4) |
| Propunerile se trec într-un registru; se spun articolul, data și datele de contact | art. 7 alin. (5), (6); Normele aprobate prin HG nr. 831/2022, art. 8 |
| Registrul propunerilor e public | Norme, art. 4 alin. (1) lit. i), art. 10 alin. (2) |
| Dezbatere publică, la cererea scrisă a unei asociații legal constituite sau a altei autorități | art. 7 alin. (9) |
| Toate recomandările se analizează; au valoare de recomandare | art. 7 alin. (12), art. 3 lit. d) |
| În situații urgente, procedura e mai scurtă | art. 7 alin. (13) |
| Nepreluarea recomandărilor scrise se justifică în scris | art. 12 alin. (3) |
| Actul normativ are aplicabilitate generală: hotărârile despre o singură persoană nu intră aici | art. 3 lit. a) |

Sursa: textul republicat (M. Of. 749/2013), cu modificarea din OUG nr. 16/2022, și Normele, din copiile publicate de primăriile Caracal și Cernătești. legislatie.just.ro nu a răspuns la
30.12.2026: de confruntat cu forma consolidată la verificarea de la începutul lunii. Anunțurile primăriilor din decembrie 2026 citează aceleași reguli.

## „Ce înseamnă”: cuvintele grele, lângă hotărâre (31.12.2026)

Sub titlul unei hotărâri sau al unui proiect apar cel mult două cuvinte de atins, cu explicația, ce poate face omul și temeiul. Locuri: pagina localității („Ultimele decizii”, „Proiecte”, „Toate
documentele”), pagina județului, căutarea națională; toate la un loc, cu căutare: `monitor.accessinfo.ro/invata/#cuvinte`. Dicționarul și regulile: `site/assets/termeni.js`; stilul: `civic.css`.
Monitoarele de oraș au deocamdată doar GLOSAR din app.js, scris pentru Rădăuți.

- Explicația are cel mult 230 de semne și se potrivește oricărei localități. Spune ce înseamnă cuvântul, nu dacă hotărârea e bună sau rea.
- Orice regulă de lege are temei citit. Unde legea nu a putut fi citită, rămâne doar sensul cuvântului, fără „trebuie”, termene sau procente (de exemplu carte funciară, registrul agricol, taxă specială).
- Ordinea din dicționar hotărăște ce două cuvinte se arată: întâi cele mai greu de ghicit. Explicația largă o acoperă pe cea îngustă (`ACOPERA`).
- `nu` ține cazurile confundate la probă: servitutea „de trecere” nu e trecerea între domenii, AGA unei asociații nu e a unei societăți, o plângere respinsă nu revocă nimic, „fără licitație”.
- Un cuvânt nou: întâi titlurile reale (`proba-invata.yml` cu „termeni”), apoi cel puțin nouă perechi bune din zece la proba în browser (`proba-localitate.yml` cu „termeni 12”), apoi un rând în teste.
- Proba, 31.12.2026: 6.400 de titluri din 1.818 localități; aproximativ 60% au cel puțin un cuvânt explicat. Citite cu ochiul: peste 500 de perechi la prima formă (vreo zece greșite, reparate și puse
  în teste), apoi 110 titluri la întâmplare din 110 localități, toate potrivite.

| Ce spune explicația (verificat la 31.12.2026) | Temeiul | Citit în |
|---|---|---|
| Indicatorii: valoarea totală, ce se realizează, durata în luni; SF compară cel puțin două variante; DALI pornește de la expertiza construcției; devizul e pe capitole și se actualizează; nota conceptuală, tema, proiectul tehnic | HG nr. 907/2016, art. 3, 4, 7, 9, 10, 12 | copia Ordinului Arhitecților, versiunea din 23.11.2023 |
| Președintele de ședință: ales dintre consilieri, cel mult 3 luni, conduce ședința și anunță votul | Codul administrativ, art. 123 alin. (1), (4) | textul de pe anaf.ro (forma din 2019) |
| Aparatul de specialitate nu îl cuprinde pe primar și pe viceprimar; organigrama; ADI; UAT | art. 5 lit. g), i), ff), pp), art. 89, 132 | anaf.ro |
| Statul de funcții îl aprobă consiliul | art. 129 alin. (3) lit. c) | anaf.ro |
| Domeniul public și privat, trecerea între ele, inventarul anual, darea în administrare, folosința gratuită, concesiunea cu redevență | art. 286, 289, 296, 297, 303, 306, 349, 354, 355, 361 | anaf.ro |
| Expropriere doar cu despăgubire prealabilă | Constituția, art. 44 alin. (3) | cncd.ro |
| Delegarea gestiunii unui serviciu către un operator | Legea nr. 51/2006, art. 2 | legeaz.net (formă mai veche) |
| PUG pentru toată localitatea; PUZ pentru o zonă; PUD pentru o parcelă față de vecini | Legea nr. 350/2001, art. 46, 47, 48 | copia Ordinului Arhitecților, versiunea din 10.06.2023 |
| Planul de riscuri: ce cuprinde, actualizat anual | Legea nr. 307/2006, art. 1, art. 4 alin. (2) | copia Universității din Bacău (31.01.2022) |
| Venitul minim de incluziune; lucrările lunare de interes local | Legea nr. 196/2016, art. 1, art. 59 alin. (1) | copia Primăriei Târnăveni (2026) |
| Asistentul personal | Legea nr. 448/2006, art. 5 | copie publicată de Primăria Întregalde (2019) |
| Accesoriile: dobânzi, penalități, majorări | Codul de procedură fiscală, art. 1 pct. 12, 29 | forma consolidată la 14.12.2026 |

legislatie.just.ro nu a răspuns nici la 31.12.2026. De confruntat cu forma consolidată la verificarea lunară, întâi Codul administrativ, Legea nr. 51/2006 și Legea nr. 448/2006, citite în forme mai vechi.

## Verificarea lunară, 1.01.2027

legislatie.just.ro nu a răspuns nici azi. Ce s-a putut citi din altă parte:

| Temeiul | Rezultatul | Citit în |
|---|---|---|
| Codul administrativ, art. 5 lit. g), i), ff), pp), art. 123 alin. (1), (4), art. 129 alin. (3) lit. c), alin. (4) lit. c), d), art. 133 alin. (1), art. 134 alin. (5), art. 138 alin. (1), (2), (13), (17), art. 139 alin. (2), (3), (6), art. 197 alin. (1), art. 247, 255 | la fel ca pe site | legislatie.juridice.ro, forma consolidată valabilă 9 - 31 august 2026 (după Legea nr. 165/2026) |
| Legea nr. 52/2003, art. 3, 7 și 12 | la fel ca pe site | copie a formei consolidate valabile la 18.01.2024 |
| OUG nr. 52/2026, art. I pct. 12 și art. II alin. (1)-(5) | la fel ca pe site | anaf.ro |
| Impozitul pe clădiri, teren și mijloace de transport: două rate, până la 31 martie și 30 septembrie; cel mult 50 de lei pe an se plătește o dată, la primul termen; pentru plata întregului an până la 31 martie, reducere de cel mult 10%, cât hotărăște consiliul local | nou, de folosit în „Taxele pe 2027”. OUG nr. 52/2026 nu schimbă aceste articole | Codul fiscal, art. 462, 467, 472 alin. (1)-(3), noulcodfiscal.ro, „2027 actualizat” (site privat) |
| Plângerea prealabilă: 30 de zile de la comunicare; un terț, în cel mult 6 luni de la emiterea actului | la fel ca pe site | Legea nr. 554/2004, art. 7 alin. (1), (3), (7), legeaz.net (fără dată) |

Necitite azi, de reluat la 1 februarie: Legea nr. 273/2006, art. 39; Legea nr. 51/2006; Legea nr. 448/2006; Codul administrativ, art. 286 - 361, și orice schimbare a lui după 31 august 2026.
