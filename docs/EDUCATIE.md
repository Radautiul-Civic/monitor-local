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
- Se spune doar ce scrie în titlu. Nu se dau sume sau cote din document.
- Nu răspund la întrebare: taxa pe camioane, scutirile, majorările pentru o singură clădire, hotărârile revocate. Taxele speciale (salubrizare) apar separat.
- La București, răspunsul e al Consiliului General, pentru toate sectoarele.
- Pagina vorbește din mai despre anul următor. Textele despre lege sunt în `LEGE` din taxe.js, pe ani: pentru 2028 se scriu abia după ce legea e citită; până atunci pagina arată doar regulile generale.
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
