<?php
/* Paginile județelor. Aceeași aplicație răspunde la două feluri de adrese:
     https://ilfov.accessinfo.ro/            (subdomeniul județului; folderul lui e chiar acesta)
     https://monitor.accessinfo.ro/judete/ilfov/
     https://sector3.accessinfo.ro/          fișa unui sector al Capitalei
     https://radauti.accessinfo.ro/          monitorul complet al unui oraș înrolat (dacă numele nu e și al unui județ: atunci e la <județ>/<oraș>/)
   După rădăcina județului:  /                pagina județului (judet.html)
                             /<localitate>/   pagina localității (tot judet.html), cu meniul Hotărâri, Bani, Consiliul, Implică-te
                             /<localitate>/detalii/   monitorul complet al unei localități înrolate (la orașul cu subdomeniul lui: /detalii/); acolo duc Hotărâri, Bani și Consiliul
                             /<localitate>/ziar/   adresa veche (1.01.2027): duce la pagina localității
                             /consiliul-judetean/   fișa consiliului județean (la București, a primăriei generale, e chiar pagina de start)
                             /date/...        datele județului (date/<județ>/...), doar JSON
                             /assets /uat /clasament /verifica, /date.php   fișierele comune de pe monitor.accessinfo.ro
   Nimic în afara acestor foldere publice nu se servește (niciodată intern/). */
$AICI = __DIR__; $SUS = dirname(__DIR__);
require $AICI . '/lansare.php';
$gazda = strtolower(preg_replace('/:\d+$/', '', isset($_SERVER['HTTP_HOST']) ? $_SERVER['HTTP_HOST'] : ''));
$cale = rawurldecode((string)parse_url(isset($_SERVER['REQUEST_URI']) ? $_SERVER['REQUEST_URI'] : '/', PHP_URL_PATH));

function lipsa() {
    http_response_code(404); header('Content-Type: text/html; charset=utf-8');
    echo '<!doctype html><html lang="ro"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Pagina nu există</title>'
       . '<body style="font:16px/1.5 system-ui;margin:15vh auto;max-width:32rem;padding:0 16px"><h1>Pagina nu există</h1><p><a href="https://monitor.accessinfo.ro/">Toate județele</a></p>';
    exit;
}
function trimite($baza, $rel, $max = 600) {
    $TIPURI = array('json' => 'application/json; charset=utf-8', 'js' => 'text/javascript; charset=utf-8', 'css' => 'text/css; charset=utf-8', 'svg' => 'image/svg+xml',
        'png' => 'image/png', 'jpg' => 'image/jpeg', 'jpeg' => 'image/jpeg', 'webp' => 'image/webp', 'woff' => 'font/woff', 'woff2' => 'font/woff2', 'html' => 'text/html; charset=utf-8',
        'txt' => 'text/plain; charset=utf-8', 'xml' => 'application/xml; charset=utf-8', 'ics' => 'text/calendar; charset=utf-8', 'csv' => 'text/csv; charset=utf-8', 'geojson' => 'application/json; charset=utf-8');
    $b = realpath($baza); $f = $b ? realpath($b . '/' . $rel) : false;
    $ext = strtolower(pathinfo((string)$f, PATHINFO_EXTENSION));
    if (!$f || strpos($f, $b . DIRECTORY_SEPARATOR) !== 0 || !is_file($f) || !isset($TIPURI[$ext])) lipsa();
    $et = '"' . dechex(filemtime($f)) . '-' . dechex(filesize($f)) . '"';
    header('Content-Type: ' . $TIPURI[$ext]); header('X-Content-Type-Options: nosniff');
    header('Cache-Control: public, max-age=' . (int)$max); header('ETag: ' . $et);
    if (isset($_SERVER['HTTP_IF_NONE_MATCH']) && trim($_SERVER['HTTP_IF_NONE_MATCH']) === $et) { http_response_code(304); exit; }
    readfile($f); exit;
}

$index = json_decode((string)@file_get_contents($AICI . '/judete.json'), true);
$JUDETE = array(); foreach (isset($index['judete']) ? $index['judete'] : array() as $j) $JUDETE[$j['slug']] = $j['nume'];

$radacina = '/'; $sector = ''; $CONS = 'consilii-judetene'; $sub = false; $ORAS = null;
if (preg_match('/^(?:www\.)?sector(?:ul)?-?([1-6])\.accessinfo\.ro$/', $gazda, $m)) {
    $judet = 'bucuresti'; $sector = 'sectorul-' . $m[1]; $rel = ltrim($cale, '/'); $sub = true;
} elseif (preg_match('/^(?:www\.)?([a-z-]+)\.accessinfo\.ro$/', $gazda, $m) && $m[1] !== 'monitor' && $m[1] !== 'www') {
    $judet = $m[1]; $rel = ltrim($cale, '/'); $sub = true;
    if (!isset($JUDETE[$judet])) {   // subdomeniul unui oraș cu monitor complet, public (uat/index.json)
        $reg = json_decode((string)@file_get_contents($SUS . '/uat/index.json'), true);
        foreach (isset($reg['uat']) ? $reg['uat'] : array() as $u) if ($u['slug'] === $judet) $ORAS = $u;
        if ($ORAS) $judet = (string)array_search($ORAS['judet'], $JUDETE, true);
    }
} else {
    $pre = rtrim(str_replace('\\', '/', dirname(isset($_SERVER['SCRIPT_NAME']) ? $_SERVER['SCRIPT_NAME'] : '/judete/index.php')), '/');
    $rest = ltrim($pre !== '' && strpos($cale, $pre . '/') === 0 ? substr($cale, strlen($pre)) : ($cale === $pre ? '' : $cale), '/');
    if ($rest === 'index.json') trimite($AICI . '/date', 'index.json');
    if ($rest === 'azi.json' || $rest === 'localitati.json' || $rest === 'teme.json' || $rest === 'taxe.json' || $rest === 'propuneri.json' || $rest === 'taxe-comparator.json') trimite($AICI, $rest);   // prima pagină națională
    if ($rest === 'cauta.json') { require $AICI . '/cauta.php'; exit; }   // căutarea în hotărârile din toată țara
    if ($rest === 'misiuni.json') { require $AICI . '/misiuni.php'; exit; }   // contorul comun al misiunilor
    if ($rest === '') { header('Location: https://monitor.accessinfo.ro/#judete', true, 302); exit; }
    $p = explode('/', $rest, 2); $judet = strtolower($p[0]); $radacina = $pre . '/' . $judet . '/';
    if (!isset($p[1])) { header('Location: ' . $radacina, true, 301); exit; }
    $rel = $p[1];
}
if (!isset($JUDETE[$judet])) lipsa();
if (strpos($rel, "\0") !== false || strpos($rel, '..') !== false) lipsa();

$p = explode('/', $rel, 2); $sec = $p[0]; $rest = isset($p[1]) ? $p[1] : '';
if ($sec === 'date.php') { chdir($SUS); require $SUS . '/date.php'; exit; }
if ($sec === 'assets') trimite($SUS . '/assets', $rest, 86400);
if ($sec === 'uat') { if (!preg_match('~\.json$~', $rest)) lipsa(); trimite($SUS . '/uat', $rest); }
if ($sec === 'clasament') { if (!preg_match('~\.json$~', $rest)) lipsa(); trimite($SUS . '/clasament', $rest); }
/* Până se strâng hotărârile consiliilor: numele, site-ul și conducerea aleasă, din lista de bază (judete/consilii.json). */
function consilii_baza($cale) {
    $d = json_decode((string)@file_get_contents($cale), true); $o = array();
    foreach (isset($d['uat']) ? $d['uat'] : array() as $u) {
        unset($u['sursa_site'], $u['pagini'], $u['prin_server'], $u['siruta']);
        $o[] = $u;
    }
    return $o;
}
function raspuns_json($d) {
    header('Content-Type: application/json; charset=utf-8'); header('X-Content-Type-Options: nosniff'); header('Cache-Control: public, max-age=300');
    echo json_encode($d, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES); exit;
}
if ($sec === 'date' && $rest === 'consiliu.json' && !is_file($AICI . '/date/' . $CONS . '/loc/' . $judet . '.json'))
    foreach (consilii_baza($AICI . '/consilii.json') as $u) if ($u['slug'] === $judet)
        raspuns_json($u + array('hcl' => array(), 'pv' => array(), 'proiecte' => array(), 'hcl_pe_ani' => new stdClass(), 'stare' => 'necitit'));
if ($sec === 'date' && $rest === 'consilii.json' && !is_file($AICI . '/date/' . $CONS . '/judet.json'))
    raspuns_json(array('judet' => 'Consilii județene', 'slug' => $CONS, 'uat' => consilii_baza($AICI . '/consilii.json')));
if ($sec === 'date' && $rest === 'consiliu.json') trimite($AICI . '/date/' . $CONS . '/loc', $judet . '.json');   // consiliul județului ăstuia
if ($sec === 'date' && $rest === 'consiliu-noi.json') {   // cele mai noi hotărâri ale consiliului județean, pentru prima pagină a județului (fișierul întreg are și 1 MB)
    $C = json_decode((string)@file_get_contents($AICI . '/date/' . $CONS . '/loc/' . $judet . '.json'), true); $H = isset($C['hcl']) ? $C['hcl'] : array(); $azi = date('Y-m-d');
    $H = array_values(array_filter($H, function ($h) use ($azi) { return empty($h[2]) || $h[2] <= $azi; }));
    usort($H, function ($a, $b) { $x = !empty($a[2]) ? $a[2] : $a[1] . '-00'; $y = !empty($b[2]) ? $b[2] : $b[1] . '-00'; return $x === $y ? (int)$b[0] - (int)$a[0] : strcmp($y, $x); });
    $Z = array(); $de = date('Y-m-d', strtotime('-400 days'));   // zilele în care a votat, pentru calendarul județului; ședințele anunțate vin din noutățile consiliilor
    foreach ($H as $h) if (!empty($h[2]) && $h[2] >= $de) $Z[$h[2]] = (isset($Z[$h[2]]) ? $Z[$h[2]] : 0) + 1;
    $S = array(); foreach ($Z as $d => $n) $S[$d] = array('d' => $d, 's' => $judet, 'n' => $n);
    $N = json_decode((string)@file_get_contents($AICI . '/date/' . $CONS . '/noutati.json'), true);
    foreach (isset($N['sedinte']) ? $N['sedinte'] : array() as $e) if (isset($e['s'], $e['d']) && $e['s'] === $judet && $e['d'] >= $de) { if (empty($S[$e['d']])) $S[$e['d']] = array('d' => $e['d'], 's' => $judet, 'n' => 0); if (!empty($e['ora'])) $S[$e['d']]['ora'] = $e['ora']; }
    raspuns_json(array('hcl' => array_slice($H, 0, 30), 'sedinte' => array_values($S)));
}
if ($sec === 'date' && $rest === 'esential.json' && !is_file($AICI . '/date/' . $judet . '/esential.json')) raspuns_json(new stdClass);
if ($sec === 'date' && $rest === 'consiliu-esential.json') {   // ce scrie în hotărârile consiliului județean
    $E = json_decode((string)@file_get_contents($AICI . '/date/' . $CONS . '/esential.json'), true); $R = array();
    foreach (is_array($E) ? $E : array() as $k => $e) if (strpos($k, $judet . '/') === 0) $R[$k] = $e;
    raspuns_json($R ? $R : new stdClass);
}
if ($sec === 'date' && $rest === 'articole.json' && !is_file($AICI . '/date/' . $judet . '/articole.json')) raspuns_json(new stdClass);   // niciun articol aprobat în județ
if ($sec === 'date' && $rest === 'consilii.json') trimite($AICI . '/date/' . $CONS, 'judet.json');
if ($sec === 'date') { if (!preg_match('~\.json$~', $rest)) lipsa(); trimite($AICI . '/date/' . $judet, $rest); }
if ($sec === 'verifica') {
    $q = isset($_SERVER['QUERY_STRING']) && $_SERVER['QUERY_STRING'] !== '' ? '&' . $_SERVER['QUERY_STRING'] : '';
    header('Location: https://monitor.accessinfo.ro/verifica/?judet=' . $judet . $q, true, 302); exit;
}
$HARTA = $sub && !$ORAS && $sector === '' && judet_lansat($judet);   // harta site-ului: doar pe subdomeniul unui județ lansat
if ($rel === 'sitemap.xml' && $HARTA) {
    $J = json_decode((string)@file_get_contents($AICI . '/date/' . $judet . '/judet.json'), true);
    header('Content-Type: application/xml; charset=utf-8'); header('Cache-Control: public, max-age=3600');
    echo '<?xml version="1.0" encoding="UTF-8"?>' . "\n" . '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">';
    $A = array("https://$gazda/", "https://$gazda/consiliul-judetean/");
    foreach (isset($J['uat']) ? $J['uat'] : array() as $u) $A[] = adresa_principala($judet, $u['slug'], !empty($u['inrolat']) ? $u['inrolat'] : '', $JUDETE);
    foreach ($A as $a) if (strpos($a, "https://$gazda/") === 0) echo '<url><loc>' . htmlspecialchars($a, ENT_QUOTES, 'UTF-8') . '</loc></url>';
    echo '</urlset>'; exit;
}
if ($sec === 'favicon.ico' || $sec === 'robots.txt') { if ($sec === 'robots.txt') { header('Content-Type: text/plain'); echo "User-agent: *\nDisallow:\n" . ($HARTA ? "Sitemap: https://$gazda/sitemap.xml\n" : ''); exit; } trimite($SUS . '/assets', 'img/favicon.png', 86400); }

/* Monitorul complet al Capitalei sau al unui sector, dacă e publicat (altfel rămâne fișa din colectarea națională). */
function monitor_complet($SUS, $slug) {   // $slug: folderul din accessinfo/
    $reg = json_decode((string)@file_get_contents($SUS . '/uat/index.json'), true); $are = false;
    foreach (isset($reg['uat']) ? $reg['uat'] : array() as $u) if ($u['slug'] === $slug) $are = true;
    if (!$are || !is_file($SUS . '/' . $slug . '/index.html')) return;
    $t = (string)file_get_contents($SUS . '/' . $slug . '/index.html');
    $t = str_replace(array('href="../"', 'value="../"'), array('href="https://bucuresti.accessinfo.ro/"', 'value="https://bucuresti.accessinfo.ro/"'), $t);
    $t = preg_replace('~value="\.\./([a-z0-9-]+)/"~', 'value="https://monitor.accessinfo.ro/$1/"', $t);
    header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: max-age=300'); echo $t; exit;
}

/* Un oraș cu monitor complet are două adrese: pagina lui, aceeași ca a oricărei localități, și /detalii/, cu toate datele. */
function pagina_oras($f, $judet, $canonica, $adanc) {
    $t = (string)file_get_contents($f);   // legăturile către celelalte monitoare rămân pe monitor.accessinfo.ro
    $t = str_replace(array('href="../"', 'value="../"'), array('href="https://monitor.accessinfo.ro/"', 'value="https://monitor.accessinfo.ro/"'), $t);
    $t = preg_replace('~value="\.\./([a-z0-9-]+)/"~', 'value="https://monitor.accessinfo.ro/$1/"', $t);
    if ($adanc) $t = str_replace('="../', '="../../', $t);   // <județ>/<oraș>/detalii/: fișierele comune sunt cu un nivel mai sus
    header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: max-age=300'); echo pagina_lansata($t, $judet, $canonica); exit;
}
$COMPLET = '';   // adresa monitorului complet, la localitățile care au unul
$DATE = $AICI . '/date/' . $judet;
if ($rel === 'detalii' || $rel === 'ziar' || $rel === 'ziar/') { header('Location: ' . $radacina . ($rel === 'detalii' ? 'detalii/' : ''), true, 301); exit; }
$loc = ''; $cons = $judet === 'bucuresti' && $sector === '' && $rel === '' ? '1' : '';
if ($ORAS) {
    $f = $SUS . '/' . $ORAS['slug'] . '/index.html'; $acasa = adresa_principala($judet, '', $ORAS['slug'], $JUDETE);
    if ($rel !== '' && $rel !== 'detalii/') lipsa();
    $J = json_decode((string)@file_get_contents($DATE . '/judet.json'), true);
    foreach (isset($J['uat']) ? $J['uat'] : array() as $u) if (!empty($u['inrolat']) && $u['inrolat'] === $ORAS['slug']) $loc = $u['slug'];
    $are = $loc !== '' && is_file($DATE . '/loc/' . $loc . '.json');
    if ($rel === 'detalii/' || !$are) { if (!is_file($f)) lipsa(); pagina_oras($f, $judet, $acasa . ($are ? 'detalii/' : ''), false); }
    if (is_file($f)) $COMPLET = "https://$gazda/detalii/";
} elseif ($sector !== '') {
    if ($rel !== '' && $rel !== 'detalii/') lipsa();
    $loc = $sector; $s1 = 'sector' . substr($sector, -1); $are = is_file($DATE . '/loc/' . $loc . '.json');
    if ($rel === 'detalii/' || !$are) { monitor_complet($SUS, $s1); if ($are) { header('Location: ' . $radacina, true, 302); exit; } }
    foreach ((array)@json_decode((string)@file_get_contents($SUS . '/uat/index.json'), true)['uat'] as $u) if ($u['slug'] === $s1 && is_file($SUS . '/' . $s1 . '/index.html')) $COMPLET = "https://$gazda/detalii/";
} elseif ($rel === 'primaria-capitalei' || $rel === 'primaria-capitalei/') {
    if ($judet !== 'bucuresti') lipsa();
    if ($rel === 'primaria-capitalei') { header('Location: ' . $radacina . $rel . '/', true, 301); exit; }
    monitor_complet($SUS, 'bucuresti'); header('Location: ' . $radacina, true, 302); exit;
} elseif ($rel === 'consiliul-judetean') { header('Location: ' . $radacina . $rel . '/', true, 301); exit;
} elseif ($rel === 'consiliul-judetean/' && $judet !== $CONS) {
    if ($judet === 'bucuresti') { header('Location: ' . $radacina, true, 302); exit; }
    $cons = '1';
} elseif ($rel !== '') {
    if (!preg_match('~^[a-z0-9-]+(/|/ziar/?|/detalii/?)?$~', $rel)) lipsa();
    if (strpos($rel, '/ziar') !== false) { header('Location: ' . $radacina . $sec . '/', true, 301); exit; }
    if (substr($rel, -1) !== '/') { header('Location: ' . $radacina . $rel . '/', true, 301); exit; }
    $loc = $sec; $inr = '';
    // monitor complet (localitate înrolată): slug-ul din județ sau cel al monitorului
    $reg = json_decode((string)@file_get_contents($SUS . '/uat/index.json'), true); $J = json_decode((string)@file_get_contents($DATE . '/judet.json'), true);
    foreach (isset($J['uat']) ? $J['uat'] : array() as $u) if ($u['slug'] === $loc && !empty($u['inrolat'])) $inr = $u['inrolat'];
    foreach (isset($reg['uat']) ? $reg['uat'] : array() as $u) if ($u['slug'] === $loc && $u['judet'] === $JUDETE[$judet]) $inr = $loc;
    $f = $SUS . '/' . $inr . '/index.html'; $complet = $inr !== '' && is_file($f) && $judet !== $CONS; $are = is_file($DATE . '/loc/' . $loc . '.json');
    if ($rest !== '' && !$complet) { header('Location: ' . $radacina . $loc . '/', true, 302); exit; }
    if ($complet && ($rest !== '' || !$are)) pagina_oras($f, $judet, adresa_principala($judet, $loc, $inr, $JUDETE) . ($are && $inr !== 'radauti' ? 'detalii/' : ''), $rest !== '');
    if (!$are) lipsa();
    if ($complet) $COMPLET = $radacina . $loc . '/detalii/';
}
header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: max-age=300');
$t = pagina_lansata((string)file_get_contents($AICI . '/judet.html'), $judet, adresa_principala($judet, $loc !== '' ? $loc : ($cons ? 'consiliul-judetean' : ''), $ORAS ? $ORAS['slug'] : ($COMPLET !== '' && isset($inr) ? $inr : ''), $JUDETE));
$e = function ($s) { return htmlspecialchars($s, ENT_QUOTES, 'UTF-8'); };
$jn = $judet === 'bucuresti' ? 'București' : ($judet === $CONS ? 'toată țara' : 'județul ' . $JUDETE[$judet]);
$sus = $sector !== '' ? 'https://bucuresti.accessinfo.ro/' : ($ORAS ? "https://$judet.accessinfo.ro/" : $radacina);
$titlu = $judet === $CONS ? 'Consiliile județene' : ($sector !== '' ? 'Sectorul ' . substr($sector, -1) . ', București' : ($cons && $judet !== 'bucuresti' ? 'Consiliul Județean ' . $JUDETE[$judet] : ($judet === 'bucuresti' ? 'Primăria Capitalei și sectoarele' : 'Monitorul județean ' . $JUDETE[$judet])));
/* previzualizarea din WhatsApp sau Facebook: numele localității și ultima ei hotărâre cu dată */
$desc = $judet === $CONS ? 'Ce hotărăsc consiliile județene: hotărâri, ședințe, proiecte.' : ($judet === 'bucuresti' ? 'Ultimele decizii, calendarul ședințelor și știri din Capitală.' : 'Ce hotărăsc consiliul județean și primăriile din ' . $jn . ': hotărâri, ședințe și știri din fiecare localitate.');
if ($loc !== '') {
    $L = json_decode((string)@file_get_contents($AICI . '/date/' . $judet . '/loc/' . $loc . '.json'), true);
    if (!empty($L['nume'])) {
        if ($sector === '') $titlu = $L['nume'] . ', ' . $jn;
        $u = null;
        foreach (isset($L['hcl']) ? $L['hcl'] : array() as $h) if (!empty($h[2]) && $h[2] <= date('Y-m-d') && ($u === null || $h[2] > $u[2])) $u = $h;
        $desc = 'Ce se hotărăște la ' . $L['nume'] . ': decizii, ședințe, știri și vremea de azi.' . ($u ? ' Ultima ședință cu hotărâri: ' . implode('.', array_reverse(explode('-', $u[2]))) . '.' : '');
    }
}
/* Meniul: aceleași cuvinte peste tot. La orașele cu monitor complet, primele trei duc în el. */
$meniu = function ($L) use ($e) { $h = ''; foreach ($L as $x) $h .= '<a class="m-' . $x[0] . '" href="' . $e($x[1]) . '"' . (isset($x[3]) ? ' data-m="' . $x[3] . '"' : '') . '>' . $x[2] . '</a>'; return $h; };
$M = array(array('acasa', '#acasa', 'Acasă', 'acasa'));
if ($loc !== '') $M = array_merge($M, $COMPLET !== ''
    ? array(array('hotarari', $COMPLET . '#consiliu/hcl', 'Hotărâri', 'doc'), array('bani', $COMPLET . '#bani', 'Bani'), array('consiliul', $COMPLET . '#consiliu', 'Consiliul'))
    : array(array('hotarari', '#hotarari', 'Hotărâri', 'hotarari'), array('bani', '#bani', 'Bani', 'bani'), array('consiliul', '#consiliul', 'Consiliul', 'consiliul')));
elseif ($cons) { $M[] = array('hotarari', '#hotarari', 'Hotărâri', 'hotarari'); if ($judet === 'bucuresti') $M[] = array('localitati', '#sectoare', 'Sectoare', 'localitati'); $M[] = array('consiliul', '#consiliul', 'Consiliul', 'consiliul'); }
else { $M[] = array('hotarari', '#hotarari', 'Hotărâri', 'hotarari'); if ($judet !== $CONS) $M[] = array('bani', 'https://monitor.accessinfo.ro/bani/', 'Bani'); $M[] = array('localitati', '#localitati', $judet === $CONS ? 'Consilii' : 'Localități', 'localitati'); }
$M[] = array('implica', '#implica', 'Implică-te', 'implica');
$aici = $loc !== '' && !empty($L['nume']) ? $L['nume'] : ($judet === $CONS ? 'Consiliile județene' : ($judet === 'bucuresti' ? 'București' : ($cons ? 'CJ ' . $JUDETE[$judet] : 'Județul ' . $JUDETE[$judet])));
$leg = $ORAS || $sector !== '' ? "https://$judet.accessinfo.ro/" : $radacina;   // de la subdomeniul unui oraș, celelalte localități sunt la județ
$adresa = 'https://' . ($gazda !== '' ? $gazda : 'monitor.accessinfo.ro') . $cale;
echo strtr($t, array('{{DESCRIERE}}' => $e($desc), '{{ADRESA}}' => $e($adresa), '{{BAZA}}' => $e($radacina), '{{JUDET}}' => $e($judet), '{{NUME}}' => $e($JUDETE[$judet]), '{{NUME_LUNG}}' => $e($jn), '{{LOC}}' => $e($loc), '{{CONS}}' => $cons, '{{SUS}}' => $e($sus), '{{SUB}}' => $sub ? '1' : '', '{{TITLU}}' => $e($titlu), '{{LEG}}' => $e($leg), '{{MONITOR}}' => $e($COMPLET), '{{AICI}}' => $e($aici), '{{MENIU}}' => $meniu($M), '{{V}}' => dechex(max(array_map(function ($f) use ($SUS) { return (int)@filemtime($SUS . '/assets/' . $f); }, array('judet.js', 'harta.js', 'ziar.js', 'titlu.js', 'teme.js', 'termeni.js', 'peisaj.js', 'civic.js', 'civic.css', 'stil.css'))))));
