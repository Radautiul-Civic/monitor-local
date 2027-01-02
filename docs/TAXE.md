# Comparatorul de taxe („Cât plătești în 2027?”)

Pagina: `monitor.accessinfo.ro/taxe/` (site_accessinfo/taxe/, site/assets/comparator.js, comparator.css), cu noindex. Cerut de Luca la 1.01.2027: pe județe, cu legături în localități,
comparație cu localități asemănătoare și anii din urmă. Sub comparator rămâne „a votat consiliul?” (taxe.js, EDUCATIE.md).

## Ce se arată

- **Exemple fixe**, aceleași peste tot: casă de 100 mp din cărămidă sau beton, cu toate instalațiile, în zona A; mașină de 1,6 litri Euro 6; mașină de 1,9 litri Euro 4.
- Casa = 100 mp × valoarea pe metru pătrat × coeficientul zonei A × cota votată. Coeficientul zonei A vine din rangul localității: București 2,60, rangul I 2,50, celelalte municipii 2,40, orașe 2,30,
  comune 1,10 (Codul fiscal, art. 457 alin. (6); rangurile: Legea nr. 351/2001). Verificat la 1.01.2027 pe hotărârile a 50 de orașe și municipii.
- Mașina = lei pentru fiecare 200 cmc începuți: 1,6 litri = 8, 1,9 litri = 10 (art. 470).
- Localități asemănătoare: același fel (municipiu, oraș, comună), cele mai apropiate zece ca număr de alegători (AEP). Bugetul încă nu intră: lista oficială nu a putut fi descărcată.

## De unde vin cifrele

- `monitor_colector/taxe_sume.py` deschide hotărârea anuală (și anexele ei, și registrul regista.ro), cu recunoașterea paginilor scanate, inclusiv a celor întoarse. Nu se păstrează documentul sau textul lui.
- `monitor_colector/taxe_cifre.py` scoate cifrele cu reguli, fără model de limbaj: cota caselor, valoarea pe metru pătrat, factorul la mașini, cei 7,3%, reducerea, gunoiul. Fiecare cifră are citatul ei.
- Tabelele legii au proporții fixe; un rând citit greșit nu se potrivește cu celelalte și nu trece.
- `surse/taxe/verificate.json`: cifre verificate de om (Rădăuți); au întâietate.
- `surse/taxe/cifre.json`: tot ce s-a citit la 1-2.01.2027. Ce apare după aceea: fluxul `taxe-sume.yml`, zilnic (`judete/taxe-citite.json` pe hosting). „scrie” reface fișierele paginii.

- O pagină cu multe hotărâri (o listă) dă doar documentul cu numărul căutat; altfel nu se citește nimic, ca să nu se ia taxele altui an.

- **Documentul are ultimul cuvânt** (2.01.2027, `felul_documentului` și `dupa_document` din taxe_an.py): când antetul spune „proiect de hotărâre”, rândul trece la proiecte și nu dă cifre; când documentul nu e despre impozite, pagina
  spune că legătura duce la altceva. Lista: `surse/taxe/documente.json` (controlul) și `_documente` din `judete/taxe-citite.json` (citirea zilnică). Rândurile din regista.ro nu se judecă drept „alta”: rândul poate fi al altui document.

## Reguli

- O sumă apare doar dacă toate numerele ei sunt citite din hotărâre sau vin din lege. Altfel pagina spune că nu am putut citi.
- Cota adițională (art. 489): când documentul o are, casa și mașina nu se mai socotesc.
- Până în 2025, hotărârea votată primăvara era pentru anul următor: dacă are valoarea pe metru pătrat a legii de anul viitor, nu se arată la anul acela (`alt_an`).
- Cota din 2026 sau 2027 mai mică decât cea de dinainte: una dintre ele e citită greșit (art. 457 alin. (1^1) nu lasă cota să scadă), deci nu se arată niciuna.
- Hotărârile pentru 2027 cu 7,3%, votate înainte de 11.12.2026 (OUG nr. 52/2026), nu se numără la „au adăugat” și nu intră în comparații: atunci indexarea era obligatorie, iar consiliul putea reveni până la 31.12.
- Saltul din 2026 vine din Legea nr. 239/2025 (1.492 -> 2.677 lei/mp); se spune pe pagină, ca să nu pară alegerea consiliului.
- Diferența dintre oraș și comună vine din coeficient, deci nu se compară între ele.

## Cât de sigur e

„A votat consiliul?”, control pe document la 2.01.2027: 331 de localități, 248 cu text citit, 241 bune (97%). Se reia cu `taxe-sume.yml`: „texte”, anul și `judete` (textele și ce arată pagina azi, criptate cu cheia dată); „sterge” la sfârșit.

Control la 1-2.01.2027, pe citatul din document: cota, la 175 de localități, cinci greșite (limita legii luată drept cotă votată, cota firmelor, clădirea mixtă); păstrat nivelul (fără 7,3%), 24 din 24;
cu 7,3%, 18 citite toate, una greșită; mașini, 24 din 24. La Rădăuți, citirea automată a dat exact cifrele verificate de om. Comparația de la un an la altul a 936 de cote a scos încă nouă greșeli, aproape
toate în 2022-2025. Toate regulile lor sunt puse în cod și în tests/test_taxe_cifre.py. La anii dinainte de 2026 pot rămâne greșeli de 1-2%.
