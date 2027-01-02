<?php
/* Aprobarea articolelor scurte despre hotărâri (monitor.accessinfo.ro/intern/articole/, folder protejat cu parolă). Regulile: docs/ARTICOLE.md.
     date/ciorne.json    ciornele, scrise de fluxul „Articole” (monitor_colector/articole.py); de aici doar se citesc
     date/decizii.json   ce s-a hotărât: {id: {stare: aprobat | respins | ciorna, la, de, art: textul aprobat}}
     ../../judete/date/<județ>/articole.json   doar articolele aprobate, citite de pagina localității
   Fișierul se urcă la fiecare publicare a paginilor; modificările se fac în depozit. */
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: no-store'); header('X-Content-Type-Options: nosniff');
$DATE = __DIR__ . '/date'; $PUBLIC = defined('ARTICOLE_PUBLIC') ? ARTICOLE_PUBLIC : dirname(dirname(__DIR__)) . '/judete/date';

function iesire($d, $cod = 200) { http_response_code($cod); echo json_encode($d, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES); exit; }
function citeste($f) { $d = is_file($f) ? json_decode((string)file_get_contents($f), true) : null; return is_array($d) ? $d : array(); }
function scrie($f, $d) {
    if (!is_dir(dirname($f))) @mkdir(dirname($f), 0755, true);
    $t = $f . '.' . getmypid() . '.tmp';
    if (@file_put_contents($t, json_encode($d, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)) === false || !@rename($t, $f)) iesire(array('eroare' => 'Nu am putut salva.'), 500);
}
function rand_curat($x, $max) { $x = is_string($x) ? trim(preg_replace('/\s+/u', ' ', $x)) : ''; return mb_substr($x, 0, $max); }
function paragrafe($L, $max = 4, $lung = 700) { $o = array(); foreach (is_array($L) ? $L : array() as $x) { $x = rand_curat($x, $lung); if ($x !== '') $o[] = $x; } return array_slice($o, 0, $max); }

if (($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'GET') iesire(array('ciorne' => (object)citeste("$DATE/ciorne.json"), 'decizii' => (object)citeste("$DATE/decizii.json")));
if ($_SERVER['REQUEST_METHOD'] !== 'POST') iesire(array('eroare' => 'metodă nepermisă'), 405);
if (!preg_match('~^https://monitor\.accessinfo\.ro(/|$)~', $_SERVER['HTTP_ORIGIN'] ?? ($_SERVER['HTTP_REFERER'] ?? ''))) iesire(array('eroare' => 'cerere refuzată'), 403);   // o pagină străină nu poate aproba în numele nostru
$brut = defined('ARTICOLE_CERERE') ? ARTICOLE_CERERE : (string)file_get_contents('php://input');
$in = strlen($brut) <= 60000 ? json_decode($brut, true) : null; if (!is_array($in)) iesire(array('eroare' => 'date invalide'), 400);
$id = is_string($in['id'] ?? null) ? $in['id'] : ''; $stare = $in['stare'] ?? '';
if (!preg_match('~^([a-z-]{2,40})/([a-z0-9-]{2,60}/\d{1,4}-20\d\d)$~', $id, $m) || !in_array($stare, array('aprobat', 'respins', 'ciorna'), true)) iesire(array('eroare' => 'cerere greșită'), 400);
$C = citeste("$DATE/ciorne.json"); if (!isset($C[$id])) iesire(array('eroare' => 'Ciorna nu mai există. Reîncarcă pagina.'), 404);
if (!is_dir($DATE)) @mkdir($DATE, 0755, true);
$lacat = fopen("$DATE/lacat", 'c'); if ($lacat) flock($lacat, LOCK_EX);
$D = citeste("$DATE/decizii.json"); $P = citeste("$PUBLIC/$m[1]/articole.json"); $acum = date('c');
$d = array('stare' => $stare, 'la' => $acum, 'de' => $_SERVER['REMOTE_USER'] ?? ($_SERVER['PHP_AUTH_USER'] ?? ''));
unset($P[$m[2]]);
if ($stare === 'aprobat') {
    $a = is_array($in['art'] ?? null) ? $in['art'] : array(); $cifre = array();
    foreach (is_array($a['cifre'] ?? null) ? array_slice($a['cifre'], 0, 6) : array() as $x) if (is_array($x) && rand_curat($x[0] ?? '', 90) !== '' && rand_curat($x[1] ?? '', 60) !== '') $cifre[] = array(rand_curat($x[0], 90), rand_curat($x[1], 60));
    $art = array('t' => rand_curat($a['t'] ?? '', 110), 'hot' => paragrafe($a['hot'] ?? null), 'ins' => paragrafe($a['ins'] ?? null), 'fa' => paragrafe($a['fa'] ?? null), 'cifre' => $cifre);
    if ($art['t'] === '' || !$art['hot'] || !$art['ins'] || !$art['fa']) iesire(array('eroare' => 'Lipsește titlul sau unul dintre cei trei pași.'), 400);
    $d['art'] = $art; $P[$m[2]] = $art + array('d' => $C[$id]['data'], 'la' => substr($acum, 0, 10));
}
$D[$id] = $d; scrie("$DATE/decizii.json", $D); scrie("$PUBLIC/$m[1]/articole.json", $P ? $P : new stdClass);
iesire(array('ok' => true, 'publice' => count($P)));
