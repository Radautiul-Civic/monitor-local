# Platforma pe județe (<județ>.accessinfo.ro)

- **Listele**: `surse/judete/<județ>.json`, 3.186 de localități (AEP 2024: SIRUTA, primar, mandate). Site-urile oficiale: `tools/judete_lista.py --site-uri`, fluxul „Județe - site-urile primăriilor” (Wikidata + adrese obișnuite, acceptate doar dacă pagina numește localitatea și județul).
- **Colectarea**: fluxul „Județe - colectare și clasament” (`judete.yml`): verificatorul de transparență, apoi `monitor_colector/national.py` (listă de hotărâri, fără descărcarea documentelor). În fiecare noapte 6 județe, cele fără date sau cele mai vechi. Cât mai sunt județe fără date, rularea o pornește pe următoarea (`continua=da`).
- **Pe hosting**: `accessinfo/judete/date/<județ>/judet.json` și `loc/<localitate>.json`, `accessinfo/clasament/<județ>.json`; `accessinfo/judete/date/index.json` alimentează lista județelor de pe prima pagină.
- **Paginile**: `site_accessinfo/judete/` (index.php + judet.html) și `site/assets/judet.js`. Merg la `monitor.accessinfo.ro/judete/<județ>/`; un subdomeniu `<județ>.accessinfo.ro` are nevoie doar de document root = folderul `accessinfo/judete` de pe hosting. La fel subdomeniul unui oraș cu monitor complet, public (`radauti.accessinfo.ro`): index.php îl recunoaște din uat/index.json, dacă numele nu e și al unui județ. DNS-ul e acoperit de `*.accessinfo.ro`; subdomeniul și certificatul se fac în cPanel.
- **Reguli schimbate la extragere**: se mărește `VERSIUNE` în national.py; listele strânse cu regulile vechi se recitesc singure la pasul `index`.
- **Anul adoptării** (25.12.2026): hotărârile de la sfârșitul anului despre anul următor (taxe, rețea școlară, masă lemnoasă) primeau anul despre care vorbesc. `indreapta` din national.py le mută în anul lor doar când se vede limpede, la colectare și la noutățile zilnice; ce a mutat scrie în jurnalul rulării.
- **La început de an** (1.01.2027): în ianuarie și februarie anul nou nu are încă numere cu care să se compare, așa că „taxe 2027” fără dată trecea în 2027. Acum se compară cu numerele anului încheiat (`de_anul_trecut`).
- **Subiectul hotărârilor** (26.12.2026): multe primării publică doar „HCL 124 / 2026”. `monitor_colector/subiecte.py` (fluxul „Județe - subiectul hotărârilor”, zilnic,
  înainte de noutăți) deschide o singură dată documentele celor mai noi 30 de hotărâri fără subiect sau fără dată ale fiecărei localități, citește antetul (textul PDF-ului
  ori recunoașterea primei pagini) și păstrează în `date/<județ>/subiecte.json` doar obiectul și data. Documentul și textul lui nu se păstrează. `aplica` completează
  rândurile la colectare și la noutățile zilnice. Rămân doar cu numărul: actele care numesc o persoană sau o locuință, textul recunoscut greșit, documentele cu alt număr
  decât pe site. O regulă mai strictă se aplică și la ce s-a citit înainte (`revizuieste`), iar titlul se retrage singur. Probă: `ce: proba`, cu localități sau un număr.
- **Monitorul oficial local ținut pe alt site** (27.12.2026): `monitor_colector/registre.py`. Se urmează doar legătura de pe site-ul oficial al primăriei, iar pagina
  registrului trebuie să numească localitatea (unele șabloane au rămas cu legătura altei primării). Se citesc regista.ro (număr, titlu, data adoptării, din tabelul pe
  care îl cere pagina) și regis-online.ro. **Nu permit citirea automată și rămân în pace**: emol.ro (403) și citymanager.online (robots.txt); acolo pagina localității
  spune unde e registrul și dă legătura (`registru` în fișa localității). De făcut: moflocal.ro (Namoloasa, Văcăreni).
- **Site-urile cu JavaScript** (29.12.2026): meniul lor stă în datele paginii, nu în legături; de acolo se iau acum și trimiterile către registre (regista.ro, emol.ro). Se citesc
  în plus registrul din site-urile Hirama Tech (aceleași cereri pe care le face pagina, cu tot cu filtrul ei; 403 = primăria nu folosește registrul lor) și cel mai vechi al
  aceleiași firme, `<comuna>.mol-uat.ro`. Ce cere o pagină de la server se vede cu fluxul „Probă - registru public cu JavaScript”, `nuxt: cereri` (cheile nu ajung în jurnal).
- **Liste care nu stau în legături obișnuite** (30.12.2026, `monitor_colector/forme.py` și cititorii noi din `registre.py`): registrul multor comune din Bihor, pus într-un cadru
  (primarii.aqpa.ro); `<comuna>.cityon.ro`; lista emitent.ro pusă în cadru; categoriile și articolele site-urilor Hirama și monitorul oficial al site-urilor din Olt, din datele
  paginii; butoanele „Vezi lista de documente” ale site-urilor Pancarpatica (Iași, Vaslui, Galați), unde `ari_afisare_document.php?document=...` e chiar documentul; tabelele pe
  care pagina le cere de la propria adresă; prima pagină care doar trimite la „/ro/”; fișierele din contul Drive sau SharePoint al primăriei, când textul spune limpede ce
  hotărâre e. Coloana „dată” a unui tabel poate fi a urcării, deci nu dă anul. Când registrul și titlul spun numere diferite, hotărârea nu intră. Anul unui act citat („Legea
  416/2001”, „modificarea HCL 12 din 2019”) nu mai trece drept anul hotărârii. Ce are o pagină din care nu iese nimic: fluxul „Probă - registru public cu JavaScript”, `nuxt: forma`.
- **Prin browser** (2.01.2027, `monitor_colector/prin_browser.py`): un browser obișnuit, cu numele nostru, deschide pagina publică; se oprește dacă pagina cere dovada că ești om. Îl folosesc
  `mol.edigitalizare.ro` (lista vine singură în pagină, cheia ei nu o atingem; cele mai multe documente nu au număr și dată, deci ies puține) și localitățile cu `"browser":1` în surse/judete.
  Ce vede browserul pe o localitate: fluxul „Probă - localitățile citite prin browser”.
- **Registrul știut dinainte**: câmpul `"registre":[...]` din surse/judete, pentru primăriile al căror site refuză citirea, dar registrul lor de pe altă platformă o permite (Iedera).
- **Comunele din Argeș** cu pagina pe judetularges.ro/web/<comuna>: se citește doar spațiul comunei.
- **Nu se citesc**: softpublic.ro (multe comune din Vrancea), care cere dovada că ești om. Aplicația CityManager
  ținută pe domeniul primăriei (app.<primărie>.ro/_Extern/) are robots.txt care interzice citirea: rămâne legătura.
- **robots.txt cu un semn invizibil în față** (BOM): interdicția nu era recunoscută, deci s-au citit pagini care nu voiau asta. Reparat la 30.12.2026 peste tot (`randuri_robots`).
- **Forme noi de publicare** (27.12.2026): fișierul numit într-un parametru (emitent.ro, `filep.php?fis=...`), fișierele de la cbn-aplicatie-comune (`ServeFile`, unde
  numele stă doar în rând), numele localității între „HCL” și număr, `uat_x_hcl.nr.24_30.10.2026.pdf`, rândul de registru „60 30.12.2025 privind ...”.
- **Recitirea în afara rândului**: fluxul „Județe - recitirea localităților fără hotărâri” (`judete-reluare.yml`), cu `goale` sau `fara_an`; nu atinge notele de
  transparență. De ce un site nu dă nimic: fluxul „Probă - site-urile fără nicio hotărâre” (`proba-goale.yml`), cu rezumatul în jurnal.
- **Fără hotărâri din anul în curs** (28.12.2026, grupa c): proba e în `proba-goale.yml` cu `ce: fara_an` (`tools/fara_an.py`), care spune unde se oprește fiecare site.
  Forme noi: anul între „HCL” și număr („HCL 2026 NR.17”), anul doar în numele fișierului (dacă numărul e același), „Data: 26 august 2026. Nr. 34 Hotărâre privind ...”
  (rămâne doar anul), rândul „33 18.08.2026 Se aprobă ...” cu linkul „Hotărâre” din dosarul hotărârilor. Hotărârile fără an, din dosare pe an și lună
  („.../2026/12/HCL_260.pdf”), primesc anul dosarului doar dacă numerele cresc odată cu lunile (cel puțin șase, din trei luni, fără ianuarie): o arhivă urcată târziu
  nu trece. Paginile cu anul în curs și cel dinainte se citesc înaintea arhivei. „gov_hotararea-nr-150-2024.pdf” e a Guvernului și nu intră.
- **Documente cu mai multe hotărâri la un loc** (31.12.2026, `monitor_colector/grupe.py`): „Hotărâri CL nr. 80 - 81 din 02.11.2026”, „HCL ședința 04.05.2026”, „Hotărâri MARTIE 2026”
  și hotărârile cu dată, dar fără număr. Nu știm ce numere sunt înăuntru, deci nu intră în lista hotărârilor și **nu se numără**: pagina localității le arată la „Alte documente cu
  hotărâri” (`grupe` în fișa localității: data, titlul, adresa, anul). Anul se ia doar din titlu, niciodată din dosarul în care a fost urcat documentul („HCL Sedinta 16.03” rămâne afară).
- **Registre cu coloane** (31.12.2026): „+ 76 18/12/2026 [Caracter normativ ] privind ...” (multe site-uri din Bacău) și „2025 47 24-12-2025 normativ Privind ...”, doar pe paginile
  hotărârilor, nu ale proiectelor sau dispozițiilor; „02-04-2026 20 privind ...” cu fișierul „/hotarari/hcl/2026/020.pdf” (Beriu); „hotarare-2026-0001.pdf” (Sacu); „H 01 ...” sub
  titlul „Hotărâri 2026” (Eremitu); numele prescurtat al comunei între „HCL” și număr („hcl-gh-doja-nr-21-...”). Licența regista.ro a expirat la multe primării (410), iar la altele
  registrul e deschis, dar nu arată niciun rând vizitatorilor (Răcari, Victoria): acolo nu e nimic de citit.
- **Registre care numără rândurile** (31.12.2026, `numar_din_titlu`): la Câțcău (mol-uat.ro) rândul 48 e „HCL nr. 45/22.12.2026”, iar data e a urcării. Când într-un an cel puțin trei titluri încep cu alt număr
  decât rândul, anul acela ia numărul și data din titlu, iar rândurile fără număr în titlu ies.
- **Titlul afișat** (31.12.2026): îl curăță doar `site/assets/titlu.js`, același pe toate paginile. Un titlu care numește o persoană (`Titlu.nume`, aceeași regulă ca `numeste_persoana`) nu se scrie pe pagină:
  paginile județelor lansate se găsesc pe Google. Controlul unui județ înainte de lansare: fluxul „Județe - controlul dinaintea lansării” (`tools/control_judete.py`).
- **Site-uri care refuză**: unele găzduiri refuză din când în când calculatoarele GitHub (403 sau pagină anti-robot), uneori o mașină întreagă, de la prima cerere. Nu ocolim
  refuzul și nu repornim rularea ca să nimerim altă mașină: se reîncearcă la rândul săptămânal. Din 28.12.2026 un refuz nu mai scrie peste ce știam (`imbina`): rămân
  starea, hotărârile și legătura către registru, iar ziua încercării e în `incercat`. Ce s-a șters înainte de regulă se pune la loc cu `judete-reluare.yml`, `ce: refa`.

## Site-ul e chiar al primăriei? (22.12.2026)

Pentru câteva orașe (Târgu Jiu, Piatra-Neamț, Costești, Băile Herculane, Doicești) căutarea automată alesese portaluri de turism sau
de promovare, care primeau apoi note mici pe nedrept. De aceea:

- o adresă găsită automat e acceptată doar dacă pagina are cel puțin trei semne de primărie (hotărâri, declarații, Legea 544 etc.) sau
  dacă adresa e de forma primaria…, comuna…, municipiul…; `judete-site.yml` cu `reverifica=da` le trece pe toate din nou;
- la localitățile cu nume care se repetă în țară (267 de nume) site-ul trebuie să fie din județul nostru: se numără „județul X”, „Consiliul Județean X” și prefixele
  de telefon de pe pagină (`alt_judet` în `tools/judete_lista.py`; `judete-site.yml` cu `omonime=da`). La 27.12.2026: 22 de site-uri ale altei localități și 6 care nu erau ale primăriei (catalog);
  adresa respinsă rămâne în `nu_site`, ca să nu fie găsită din nou;
- un scor sub 25 nu se publică (`SCOR_NESIGUR` în `clasament.py`): de regulă n-am putut citi site-ul;
- când se schimbă site-ul unei localități, hotărârile strânse de pe cel vechi se scot (`corecteaza` în `national.py`).

## Localitățile fără site găsit (29.12.2026, grupa b)

Din 474, doar 141 au rămas fără site: celelalte aveau unul, cu altă adresă decât cele obișnuite. Fluxul „Probă - localitățile fără site găsit” (`tools/cauta_site.py`) adună
adrese din lista publică a domeniilor .ro (Common Crawl), Wikipedia în română și maghiară, OpenStreetMap și paginile consiliilor județene, le încearcă și scrie ce a găsit; nu schimbă
nimic singur. Ajută scrierea veche („birna” pentru Bârna) și numele maghiare („csikmadaras.ro”). Ce se confirmă se trece în `surse/judete/adrese-de-verificat.json`:
`sigur` (văzută cu conținut sau legată de pe pagina județului; rămâne și dacă azi nu răspunde) sau `de_confirmat` (se ia doar dacă pagina numește localitatea și județul). Apoi
`judete-site.yml` și `judete-reluare.yml` cu `goale`. La numele care se repetă în țară se verifică județul cu intrarea `verifica`.
Unele domenii de primării au expirat și sunt ocupate de reclame la cazinouri (primarianucsoara.ro): `OCUPAT` în `tools/judete_lista.py` le respinge.

**Domenii pierdute de primării** (30.12.2026): la Curtea de Argeș și Heleșteni adresa veche ducea la reclame de cazinou, la Hărman, Cricău, Pechea și Berceni (Ilfov) la alte site-uri,
iar la Săbăoani la un site al comunității. Au acum adresele bune; cele vechi sunt în `nu_site`. Lista întreagă nu a fost încă trecută prin regula `OCUPAT`.

**Toată lista, trecută prin regulă** (1.01.2027): `proba-site-uri.yml` cu `domenii: da` (`tools/domenii.py`) deschide o dată prima pagină a fiecărui site, după robots.txt, și scrie doar adresele cu probleme. Șase comune din
Maramureș, Prahova, Satu Mare și Timiș aveau la noi un WordPress gol cu numele localității („Hello world!”), care nu e al primăriei; în total 19 adrese îndreptate. Adresa nouă a unei localități care are deja una:
intrarea `cauta`. Când adresa veche duce singură la cea nouă, se trece la `alias`, ca hotărârile strânse să rămână; când era a altcuiva, la `nu_site`.
La fiecare citire, colectorul recunoaște un domeniu pierdut (`monitor_colector/domeniu.py`): se oprește, păstrează ce știam, iar pagina localității nu mai dă legătura (`pierdut`). Lista lor: „stadiu”.
Doar site-urile care nu au răspuns: `judete-reluare.yml` cu `necitite`.

## Nota de transparență, în două trepte (1.01.2027)

- Prima treaptă: până la 80 de pagini, cele mai promițătoare. A doua (`--adanc`), doar pentru ce nu s-a găsit: toate fișierele și articolele WordPress, apoi restul paginilor, până la 250 sau până trece timpul (`ADANC_SECUNDE`).
- În treapta a doua, doar linkul însuși contează, nu contextul, iar `CONFUZII` din `motor.js` scoate potrivirile greșite văzute la probe (anunțuri de angajare, finalizări de proiecte europene, avertizări meteo).
- Verificatorul respectă robots.txt (până la 1.01.2027 nu se uita la el). Un site care nu permite citirea nu mai primește notă, nici din raportul vechi.
- Când primăria trimite la emol.ro, citymanager.online, edigitalizare.ro sau softpublic.ro, la „nu am găsit” scrie că documentul poate fi acolo. Nota nu se schimbă din cauza asta.
- Până la 30 aprilie nu se cere bilanțul sau buletinul anului abia încheiat.
- Proba, 1.01.2027, pe peste 50 de site-uri citite, la trei rulări, cu regula strânsă după fiecare: la ultima, 26 din 29 de descoperiri noi erau bune. Se reia cu `verificator.yml`, „adanc”.

**Ce a învățat verificatorul la 2.01.2027** (înainte, zeci de primării care publică mult nu aveau notă sau aveau una prea mică):
- `<base href="/">`: o bază scurtă pierdea toate legăturile paginii (multe comune din Vâlcea: Dăești, Racovița, Stoilești).
- Site-urile Hirama (Nuxt): categoriile și articolele se iau din datele paginii (`dinDate`), ca în colector. Cele mai vechi ale firmei vin goale și își cer conținutul de la `/api/...` (`listaPublica`: Cășeiu, Culciu, Ardud).
- „429, prea multe cereri”: așteaptă 25 de secunde și merge mai departe rar, câte o cerere; la site-urile Hirama merge rar de la început, fiindcă stau toate pe același server.
- Confuziile celei de-a doua trepte (`CONFUZII_TITLU`, `TREBUIE`): din 546 de descoperiri publicate, citite toate cu ochiul, cam una din patru era altceva (formularul de certificat de urbanism luat drept lista
  certificatelor, strategia de contractare a iluminatului, recensământul). Regulile noi se aplică notelor deja date cu `control-judete.yml`, `note: --indreapta`, fără să se deschidă vreun site.
- Nota care scade cu peste 15 puncte după o citire mai scurtă decât cea dinainte nu se publică (`citit_pe_jumatate` în clasament.py): rămâne raportul vechi, cu data lui (Buzău, 83).
- Site-ul care cere o verificare anti-robot spune asta, în loc de „nu are conținut”.
- După ce verificatorul învață o formă nouă: `note-reluare.yml` cu județele (tools/reia_note.py) recitește doar localitățile fără notă, cu nota sub 50 sau cu sub 25 de pagini citite. Controlul: `control-judete.yml` cu `note: da`
  (ce s-a schimbat, cine nu are notă și de ce) sau `note: --deschide 10` (dovezi deschise).

**Lanțul colectării**: `judete.yml` pornește singur următoarea rundă doar cât sunt județe fără date. La 30.12.2026 site-ul nu a răspuns unui server GitHub, toate județele păreau fără
date și a pornit o rundă în plus. Acum stadiul se citește și prin FTP, iar fără răspuns lanțul nu pornește. Recitirea (`judete-reluare.yml`) citește imediat; doar scrisul așteaptă
colectarea de noapte.

## Știrile localităților
`monitor_colector/presa.py` + `surse/presa/publicatii.json` + `presa.yml` (de patru ori pe zi): titlul, data, publicația și legătura,
din fluxurile RSS ale presei locale. Un articol ajunge la o localitate doar dacă o numește limpede. Accidentele, infracțiunile și
decesele nu se preiau. O publicație intră doar cu flux activ și cu articole despre județ. „~” în fața adresei: post regional (Radio România), din care intră doar articolele ce numesc și județul. Reclamele („[P]”, „advertorial”) nu intră. Fără publicații citite: Mehedinți (23.12.2026).
- **Presa națională** (2.01.2027, după articolul ratat despre luminițele de la Isaccea): `presa.py tara`, la fiecare rulare, din 17 publicații (`nationale` în publicatii.json). Când titlul nu numește localitatea („Un oraș cu 4.500 de oameni...”), articolul se deschide, cu robots.txt respectat, doar ca să se afle localitatea; textul nu se păstrează. Un nume purtat de mai multe localități cere și județul. Politica de la centru intră doar dacă titlul numește localitatea. Zilele trecute: presa.yml cu „tara” și „30”; probă: „proba 30”.
- **Ordinea**: `i` (0-4) spune cât ține titlul de bani și de deciziile locale. De la 3 în sus, până la 30 de zile, stau primele două în pagină; pe prima pagină națională, cel mult una de județ.
- Nu se preiau faptele diverse, dosarele penale și anchetele.

## Paginile noi (23.12.2026)

- **Prima pagină** (`site_accessinfo/index.html` + `site/assets/acasa.js`): căutarea în toate localitățile (`judete/localitati.json`, scris la publicare) și „Azi în
  România” (`judete/azi.json`: `python -m monitor_colector.national azi`, după fiecare rulare a presei și a noutăților).
- **Județul**: calendarul ședințelor, ultimele decizii, proiecte (`noutati.json`, din fluxul zilnic `judete-noutati.yml` și din `judete.yml`), știrile din lateral
  (`stiri/judet.json`), harta, toate localitățile.
- **Localitatea**: „Azi, pe scurt” (vremea, următoarea ședință cu fișier de calendar, ce a apărut de la ultima vizită), știrile ei sau ale zonei, deciziile ei sau ale
  vecinilor (`vecini.json`, din `surse/locuri-judete.json`), „În zilele acestea, în alți ani”, „E localitatea mea”. Ce ține minte pagina stă doar în browserul
  cititorului.
- **Căutarea în hotărârile din toată țara** (`monitor.accessinfo.ro/hotarari/`): `national cautare` adună `date/<județ>/cautare.json` în `hotarari.idx` + `hotarari.dat`
  (ultimii trei ani, doar titluri cu obiect; actele care numesc o persoană nu intră), iar `judete/cauta.php` caută în ele. Temele: `TEME` din `national.py` și
  `site/assets/teme.js` (aceleași chei).
- **Vremea** (`monitor_colector/vreme.py`, `vreme.yml`, de două ori pe zi): MET Norway, CC BY 4.0; se cere din flux, nu din browser.
- **Ilustrațiile**: `tools/ilustratii_judete.py` (județele și România) și `site/assets/peisaj.js` (peisajul fiecărei localități, desenat în pagină după altitudine, regiune și
  mărime; cerul, zăpada și ferestrele urmează vremea și ora).

## Orașe noi cu monitor complet

1. `harta-site.yml` arată ce pagini are site-ul; `proba-portal.yml`, ce aduce un registru cu JavaScript.
2. Secțiunile se scriu în `surse/uat/sectiuni.json` (opțiunile sunt explicate în `monitor_colector/cititor.py`); `proba-cititor.yml` arată ce ar strânge.
3. Rândul din `surse/uat/uat.json` cu `vizibil: intern` și `usor: true` (rulare seara, 30 de minute de OCR, o singură copie în cache).
4. După verificare, `vizibil: public`.

Nu se pot citi (refuză sau nu permit; nu ocolim): Oradea, Tulcea, București Sector 1 (403), Sibiu și Iași (robots.txt), Bacău și Buzău (verificare anti-robot), Baia Mare,
Râmnicu Vâlcea, Târgu Jiu (nu răspund). Fără hotărâri în pagini obișnuite, doar în registre cu JavaScript sau în alte aplicații: Alba Iulia, Reșița, Brașov, Arad,
Craiova, Galați, Focșani, Brăila, Zalău, Constanța.

## Anul hotărârilor urcate la început de an (1.01.2027)

- `urcata_prea_devreme` (national.py): unde lista pune lângă titlu ziua urcării („HCL 173 ... 15 ianuarie 2026 Vezi document”, Horezu), un număr mult prea mare pentru ianuarie - martie e din anul trecut. Pragul crește cu numărul de hotărâri
  de anul trecut. Luna din adresa unui dosar WordPress nu se folosește aici: toate fișierele unei pagini pot sta în dosarul lunii în care a fost făcută pagina.
- „Stabilirea impozitelor pentru anul X”, fără dată, cu număr peste 30 și peste celelalte din an, e din anul X - 1. Modificările și rectificările rămân în anul lor.
- O hotărâre cu dată din viitor nu se arată.
- Ce ar schimba regula, fără să scrie nimic: `proba-invata.yml` cu „numere mutate valcea olt” (slug-urile județelor). La 1.01: 71 de hotărâri din 7 județe (53 la Horezu). Citite cu ochiul, 26 dintre ele: toate plauzibile; documentele originale nu au fost deschise.

## Hotărârile altei localități (2.01.2027)

Două feluri de site-uri aduceau hotărârile altcuiva: platforma din Olt, unde adresa spune localitatea (`/portal-administratie-publica/<localitate>/`), iar Cilieni trimite și la Giuvărăști; și șablonul rămas cu documentele primei comune (Slobozia
Conachi, cu cele din Teliucu Inferior). `al_altei_localitati` din national.py le oprește la citire, la noutăți și la taxe; șabloanele se trec în `NU_ALE_EI`. Proba: `proba-invata.yml` cu „dubluri 2” (același număr, aceeași zi, același titlu la
două localități; titlurile nu se scriu în jurnal). Întâi se deschide documentul, ca să se vadă a cui e hotărârea.
