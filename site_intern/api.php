<?php
/* Panoul de aprobare al rezumatelor (Monitor local, zona internă).
   Stă în folderul intern/, protejat cu parolă (cPanel Directory Privacy), deci doar echipa ajunge aici.
   Scrie doar aceste fișiere:
     intern/date/video.json      înregistrările adăugate din panou (le transcrie fluxul GitHub „Transcriere ședințe”)
     intern/date/fara-inregistrare.json  ședințele marcate „Înregistrare indisponibilă”, cu motivul
     intern/date/cereri544.json  registrul cererilor pe Legea 544/2001 (ce am trimis, termenul, răspunsul)
     intern/date/aprobari.json   deciziile: aprobat / respins / refă, cu textul aprobat (eventual corectat)
     intern/date/publicari.json  cererile de publicare pe Facebook și Instagram (le publică fluxul GitHub „Publicare pe rețele”,
                                 care scrie rezultatul separat, în intern/date/publicari-stare.json)
     intern/date/publicari-chat.json  aceleași cereri, trimise din discuția cu Claude (le scrie fluxul „Postare din chat”; de aici doar se anulează)
     intern/postari/<id>/        fotografiile postărilor obișnuite („Postare nouă”); fluxul le șterge după publicare
     intern/date/analize-arhiva.json   analizele și ciornele arhivate din Panou (nu mai apar în flux; se pot scoate din arhivă)
     intern/date/corecturi.json  corecturile cerute cu un prompt pentru o analiză sau o ciornă; le aplică fluxul „Cereri din panou”
                                 (tools/corecturi.py, cu AI), care scrie rezultatul în intern/date/corecturi-stare.json
     intern/date/cartoane-cereri.json  cererile „Fă cartoane” din Panou (ordinea de zi a unei ședințe, săptămâna); le desenează
                                 același flux, cu tools/cartoane.py cereri, care scrie starea în intern/date/cartoane-cereri-stare.json
     date/rezumate.json          rezumatele aprobate, citite de pagina publică
   Fișierul e urcat de tools/publica.py la fiecare rulare; modificările se fac în repo (site_intern/api.php). */

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');

/* Pornește imediat fluxul GitHub „Cereri din panou” (corecturi, cartoane), ca să nu se aștepte rularea programată.
   Cheia: un token GitHub cu acces doar la „Actions” pe depozitul monitor-local, pus de echipă în fișierul
   ~/monitor-chei/github-token (în folderul contului de hosting, în afara site-ului). Fără el, cererea așteaptă rularea programată. */
function porneste_flux($INTERN, $flux = 'cereri-intern.yml') {
  $h = getenv('HOME') ?: '';
  if ($h === '' && preg_match('#^(/home\d*/[^/]+)/#', __DIR__, $m)) $h = $m[1];
  $f = $h . '/monitor-chei/github-token';
  if ($h === '' || !@is_readable($f)) return false;
  $tok = trim((string) @file_get_contents($f));
  if (!preg_match('/^[A-Za-z0-9_]{20,255}$/', $tok) || !function_exists('curl_init')) return false;
  $s = $INTERN . ($flux === 'cereri-intern.yml' ? 'flux-pornit.json' : 'flux-pornit-' . basename($flux, '.yml') . '.json'); $u = citeste($s);
  if (time() - intval($u['la'] ?? 0) < 45) return true;   // pornit de curând: fluxul mai caută cereri noi câteva minute
  $ch = curl_init('https://api.github.com/repos/Radautiul-Civic/monitor-local/actions/workflows/' . $flux . '/dispatches');
  curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_POSTFIELDS => '{"ref":"main"}', CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 8,
    CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . $tok, 'Accept: application/vnd.github+json', 'X-GitHub-Api-Version: 2022-11-28',
      'User-Agent: monitor-local-intern', 'Content-Type: application/json']]);
  curl_exec($ch); $cod = curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
  if ($cod === 204) { scrie($s, ['la' => time()]); return true; }
  scrie($INTERN . 'flux-eroare.json', ['la' => date('c'), 'cod' => $cod]);
  return false;
}
function iesire($cod, $d) { http_response_code($cod); echo json_encode($d, JSON_UNESCAPED_UNICODE); exit; }
function citeste($f) { if (!is_file($f)) return []; $d = json_decode(file_get_contents($f), true); return is_array($d) ? $d : []; }
/* Cererile din panou și cele din discuția cu Claude, împreună, în ordinea în care au fost făcute. */
function cereri_publicare($INTERN) {
  $L = array_merge(citeste($INTERN . 'publicari.json'), citeste($INTERN . 'publicari-chat.json'));
  usort($L, function ($a, $b) { return strtotime($a['creat_la'] ?? '') <=> strtotime($b['creat_la'] ?? ''); });
  return $L;
}
/* Fotografiile unei postări obișnuite anulate nu se mai țin. */
function sterge_poze($id) {
  if (!preg_match('/^(panou-[0-9a-f]{16}|chat-\d{8}-\d{6}-[0-9a-f]{6})$/', $id)) return;
  foreach (glob(__DIR__ . "/postari/$id/*.jpg") ?: [] as $f) @unlink($f);
  @rmdir(__DIR__ . "/postari/$id");
}
function scrie($f, $d) {
  if (!is_dir(dirname($f))) mkdir(dirname($f), 0755, true);
  $tmp = $f . '.' . getmypid() . '.tmp';
  if (file_put_contents($tmp, json_encode($d, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), LOCK_EX) === false) iesire(500, ['eroare' => 'nu pot scrie ' . basename($f)]);
  rename($tmp, $f);
}

$INTERN = __DIR__ . '/date/';
$PUBLIC = dirname(__DIR__) . '/date/';

if ($_SERVER['REQUEST_METHOD'] === 'GET') {   // starea, pentru panou
  iesire(200, ['video' => citeste($INTERN . 'video.json'), 'aprobari' => citeste($INTERN . 'aprobari.json'), 'mesaje' => citeste($INTERN . 'mesaje.json'),
    'indisponibile' => (object) citeste($INTERN . 'fara-inregistrare.json'), 'arhiva' => (object) citeste($INTERN . 'inregistrari.json'), 'cereri' => citeste($INTERN . 'cereri544.json'),
    'publicari' => cereri_publicare($INTERN), 'publicari_stare' => (object) citeste($INTERN . 'publicari-stare.json'),
    'cartoane_cereri' => citeste($INTERN . 'cartoane-cereri.json'), 'cartoane_cereri_stare' => (object) citeste($INTERN . 'cartoane-cereri-stare.json'),
    'arhivate' => (object) citeste($INTERN . 'analize-arhiva.json'), 'corecturi' => citeste($INTERN . 'corecturi.json'), 'corecturi_stare' => (object) citeste($INTERN . 'corecturi-stare.json'), 'ok' => true]);
}
if ($_SERVER['REQUEST_METHOD'] !== 'POST') iesire(405, ['eroare' => 'metodă nepermisă']);
// doar de pe pagina monitorului (o pagină străină nu poate trimite decizii în numele echipei)
$orig = $_SERVER['HTTP_ORIGIN'] ?? ($_SERVER['HTTP_REFERER'] ?? '');
if (!preg_match('#^https://(www\.)?monitor\.radautiulcivic\.ro(/|$)#', $orig)) iesire(403, ['eroare' => 'cerere refuzată']);
$raw = file_get_contents('php://input');
// fotografiile unei postări vin pe rând, micșorate în browser, la api.php?poza=1
if (strlen($raw) > (isset($_GET['poza']) ? 6000000 : 400000)) iesire(413, ['eroare' => 'prea mare']);
$in = json_decode($raw, true);
if (!is_array($in)) iesire(400, ['eroare' => 'date invalide']);
$cine = $_SERVER['REMOTE_USER'] ?? ($_SERVER['PHP_AUTH_USER'] ?? '');
$acum = date('c');

switch ($in['act'] ?? '') {
  case 'video':   // adaugă o înregistrare
    $data = $in['data'] ?? ''; $url = trim($in['url'] ?? '');
    if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $data)) iesire(400, ['eroare' => 'data trebuie să fie AAAA-LL-ZZ']);
    if (!preg_match('#^https://(www\.|m\.|web\.)?(facebook\.com|fb\.watch|youtube\.com|youtu\.be)/#', $url) || strlen($url) > 500) iesire(400, ['eroare' => 'linkul trebuie să fie de pe Facebook sau YouTube']);
    $v = citeste($INTERN . 'video.json');
    foreach ($v as $x) if (($x['url'] ?? '') === $url) iesire(200, ['ok' => true, 'nota' => 'era deja în listă']);
    $v[] = ['data' => $data, 'url' => $url, 'adaugat_la' => $acum, 'de' => $cine];
    scrie($INTERN . 'video.json', $v);
    iesire(200, ['ok' => true]);

  case 'video-modifica':   // corectează data unei înregistrări din listă sau o scoate (după link)
    $url = trim($in['url'] ?? ''); $data = $in['data'] ?? ''; $scoate = !empty($in['scoate']);
    if (!$scoate && !preg_match('/^\d{4}-\d{2}-\d{2}$/', $data)) iesire(400, ['eroare' => 'data trebuie să fie AAAA-LL-ZZ']);
    $v = citeste($INTERN . 'video.json'); $gasit = false; $nou = [];
    foreach ($v as $x) {
      if (($x['url'] ?? '') === $url) {
        $gasit = true;
        if ($scoate) continue;
        $x['data_initiala'] = $x['data_initiala'] ?? ($x['data'] ?? ''); $x['data'] = $data; $x['modificat_la'] = $acum; $x['modificat_de'] = $cine;
      }
      $nou[] = $x;
    }
    if (!$gasit) iesire(400, ['eroare' => 'înregistrarea nu e în listă']);
    scrie($INTERN . 'video.json', $nou);
    iesire(200, ['ok' => true]);

  case 'indisponibil':   // ședință fără înregistrare disponibilă (ștearsă de pe Facebook, netransmisă); anulare cu anuleaza=1
    $data = $in['data'] ?? '';
    if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $data)) iesire(400, ['eroare' => 'data trebuie să fie AAAA-LL-ZZ']);
    $f = citeste($INTERN . 'fara-inregistrare.json');
    if (!empty($in['anuleaza'])) unset($f[$data]);
    else $f[$data] = ['motiv' => mb_substr(trim($in['motiv'] ?? ''), 0, 300), 'url' => mb_substr(trim($in['url'] ?? ''), 0, 500), 'la' => $acum, 'de' => $cine];
    scrie($INTERN . 'fara-inregistrare.json', (object) $f);
    iesire(200, ['ok' => true]);

  case 'cerere':   // registrul cererilor pe Legea 544/2001: adaugă sau modifică (după id); sterge=1 o scoate
    $c = citeste($INTERN . 'cereri544.json'); $id = preg_replace('/[^a-z0-9]/', '', $in['id'] ?? '');
    if (!empty($in['sterge'])) {
      $c = array_values(array_filter($c, function ($x) use ($id) { return ($x['id'] ?? '') !== $id; }));
      scrie($INTERN . 'cereri544.json', $c); iesire(200, ['ok' => true]);
    }
    $zi = function ($k) use ($in) { $v = trim($in[$k] ?? ''); if ($v !== '' && !preg_match('/^\d{4}-\d{2}-\d{2}$/', $v)) iesire(400, ['eroare' => $k . ': data trebuie să fie AAAA-LL-ZZ']); return $v; };
    $txt = function ($k, $n) use ($in) { return mb_substr(trim($in[$k] ?? ''), 0, $n); };
    $stari = ['trimisa', 'raspuns', 'partial', 'refuz', 'reclamatie', 'instanta', 'inchisa'];
    $x = ['catre' => $txt('catre', 200), 'subiect' => $txt('subiect', 500), 'trimisa' => $zi('trimisa'), 'nr' => $txt('nr', 80), 'prelungit' => !empty($in['prelungit']),
      'stare' => in_array($in['stare'] ?? '', $stari, true) ? $in['stare'] : 'trimisa', 'raspuns_la' => $zi('raspuns_la'), 'note' => $txt('note', 3000), 'link' => $txt('link', 500),
      'modificat_la' => $acum, 'de' => $cine];
    if ($x['catre'] === '' || $x['subiect'] === '' || $x['trimisa'] === '') iesire(400, ['eroare' => 'instituția, subiectul și data trimiterii sunt obligatorii']);
    if ($x['link'] !== '' && !preg_match('#^https://#', $x['link'])) iesire(400, ['eroare' => 'linkul trebuie să înceapă cu https://']);
    $gasit = false;
    foreach ($c as $i => $v) if ($id !== '' && ($v['id'] ?? '') === $id) { $x['id'] = $id; $x['adaugat_la'] = $v['adaugat_la'] ?? $acum; $c[$i] = $x; $gasit = true; }
    if (!$gasit) { $x['id'] = 'c' . dechex(time()) . dechex(random_int(0, 4095)); $x['adaugat_la'] = $acum; $c[] = $x; }
    scrie($INTERN . 'cereri544.json', $c);
    iesire(200, ['ok' => true, 'id' => $x['id']]);

  case 'publicare':   // cerere de publicare pe Facebook / Instagram; anuleaza=1 o retrage cât timp nu a plecat
    $FORMATE = ['fb_postare', 'ig_carusel', 'ig_story', 'fb_story', 'reel'];
    $P = citeste($INTERN . 'publicari.json');
    $id = preg_replace('/[^a-z0-9\-]/', '', strtolower($in['id'] ?? ''));
    if (!empty($in['anuleaza'])) {
      $gasit = false;
      foreach ($P as &$x) if (($x['id'] ?? '') === $id && ($x['stare'] ?? '') === 'in_asteptare') { $x['stare'] = 'anulat'; $x['anulat_la'] = $acum; $x['anulat_de'] = $cine; $gasit = true; }
      unset($x);
      if ($gasit) scrie($INTERN . 'publicari.json', $P);
      else {   // o cerere trimisă din discuția cu Claude
        $PC = citeste($INTERN . 'publicari-chat.json');
        foreach ($PC as &$x) if (($x['id'] ?? '') === $id && ($x['stare'] ?? '') === 'in_asteptare') { $x['stare'] = 'anulat'; $x['anulat_la'] = $acum; $x['anulat_de'] = $cine; $gasit = true; }
        unset($x);
        if (!$gasit) iesire(404, ['eroare' => 'cererea nu mai poate fi anulată (a plecat deja sau nu există)']);
        scrie($INTERN . 'publicari-chat.json', $PC);
      }
      sterge_poze($id);
      iesire(200, ['ok' => true]);
    }
    $sursa = $in['sursa'] ?? '';
    if (!preg_match('#^(analize|cartoane)/[a-z0-9\-]+/$#', $sursa)) iesire(400, ['eroare' => 'sursa cartoanelor e invalidă']);
    $cart = array_values(array_filter((array) ($in['cartoane'] ?? []), function ($c) { return is_string($c) && preg_match('/^[0-9]{1,2}\.png$/', $c); }));
    if (!$cart || count($cart) > 10) iesire(400, ['eroare' => 'alege între 1 și 10 cartoane']);
    $form = array_values(array_intersect($FORMATE, (array) ($in['formate'] ?? [])));
    if (!$form) iesire(400, ['eroare' => 'alege cel puțin un format']);
    $story = array_values(array_filter((array) ($in['story'] ?? []), function ($c) use ($cart) { return in_array($c, $cart, true); }));
    if ((in_array('ig_story', $form) || in_array('fb_story', $form)) && !$story) iesire(400, ['eroare' => 'alege cartoanele pentru story']);
    if (empty($in['verificat'])) iesire(400, ['eroare' => 'confirmă că voturile, cifrele și citatele sunt verificate']);
    $cand = $in['cand'] ?? '';
    if ($cand !== '' && !preg_match('/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/', $cand)) iesire(400, ['eroare' => 'ora programării e invalidă']);
    $txt = function ($k, $max) use ($in) { $t = trim((string) ($in['texte'][$k] ?? '')); return mb_substr($t, 0, $max); };
    $texte = ['facebook' => $txt('facebook', 6000), 'instagram' => $txt('instagram', 2200), 'reel' => $txt('reel', 2200)];
    if (in_array('fb_postare', $form) && $texte['facebook'] === '') iesire(400, ['eroare' => 'lipsește textul pentru Facebook']);
    if (in_array('ig_carusel', $form) && $texte['instagram'] === '') iesire(400, ['eroare' => 'lipsește textul pentru Instagram']);
    $nou = ['id' => date('Ymd-His') . '-' . substr(bin2hex(random_bytes(3)), 0, 6), 'analiza' => preg_replace('/[^a-z0-9\-]/', '', $in['analiza'] ?? ''),
      'titlu' => mb_substr((string) ($in['titlu'] ?? ''), 0, 200), 'sursa' => $sursa, 'cartoane' => $cart, 'story' => $story, 'formate' => $form,
      'texte' => $texte, 'secunde' => max(2, min(8, (int) ($in['secunde'] ?? 4))), 'cand' => $cand,
      'stare' => 'in_asteptare', 'creat_la' => $acum, 'de' => $cine, 'verificat' => true];
    $P[] = $nou;
    scrie($INTERN . 'publicari.json', $P);
    // „acum”: fluxul de publicare pornește imediat (cele programate le ia rularea lui obișnuită)
    iesire(200, ['ok' => true, 'id' => $nou['id'], 'pornit' => $cand === '' ? porneste_flux($INTERN, 'social.yml') : false]);

  case 'postare_poza':   // o fotografie pentru o postare obișnuită; lot = id-ul viitoarei postări, făcut de pagină
    $lot = $in['lot'] ?? ''; $n = (int) ($in['n'] ?? 0);
    if (!is_string($lot) || !preg_match('/^panou-[0-9a-f]{16}$/', $lot) || $n < 1 || $n > 10) iesire(400, ['eroare' => 'fotografie invalidă']);
    $b = base64_decode((string) ($in['poza'] ?? ''), true);
    $dim = $b ? @getimagesizefromstring($b) : false;
    if (!$dim || $dim[2] !== IMAGETYPE_JPEG || $dim[0] < 200 || $dim[1] < 200) iesire(400, ['eroare' => 'fotografia ' . $n . ' nu e o imagine validă (cel puțin 200 px)']);
    foreach (citeste($INTERN . 'publicari.json') as $x) if (($x['id'] ?? '') === $lot) iesire(409, ['eroare' => 'postarea a fost trimisă deja']);
    $dir = __DIR__ . '/postari/' . $lot;
    if (!is_dir($dir)) mkdir($dir, 0755, true);
    if (file_put_contents($dir . '/' . $n . '.jpg', $b, LOCK_EX) === false) iesire(500, ['eroare' => 'nu pot salva fotografia']);
    iesire(200, ['ok' => true]);

  case 'postare':   // postare obișnuită: un text, cu sau fără fotografii (urcate înainte cu postare_poza)
    $id = $in['id'] ?? '';
    if (!is_string($id) || !preg_match('/^panou-[0-9a-f]{16}$/', $id)) iesire(400, ['eroare' => 'postare invalidă']);
    $P = citeste($INTERN . 'publicari.json');
    foreach ($P as $x) if (($x['id'] ?? '') === $id) iesire(200, ['ok' => true, 'id' => $id, 'nota' => 'era trimisă deja']);
    $nr = (int) ($in['poze'] ?? 0);
    if ($nr < 0 || $nr > 10) iesire(400, ['eroare' => 'cel mult 10 fotografii']);
    $poze = [];
    for ($i = 1; $i <= $nr; $i++) { if (!is_file(__DIR__ . "/postari/$id/$i.jpg")) iesire(400, ['eroare' => "fotografia $i nu s-a urcat"]); $poze[] = "$i.jpg"; }
    $form = array_values(array_intersect(['fb_postare', 'ig_carusel', 'ig_story', 'fb_story', 'reel'], (array) ($in['formate'] ?? [])));
    if (!$form) iesire(400, ['eroare' => 'alege cel puțin un format']);
    if (!$poze && $form !== ['fb_postare']) iesire(400, ['eroare' => 'fără fotografii se poate publica doar o postare pe Facebook']);
    $txt = function ($k, $max) use ($in) { $t = trim((string) ($in['texte'][$k] ?? '')); if (mb_strlen($t) > $max) iesire(400, ['eroare' => "textul pentru $k e prea lung (cel mult $max de caractere)"]); return $t; };
    $texte = ['facebook' => $txt('facebook', 6000), 'instagram' => $txt('instagram', 2200), 'reel' => $txt('reel', 2200)];
    if (in_array('fb_postare', $form) && $texte['facebook'] === '') iesire(400, ['eroare' => 'lipsește textul pentru Facebook']);
    if (in_array('ig_carusel', $form) && $texte['instagram'] === '') iesire(400, ['eroare' => 'lipsește textul pentru Instagram']);
    $link = trim((string) ($in['link'] ?? ''));
    if ($link !== '' && ($poze || !preg_match('#^https?://\S{4,1000}$#', $link))) iesire(400, ['eroare' => 'linkul separat merge doar fără fotografii și începe cu https://']);
    if (empty($in['verificat'])) iesire(400, ['eroare' => 'confirmă că ai verificat textul și acordul persoanelor din fotografii']);
    $cand = $in['cand'] ?? '';
    if ($cand !== '' && !preg_match('/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/', $cand)) iesire(400, ['eroare' => 'ora programării e invalidă']);
    $story = array_values(array_intersect($poze, (array) ($in['story'] ?? [])));
    $P[] = ['id' => $id, 'tip' => 'libera', 'analiza' => '', 'titlu' => mb_substr(strtok($texte['facebook'] ?: ($texte['instagram'] ?: ($texte['reel'] ?: 'Story')), "\n"), 0, 80),
      'sursa' => "postari/$id/", 'cartoane' => $poze, 'story' => $story ?: array_slice($poze, 0, 1), 'formate' => $form, 'texte' => $texte, 'link' => $link,
      'secunde' => 4, 'cand' => $cand, 'stare' => 'in_asteptare', 'creat_la' => $acum, 'de' => $cine, 'verificat' => true];
    scrie($INTERN . 'publicari.json', $P);
    iesire(200, ['ok' => true, 'id' => $id, 'pornit' => $cand === '' ? porneste_flux($INTERN, 'social.yml') : false]);

  case 'arhiva':   // arhivează o analiză sau o ciornă (nu mai apare în Panou); arhivat=0 o scoate din arhivă
    $id = preg_replace('/[^a-z0-9\-]/', '', strtolower($in['id'] ?? ''));
    if ($id === '') iesire(400, ['eroare' => 'lipsește analiza']);
    $A = citeste($INTERN . 'analize-arhiva.json');
    if (!empty($in['arhivat'])) $A[$id] = ['la' => $acum, 'de' => $cine]; else unset($A[$id]);
    scrie($INTERN . 'analize-arhiva.json', (object) $A);
    iesire(200, ['ok' => true]);

  case 'corectura':   // corectura unei analize (surse/analize) sau a unei ciorne (intern/cartoane), cerută în cuvinte
    $id = preg_replace('/[^a-z0-9\-]/', '', strtolower($in['tinta'] ?? ''));
    $tip = $in['tip'] ?? '';
    $text = trim((string) ($in['text'] ?? ''));
    if ($id === '' || !in_array($tip, ['analiza', 'ciorna'], true)) iesire(400, ['eroare' => 'ținta corecturii e invalidă']);
    if (mb_strlen($text) < 5) iesire(400, ['eroare' => 'scrie ce vrei să schimbi']);
    $K = citeste($INTERN . 'corecturi.json');
    $nou = ['id' => 'k' . date('Ymd-His') . '-' . substr(bin2hex(random_bytes(3)), 0, 6), 'tinta' => $id, 'tip' => $tip, 'text' => mb_substr($text, 0, 2000),
      'stare' => 'in_asteptare', 'creat_la' => $acum, 'de' => $cine];
    $K[] = $nou;
    scrie($INTERN . 'corecturi.json', array_slice($K, -100));
    iesire(200, ['ok' => true, 'id' => $nou['id'], 'pornit' => porneste_flux($INTERN)]);

  case 'cartoane':   // „Fă cartoane”: ordinea de zi a unei ședințe (din date/sedinte.json) sau săptămâna (rândurile trimise de panou)
    $fel = $in['fel'] ?? '';
    if (!in_array($fel, ['ordinea', 'saptamana'], true)) iesire(400, ['eroare' => 'fel necunoscut']);
    $data = (string) ($in['data'] ?? '');
    if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $data)) iesire(400, ['eroare' => 'data e invalidă']);
    $randuri = [];
    if ($fel === 'saptamana') {
      foreach (array_slice((array) ($in['randuri'] ?? []), 0, 12) as $r) { $r = trim(strip_tags((string) $r)); if ($r !== '') $randuri[] = mb_substr($r, 0, 300); }
      if (!$randuri) iesire(400, ['eroare' => 'săptămâna nu are nimic de pus pe carton']);
    }
    $K = citeste($INTERN . 'cartoane-cereri.json');
    foreach ($K as $x) if (($x['fel'] ?? '') === $fel && ($x['data'] ?? '') === $data && ($x['stare'] ?? '') === 'in_asteptare') iesire(200, ['ok' => true, 'id' => $x['id'], 'deja' => true, 'pornit' => porneste_flux($INTERN)]);
    $nou = ['id' => 'c' . date('Ymd-His') . '-' . substr(bin2hex(random_bytes(3)), 0, 6), 'fel' => $fel, 'data' => $data,
      'titlu' => mb_substr(trim(strip_tags((string) ($in['titlu'] ?? ''))), 0, 160), 'randuri' => $randuri, 'stare' => 'in_asteptare', 'creat_la' => $acum, 'de' => $cine];
    $K[] = $nou;
    scrie($INTERN . 'cartoane-cereri.json', array_slice($K, -50));
    iesire(200, ['ok' => true, 'id' => $nou['id'], 'pornit' => porneste_flux($INTERN)]);

  case 'mesaj':   // marchează un mesaj din formularul public ca rezolvat (sau nerezolvat)
    $i = intval($in['i'] ?? -1); $m = citeste($INTERN . 'mesaje.json');
    if ($i < 0 || $i >= count($m)) iesire(400, ['eroare' => 'mesaj inexistent']);
    $m[$i]['citit'] = !empty($in['citit']); $m[$i]['de'] = $cine; $m[$i]['citit_la'] = $acum;
    scrie($INTERN . 'mesaje.json', $m);
    iesire(200, ['ok' => true]);

  case 'decizie':   // aprobă / respinge / cere refacerea unui rezumat
    $id = $in['id'] ?? ''; $stare = $in['stare'] ?? '';
    if (!preg_match('/^\d{4}-\d{2}-\d{2}-[\w-]{1,40}$/', $id)) iesire(400, ['eroare' => 'id invalid']);
    if (!in_array($stare, ['aprobat', 'respins', 'refa', 'ciorna'], true)) iesire(400, ['eroare' => 'stare invalidă']);
    $a = citeste($INTERN . 'aprobari.json');
    $d = ['stare' => $stare, 'la' => $acum, 'de' => $cine];
    if ($stare === 'aprobat') {
      if (!is_array($in['rezumat'] ?? null)) iesire(400, ['eroare' => 'lipsește textul rezumatului']);
      $d['rezumat'] = $in['rezumat'];
      foreach (['data', 'url', 'titlu'] as $k) $d[$k] = substr(strval($in[$k] ?? ''), 0, 500);
    }
    $a[$id] = $d;
    scrie($INTERN . 'aprobari.json', $a);
    // fișierul public: doar rezumatele aprobate
    $pub = [];
    foreach ($a as $k => $x) if (($x['stare'] ?? '') === 'aprobat')
      $pub[] = ['id' => $k, 'data' => $x['data'] ?? substr($k, 0, 10), 'video' => $x['url'] ?? '', 'titlu_video' => $x['titlu'] ?? '', 'aprobat_la' => $x['la'], 'rezumat' => $x['rezumat']];
    usort($pub, function ($p, $q) { return strcmp($q['data'], $p['data']); });
    scrie($PUBLIC . 'rezumate.json', ['generat_la' => $acum, 'rezumate' => $pub]);
    iesire(200, ['ok' => true, 'publice' => count($pub)]);
}
iesire(400, ['eroare' => 'acțiune necunoscută']);
