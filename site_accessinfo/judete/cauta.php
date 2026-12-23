<?php
/* Căutarea în hotărârile din toată țara: monitor.accessinfo.ro/judete/cauta.json?q=taxe+locale&judet=cluj&loc=turda&tema=drumuri&zile=30&sar=0
   Citește hotarari.idx (câte un rând scurt, fără diacritice, de hotărâre; cele noi întâi) și ia din hotarari.dat doar rândurile de arătat.
   Le scrie monitor_colector/national.py („cautare”). Actele care numesc o persoană nu sunt în index. Nu se ține minte ce caută cineva. */
if (!isset($AICI)) { http_response_code(404); exit; }
header('Content-Type: application/json; charset=utf-8'); header('X-Content-Type-Options: nosniff'); header('Cache-Control: public, max-age=600');
$G = function ($k, $m = 80) { $v = isset($_GET[$k]) && is_string($_GET[$k]) ? $_GET[$k] : ''; return trim(function_exists('mb_substr') ? mb_substr($v, 0, $m, 'UTF-8') : substr($v, 0, $m)); };
$iesi = function ($o) { echo json_encode($o, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE); exit; };
$simplu = function ($t) {
    $t = strtr($t, array('ă' => 'a', 'â' => 'a', 'î' => 'i', 'ș' => 's', 'ş' => 's', 'ț' => 't', 'ţ' => 't', 'Ă' => 'a', 'Â' => 'a', 'Î' => 'i', 'Ș' => 's', 'Ş' => 's', 'Ț' => 't', 'Ţ' => 't', 'á' => 'a', 'é' => 'e', 'ó' => 'o', 'ö' => 'o', 'ő' => 'o', 'ü' => 'u'));
    return trim(preg_replace('/[^a-z0-9]+/', ' ', strtolower($t)));
};
/* „taxelor” găsește și „taxe”: se compară începutul cuvântului, fără terminație */
$radacina_cuv = function ($c) {
    if (strlen($c) < 4 || preg_match('/\d/', $c)) return $c;
    foreach (array('urilor', 'elor', 'ilor', 'ului', 'urile', 'uri', 'ele', 'ile', 'lor', 'iei', 'ul', 'ii', 'ea', 'ei', 'ie', 'e', 'a', 'i', 'u') as $t)
        if (strlen($c) - strlen($t) >= 3 && substr($c, -strlen($t)) === $t) return substr($c, 0, -strlen($t));
    return $c;
};
$SAR = array('de', 'la', 'in', 'si', 'a', 'al', 'ale', 'din', 'pe', 'cu', 'pentru', 'privind', 'sau', 'un', 'o', 'lui', 'comuna', 'comunei', 'orasul', 'orasului', 'municipiul', 'municipiului', 'hotarare', 'hotarari', 'hotararea', 'hcl');
$cuv = array();
foreach (array_slice(explode(' ', $simplu($G('q', 120))), 0, 8) as $c) if ($c !== '' && !in_array($c, $SAR, true)) $cuv[] = ' ' . $radacina_cuv($c);
$jud = preg_match('/^[a-z-]{2,40}$/', $G('judet')) ? '|' . $G('judet') . '|' : '';
$loc = preg_match('/^[a-z0-9-]{2,80}$/', $G('loc')) ? '|' . $G('loc') . '|' : '';
$tema = preg_match('/^[a-z]{2,20}$/', $G('tema')) ? '#' . $G('tema') . '#' : '';
$zile = min(3700, max(0, (int)$G('zile'))); $de_la = $zile ? date('Y-m-d', time() - $zile * 86400) : '';
$sar = min(5000, max(0, (int)$G('sar'))); $CATE = 30;
$I = @fopen($AICI . '/hotarari.idx', 'rb'); $D = @fopen($AICI . '/hotarari.dat', 'rb');
if (!$I || !$D) { http_response_code(503); $iesi(array('eroare' => 'indexul se scrie chiar acum')); }
usort($cuv, function ($a, $b) { return strlen($b) - strlen($a); });
$ace = array_values(array_filter(array_merge($loc !== '' ? array($loc) : array(), $cuv, array($tema, $jud)), 'strlen'));   // întâi ce e mai rar
$total = 0; $poz = array(); $pj = array(); $pl = array(); $rest_ = ''; $gata = false;
while (!$gata && ($b = fread($I, 4194304)) !== false && ($b !== '' || $rest_ !== '')) {
    $ultim = $b === ''; $b = $rest_ . $b;
    if (!$ultim) { $k = strrpos($b, "\n"); if ($k === false) { $rest_ = $b; continue; } $rest_ = substr($b, $k + 1); $b = substr($b, 0, $k + 1); } else $rest_ = '';
    $p = 0; $n = strlen($b);
    while ($p < $n) {
        if ($ace) {   // sare direct la primul rând cu cel mai rar cuvânt căutat
            $h = strpos($b, $ace[0], $p); if ($h === false) break;
            $x = strrpos($b, "\n", $h - $n); $p = $x === false ? 0 : $x + 1;
        }
        $f = strpos($b, "\n", $p); if ($f === false) $f = $n;
        $r = substr($b, $p, $f - $p); $p = $f + 1;
        $v = explode(' ', $r, 3); if (count($v) < 3) continue;
        if ($de_la !== '' && $v[1] < $de_la) { $gata = true; break; }
        $ok = true; foreach ($ace as $a) if (strpos($r, $a) === false) { $ok = false; break; }
        if (!$ok) continue;
        $total++;
        $m = explode('|', $v[2], 4); if (isset($m[2])) { $pj[$m[1]] = (isset($pj[$m[1]]) ? $pj[$m[1]] : 0) + 1; $pl[$m[1] . '/' . $m[2]] = 1; }
        if ($total > $sar && count($poz) < $CATE) $poz[] = array((int)$v[0], $v[1]);
    }
}
$out = array();
foreach ($poz as $x) {
    fseek($D, $x[0]); $r = explode("\t", rtrim((string)fgets($D, 8192), "\n"));
    if (count($r) < 8 || $r[0] !== $x[1]) { http_response_code(503); $iesi(array('eroare' => 'indexul se scrie chiar acum')); }
    $out[] = array($r[0], $r[1], $r[2], $r[3], (int)$r[4], (int)$r[5], $r[6], $r[7]);
}
arsort($pj);
$iesi(array('total' => $total, 'localitati' => count($pl), 'sar' => $sar, 'judete' => $pj, 'r' => $out));
