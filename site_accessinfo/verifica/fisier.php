<?php
/* Listele oficiale de proiecte finanțate (Excel, CSV, PDF, ZIP), pentru colectorul nostru: fisier.php?u=<adresa>.
 * Site-urile instituțiilor de mai jos răspund doar cererilor din România. Se aduc numai fișiere de pe ele, sub numele nostru, cu protecțiile din
 * scanare_lib.php; robots.txt îl verifică colectorul (monitor_colector/finantari.py). Nu se păstrează nimic pe server. */
require __DIR__ . '/scanare_lib.php';
const FISIER_SITE = array('mdlpa.ro', 'afm.ro', 'data.gov.ro', 'gov.ro', 'mfe.gov.ro', 'pnrr.gov.ro', 'fonduri-ue.ro', 'cni.com.ro', 'mmediu.ro', 'edu.ro');
const FISIER_MAX = 41943040;   // 40 MB
header('X-Content-Type-Options: nosniff'); header('Cache-Control: no-store'); header('X-Robots-Tag: noindex');
function fisier_gata($cod, $m) { http_response_code($cod); header('Content-Type: text/plain; charset=utf-8'); echo $m; exit; }
function fisier_permis($g) { foreach (FISIER_SITE as $s) if ($g === $s || substr($g, -strlen($s) - 1) === '.' . $s) return true; return false; }

if ($_SERVER['REQUEST_METHOD'] !== 'GET') fisier_gata(405, 'doar GET');
$u = isset($_GET['u']) ? trim((string)$_GET['u']) : '';
if ($u === '' || strlen($u) > 2000) fisier_gata(400, 'lipsește adresa');
if (!verifica_limita($_SERVER['REMOTE_ADDR'] ?? '', 'fisier')) fisier_gata(429, 'prea multe cereri');
@set_time_limit(240);
for ($i = 0; $i < 5; $i++) {
    $t = verifica_tinta($u);
    if (is_string($t)) fisier_gata(400, $t);
    if (!fisier_permis($t[1])) fisier_gata(403, 'site nepermis');
    $f = tmpfile(); $n = 0; $tip = ''; $loc = ''; $ca = null;
    for ($k = 0; $k < 2; $k++) {
        $ch = curl_init($u); $ip = strpos($t[3], ':') !== false ? '[' . $t[3] . ']' : $t[3];
        curl_setopt_array($ch, array(CURLOPT_RESOLVE => array($t[1] . ':' . $t[2] . ':' . $ip), CURLOPT_FOLLOWLOCATION => false, CURLOPT_CONNECTTIMEOUT => 15, CURLOPT_TIMEOUT => 220, CURLOPT_USERAGENT => VERIFICA_UA,
            CURLOPT_SSL_VERIFYPEER => true, CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS,
            CURLOPT_HEADERFUNCTION => function ($c, $h) use (&$tip, &$loc) { if (preg_match('/^content-type:\s*(.+)$/i', trim($h), $m)) $tip = trim($m[1]); if (preg_match('/^location:\s*(.+)$/i', trim($h), $m)) $loc = trim($m[1]); return strlen($h); },
            CURLOPT_WRITEFUNCTION => function ($c, $d) use (&$n, $f) { $n += strlen($d); return $n > FISIER_MAX ? 0 : fwrite($f, $d); }));
        if ($ca) curl_setopt($ch, CURLOPT_CAINFO, $ca);
        curl_exec($ch); $e = curl_errno($ch); $s = (int)curl_getinfo($ch, CURLINFO_RESPONSE_CODE); curl_close($ch);
        if ($e === 60 && !$ca && ($ca = verifica_lant($t[1], $t[2], $t[3]))) continue;
        break;
    }
    if ($e) fisier_gata(502, 'conexiune eșuată (' . $e . ')');
    if ($s >= 300 && $s < 400 && $loc !== '') { $u = verifica_absolut($loc, $u); fclose($f); continue; }
    if ($s !== 200) fisier_gata(502, 'stare ' . $s);
    header('Content-Type: application/octet-stream'); header('Content-Disposition: attachment; filename="fisier"'); header('X-Tip-Sursa: ' . preg_replace('/[^\w\/;=. +-]/', '', $tip)); header('Content-Length: ' . $n);
    rewind($f); fpassthru($f); exit;
}
fisier_gata(502, 'prea multe redirecționări');
