<?php
/* Paginile județelor. Aceeași aplicație răspunde la două feluri de adrese:
     https://ilfov.accessinfo.ro/            (subdomeniul județului; folderul lui e chiar acesta)
     https://monitor.accessinfo.ro/judete/ilfov/
   După rădăcina județului:  /                pagina județului (judet.html)
                             /<localitate>/   monitorul complet, dacă localitatea e înrolată; altfel fișa ei (tot judet.html)
                             /date/...        datele județului (date/<județ>/...), doar JSON
                             /assets /uat /clasament /verifica, /date.php   fișierele comune de pe monitor.accessinfo.ro
   Nimic în afara acestor foldere publice nu se servește (niciodată intern/). */
$AICI = __DIR__; $SUS = dirname(__DIR__);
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

$radacina = '/';
if (preg_match('/^(?:www\.)?([a-z-]+)\.accessinfo\.ro$/', $gazda, $m) && $m[1] !== 'monitor' && $m[1] !== 'www') {
    $judet = $m[1]; $rel = ltrim($cale, '/');
} else {
    $pre = rtrim(str_replace('\\', '/', dirname(isset($_SERVER['SCRIPT_NAME']) ? $_SERVER['SCRIPT_NAME'] : '/judete/index.php')), '/');
    $rest = ltrim($pre !== '' && strpos($cale, $pre . '/') === 0 ? substr($cale, strlen($pre)) : ($cale === $pre ? '' : $cale), '/');
    if ($rest === 'index.json') trimite($AICI . '/date', 'index.json');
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
if ($sec === 'date') { if (!preg_match('~\.json$~', $rest)) lipsa(); trimite($AICI . '/date/' . $judet, $rest); }
if ($sec === 'verifica') {
    $q = isset($_SERVER['QUERY_STRING']) && $_SERVER['QUERY_STRING'] !== '' ? '&' . $_SERVER['QUERY_STRING'] : '';
    header('Location: https://monitor.accessinfo.ro/verifica/?judet=' . $judet . $q, true, 302); exit;
}
if ($sec === 'favicon.ico' || $sec === 'robots.txt') { if ($sec === 'robots.txt') { header('Content-Type: text/plain'); echo "User-agent: *\nDisallow:\n"; exit; } trimite($SUS . '/assets', 'img/favicon.png', 86400); }

$loc = '';
if ($rel !== '') {
    if (!preg_match('~^[a-z0-9-]+/?$~', $rel)) lipsa();
    if (substr($rel, -1) !== '/') { header('Location: ' . $radacina . $rel . '/', true, 301); exit; }
    $loc = $sec;
    // monitor complet (localitate înrolată): slug-ul din județ sau cel al monitorului
    $reg = json_decode((string)@file_get_contents($SUS . '/uat/index.json'), true); $J = json_decode((string)@file_get_contents($AICI . '/date/' . $judet . '/judet.json'), true);
    $inr = '';
    foreach (isset($J['uat']) ? $J['uat'] : array() as $u) if ($u['slug'] === $loc && !empty($u['inrolat'])) $inr = $u['inrolat'];
    foreach (isset($reg['uat']) ? $reg['uat'] : array() as $u) if ($u['slug'] === $loc && $u['judet'] === $JUDETE[$judet]) $inr = $loc;
    if ($inr !== '' && is_file($SUS . '/' . $inr . '/index.html')) {
        header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: max-age=300');
        readfile($SUS . '/' . $inr . '/index.html'); exit;
    }
    if (!is_file($AICI . '/date/' . $judet . '/loc/' . $loc . '.json')) lipsa();
}
header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: max-age=300');
$t = (string)file_get_contents($AICI . '/judet.html');
$e = function ($s) { return htmlspecialchars($s, ENT_QUOTES, 'UTF-8'); };
$jn = $judet === 'bucuresti' ? 'București' : 'județul ' . $JUDETE[$judet];
echo strtr($t, array('{{BAZA}}' => $e($radacina), '{{JUDET}}' => $e($judet), '{{NUME}}' => $e($JUDETE[$judet]), '{{NUME_LUNG}}' => $e($jn), '{{LOC}}' => $e($loc)));
