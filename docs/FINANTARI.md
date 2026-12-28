# Banii atrași: monitor.accessinfo.ro/bani/

Pagina poate apărea pe Google din 29.12.2026, cu acordul lui Luca.

Pagina răspunde la două întrebări: ce investiții se fac și din ce bani; la ce programe putea cere primăria bani și unde apare finanțată.

## Reguli

- „Nu apare pe listă” nu înseamnă „nu a cerut”. Verdictele posibile: a primit; a cerut și a fost respinsă (doar AFM publică respingerile); nu apare pe listă, nu știm dacă a cerut; nu putea cere.
- Eligibilitatea se scrie doar cu temei citit în ghidul oficial (`PUTEA` în `monitor_colector/finantari.py`). Unde condițiile diferă de la apel la apel, se scrie „Depindea de condiții”.
- Suma mare e făcută doar din contracte semnate din 2021 încoace: Anghel Saligny, PNRR, fonduri europene 2021-2027. Separat, niciodată adunate la ea: ce a aprobat AFM, ce e aprobat prin Anghel Saligny fără contract, proiectele prin asociații (ADI), PNDL.
- Un proiect mutat din PNRR în fonduri europene (sau invers) se numără o dată, la suma mai mare.
- Comparația se face cu localități de același tip și cu un număr apropiat de alegători (`banda`).
- Fără nume de persoane: titlurile și motivele de respingere care numesc pe cineva nu se publică. Fișierul „persons” al MIPE nu se folosește.
- Neutru politic: suma nu spune singură cine muncește mai bine.

## Sursele

| Program | De unde | Cât de des |
| --- | --- | --- |
| Anghel Saligny, PNDL | Ministerul Dezvoltării, pe data.gov.ro (se caută singură lista cea mai nouă din set) | la câteva luni |
| PNRR | mfe.gov.ro/pnrr-dashboard, contractele | lunar |
| Fonduri europene 2021-2027 | mfe.gov.ro/map2021, doar proiectele unde primăria e lider | lunar |
| AFM | afm.ro, listele PDF de cereri aprobate, respinse și contestații | când au rezultate |

Site-urile răspund doar din România: le descarcă serverul nostru din cron (`site_accessinfo/verifica/descarca.php`), cu robots.txt respectat. Fluxul `finantari.yml` rulează duminica; cu `descarca=nu` prelucrează doar listele de pe ramura `finantari-date`.

Datele: `judete/date/<județ>/finantari.json` (tot), `judete/date/<județ>/bani.json` (totalurile, pentru cardurile de pe celelalte pagini), `bani/tara.json`. O listă venită pe jumătate nu le înlocuiește pe cele bune.

## Ce lipsește

- AFIR (dezvoltare rurală): site-ul refuză accesul automat; nu ocolim.
- Compania Națională de Investiții: pagina răspunde goală.
- Fondurile europene 2014-2020 și proiectele în care primăria e doar partener.
- Eligibilitatea la AFM apă și canalizare: ghidul (Ordinul 475/2024) nu a putut fi citit.

## Programe deschise

`surse/finantari/deschise.json`: caseta „Se poate cere acum” dispare singură la termen. Un program nou se adaugă doar cu ghidul oficial în față.
