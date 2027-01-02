# Articolele scurte despre hotărâri (hotărât de Luca la 2.01.2027)

O hotărâre explicată pe înțelesul omului, cu sumele din document: ce s-a hotărât, ce înseamnă, ce poți face. **Le aprobă Luca**, în zona internă, începând cu județul Suceava. Nimic nu apare pe site fără apăsarea lui pe „Aprobă și publică”.

## Drumul
1. `articole.yml`, „texte”: textul hotărârilor recente care merită explicate (aceeași alegere ca pe pagină, `ziar.js`), criptat, pe o ramură temporară. Se șterge cu „sterge”.
2. Ciorna se scrie după regulile de mai jos și se trimite cu `python tools/articole.py trimite ciorne.json` (criptată). Ajunge la monitor.accessinfo.ro/intern/articole/ (parola zonei interne).
3. Luca citește, corectează, aprobă sau respinge. Aprobate: `judete/date/<județ>/articole.json`. O ciornă hotărâtă deja nu se mai suprascrie.
4. Pe pagina localității, hotărârea explicată trece în față (cel mult 120 de zile), iar pagina hotărârii arată textul și sumele. Un articol se poate schimba sau scoate oricând din panou.

## Cum se scrie
- Doar din textul hotărârii. Fiecare sumă are citatul ei din document (`citate`); `articole.fara_dovada` arată numerele fără dovadă. Ce nu e clar în document nu se scrie, iar îndoiala se trece la `nota`, pentru Luca.
- Ce calculăm noi („o familie de trei plătește 36 de lei pe lună”) se vede că e exemplu și stă la „Ce înseamnă”.
- Titlu de cel mult 110 semne, fără exclamații. Propoziții scurte, fără linia lungă de pauză. Fără nume de persoane, neutru politic, fără aprecieri.
- „Ce poți face”: un pas concret (de exemplu întrebarea către primărie). O afirmație despre lege are temei din EDUCATIE.md.
- Depozitul și jurnalele sunt publice: ciornele și textele nu se pun niciodată în ele necriptate.
