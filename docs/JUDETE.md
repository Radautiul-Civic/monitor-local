# Platforma pe județe (<județ>.accessinfo.ro)

- **Listele**: `surse/judete/<județ>.json`, 3.186 de localități (AEP 2024: SIRUTA, primar, mandate). Site-urile oficiale: `tools/judete_lista.py --site-uri`, fluxul „Județe - site-urile primăriilor” (Wikidata + adrese obișnuite, acceptate doar dacă pagina numește localitatea și județul).
- **Colectarea**: fluxul „Județe - colectare și clasament” (`judete.yml`): verificatorul de transparență, apoi `monitor_colector/national.py` (listă de hotărâri, fără descărcarea documentelor). În fiecare noapte 6 județe, cele fără date sau cele mai vechi. Cât mai sunt județe fără date, rularea o pornește pe următoarea (`continua=da`).
- **Pe hosting**: `accessinfo/judete/date/<județ>/judet.json` și `loc/<localitate>.json`, `accessinfo/clasament/<județ>.json`; `accessinfo/judete/date/index.json` alimentează lista județelor de pe prima pagină.
- **Paginile**: `site_accessinfo/judete/` (index.php + judet.html) și `site/assets/judet.js`. Merg la `monitor.accessinfo.ro/judete/<județ>/`; un subdomeniu `<județ>.accessinfo.ro` are nevoie doar de document root = folderul `accessinfo/judete` de pe hosting.
- **Reguli schimbate la extragere**: se mărește `VERSIUNE` în national.py; listele strânse cu regulile vechi se recitesc singure la pasul `index`.
- **Site-uri care refuză**: unele găzduiri refuză din când în când calculatoarele GitHub (403 sau pagină anti-robot). Nu ocolim refuzul: rămân datele strânse înainte și se reîncearcă la rândul următor.

## Site-ul e chiar al primăriei? (22.12.2026)

Pentru câteva orașe (Târgu Jiu, Piatra-Neamț, Costești, Băile Herculane, Doicești) căutarea automată alesese portaluri de turism sau
de promovare, care primeau apoi note mici pe nedrept. De aceea:

- o adresă găsită automat e acceptată doar dacă pagina are cel puțin trei semne de primărie (hotărâri, declarații, Legea 544 etc.) sau
  dacă adresa e de forma primaria…, comuna…, municipiul…; `judete-site.yml` cu `reverifica=da` le trece pe toate din nou;
- un scor sub 25 nu se publică (`SCOR_NESIGUR` în `clasament.py`): de regulă n-am putut citi site-ul;
- când se schimbă site-ul unei localități, hotărârile strânse de pe cel vechi se scot (`corecteaza` în `national.py`).

## Știrile localităților
`monitor_colector/presa.py` + `surse/presa/publicatii.json` + `presa.yml` (de patru ori pe zi): titlul, data, publicația și legătura,
din fluxurile RSS ale presei locale. Un articol ajunge la o localitate doar dacă o numește limpede. Accidentele, infracțiunile și
decesele nu se preiau. O publicație intră doar cu flux activ și cu articole despre județ. Fără publicații citite: Constanța, Mehedinți.
