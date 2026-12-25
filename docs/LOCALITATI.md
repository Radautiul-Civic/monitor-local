# Strategia pe localitate

Pagina: `monitor.accessinfo.ro/localitatea-mea/?judet=<judet>&loc=<localitate>` (site_accessinfo/localitatea-mea/, site/assets/localitate.js; alegerea localității: alege.js; codul QR: qrcode.js, MIT). Intrări: prima pagină, pagina fiecărei localități (`anulHtml` din judet.js), monitoarele de oraș.

## De ce misiuni, nu doar informații

Într-un experiment din Zambia (775 de tineri, Cambridge University Press, 2025), cursul care dădea doar informații a crescut cunoștințele, dar nu și intenția de a participa. Același curs, cu încurajarea de a-ți pune un scop, de a face un plan concret și de a acționa în grup, a crescut participarea femeilor. De aceea fiecare misiune e mică, are o zi în calendar și se poate face în cinci.

## Cele patru profiluri (`cifre` din localitate.js; numărătoarea: tools/profil_localitati.py)

| Profil | Când | Ce misiuni primește |
|---|---|---|
| vedere | cel puțin 8 hotărâri recente cu subiect și dată | găsește o hotărâre, cine te reprezintă, vezi cum s-a votat (sau cere un document), mergi la o ședință, spune-i unui vecin |
| jumatate | 1-7 | la fel |
| numere | hotărâri recente, dar fără subiect | deschide o hotărâre, cine te reprezintă, mergi la o ședință, cere lista hotărârilor, spune-i unui vecin |
| nevazuta | nimic găsit | drum la avizier, verifică site-ul primăriei, cine te reprezintă, cere hotărârile din ultimele trei luni, spune-i unui vecin |

## Reguli

1. „Nu am găsit” nu înseamnă „primăria ascunde”. Nu se scrie altfel.
2. Fără clasamente între oameni și fără puncte. Pașaportul are trei trepte: Curios (1), Informat (3), Implicat (5).
3. Nimic din ce face omul nu pleacă de pe dispozitivul lui (localStorage „pasaport”). Singura excepție e contorul comun (judete/misiuni.php), aprobat de Luca pe 24.12.2026: trimite doar localitatea, fără IP, cont sau misiunea făcută; cifra apare de la 10 în sus. E pornit doar în județele lansate (`site_accessinfo/judete/lansare.php`); Suceava, din 25.12.2026.
4. Cartonașele și afișul folosesc doar hotărâri cu subiect clar, fără nume de persoane (`Civic.date`, `cuNume`).
5. Comparațiile (teme, luna cea mai plină) apar doar unde avem cel puțin 70% din numerele anului. Sub 40%, cartonașul spune numărul ultimei hotărâri și câte am găsit.
6. Diploma arată misiunile făcute, nu note.
7. În ianuarie și februarie se povestește anul încheiat; din martie, anul în curs.
8. Anul unei hotărâri e anul adoptării. „HCL 244, taxe și impozite 2026”, urcată în decembrie 2025, e din 2025 (`indreapta` din national.py). Unde nu se vede limpede, rândul rămâne cum l-am citit.
9. Afișul încape pe o singură pagină A4: titlurile se scurtează la 125 de semne.

## Verificarea

Fluxul „Localitatea mea - proba pe localități reale” (proba-localitate.yml, tools/proba_localitate.py): paginile din depozit cu datele publicate, într-un browser, fără să treacă prin site. `localitati`: un număr (atâtea din fiecare profil) sau „cluj/turda arad/lipova”; `poze`: capturi pe ramura „capturi”. Socotește cifrele încă o dată, face cele cinci misiuni, numără paginile afișului și caută texte stricate; exemplele se citesc cu ochiul. Contorul comun nu se atinge. Se rulează după orice schimbare în localitate.js, civic.js sau titlu.js.
