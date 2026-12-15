<?php
/* Datele publice ale monitorului Rădăuți (folderul date/ de pe monitor.radautiulcivic.ro, deja public), citite din
   același cont de hosting, pentru pagina Rădăuți de pe monitor.accessinfo.ro:  date.php?f=liste.json, date.php?f=sigle/x.png
   Doar fișiere din date/, fără ieșire din folder. Parametrul de prospețime al aplicației (?v=...) se ignoră. */
$f = isset($_GET['f']) ? (string)$_GET['f'] : '';
$f = preg_replace('/\?.*$/s', '', $f);
$baza = realpath(dirname(__DIR__) . '/date');
$cale = $baza ? realpath($baza . '/' . ltrim($f, '/')) : false;
$TIPURI = array('json' => 'application/json; charset=utf-8', 'txt' => 'text/plain; charset=utf-8', 'xml' => 'application/xml; charset=utf-8',
    'ics' => 'text/calendar; charset=utf-8', 'csv' => 'text/csv; charset=utf-8', 'png' => 'image/png', 'jpg' => 'image/jpeg',
    'jpeg' => 'image/jpeg', 'webp' => 'image/webp', 'svg' => 'image/svg+xml');
$ext = strtolower(pathinfo((string)$cale, PATHINFO_EXTENSION));
if ($f === '' || !$cale || strpos($cale, $baza . DIRECTORY_SEPARATOR) !== 0 || !is_file($cale) || !isset($TIPURI[$ext])) {
    http_response_code(404);
    header('Content-Type: application/json; charset=utf-8');
    echo '{}';
    exit;
}
header('Content-Type: ' . $TIPURI[$ext]);
header('Cache-Control: max-age=600');
header('X-Content-Type-Options: nosniff');
readfile($cale);
