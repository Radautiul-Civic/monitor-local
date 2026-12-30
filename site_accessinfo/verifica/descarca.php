<?php
/* Listele oficiale de proiecte finanțate (PNRR, Anghel Saligny, AFM, fonduri europene). Site-urile instituțiilor răspund doar cererilor din România, așa că
 * le descarcă serverul nostru, pornit de cron-ul din cPanel (site_intern/programate.php), niciodată de pe web. Colectorul (monitor_colector/finantari.py)
 * lasă prin FTP lista de adrese în verificator-date/finantari/cerute.json și ia de acolo fișierele, apoi le șterge.
 * Doar de pe site-urile din DESCARCA_SITE, sub numele nostru, cu robots.txt respectat; un refuz (403, verificare anti-robot) rămâne refuz. */
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
require_once __DIR__ . '/scanare_lib.php';
const DESCARCA_SITE = array('mdlpa.ro', 'afm.ro', 'gov.ro', 'fonduri-ue.ro', 'cni.com.ro', 'mmediu.ro', 'edu.ro');
const DESCARCA_MAX = 83886080, DESCARCA_TIMP = 230;   // 80 MB pe fișier; o rulare se oprește înainte de următoarea (cron la 5 minute)

function descarca_permis($g) { foreach (DESCARCA_SITE as $s) if ($g === $s || substr($g, -strlen($s) - 1) === '.' . $s) return true; return false; }
function descarca_una($u, $dest) {
    for ($i = 0; $i < 6; $i++) {
        $t = verifica_tinta($u);
        if (is_string($t)) return array('eroare' => $t);
        if (!descarca_permis($t[1])) return array('eroare' => 'site nepermis');
        $n = 0; $tip = ''; $loc = ''; $ca = null; $ip = strpos($t[3], ':') !== false ? '[' . $t[3] . ']' : $t[3];
        for ($k = 0; $k < 2; $k++) {
            $f = fopen($dest, 'wb'); $n = 0; $ch = curl_init($u);
            curl_setopt_array($ch, array(CURLOPT_RESOLVE => array($t[1] . ':' . $t[2] . ':' . $ip), CURLOPT_FOLLOWLOCATION => false, CURLOPT_CONNECTTIMEOUT => 20, CURLOPT_TIMEOUT => 200, CURLOPT_USERAGENT => VERIFICA_UA, CURLOPT_ENCODING => '',
                CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS,
                CURLOPT_HEADERFUNCTION => function ($c, $h) use (&$tip, &$loc) { if (preg_match('/^content-type:\s*(.+)$/i', trim($h), $m)) $tip = trim($m[1]); if (preg_match('/^location:\s*(.+)$/i', trim($h), $m)) $loc = trim($m[1]); return strlen($h); },
                CURLOPT_WRITEFUNCTION => function ($c, $d) use (&$n, $f) { $n += strlen($d); return $n > DESCARCA_MAX ? 0 : fwrite($f, $d); }));
            if ($ca) curl_setopt($ch, CURLOPT_CAINFO, $ca);
            curl_exec($ch); $e = curl_errno($ch); $s = (int)curl_getinfo($ch, CURLINFO_RESPONSE_CODE); curl_close($ch); fclose($f);
            if ($e === 60 && !$ca && ($ca = verifica_lant($t[1], $t[2], $t[3]))) continue;
            break;
        }
        if ($e) return array('eroare' => 'conexiune eșuată (' . $e . ')');
        if ($s >= 300 && $s < 400 && $loc !== '') { $u = verifica_absolut($loc, $u); $loc = ''; continue; }
        return array('stare' => $s, 'tip' => $tip, 'n' => $n, 'url' => $u);
    }
    return array('eroare' => 'prea multe redirecționări');
}
/* robots.txt: grupul „*”, cea mai lungă regulă potrivită câștigă */
function descarca_robots($u, $dir) {
    static $R = array(); $p = parse_url($u); $b = $p['scheme'] . '://' . $p['host'] . (isset($p['port']) ? ':' . $p['port'] : '');
    if (!isset($R[$b])) {
        $R[$b] = array(); $x = descarca_una($b . '/robots.txt', $dir . '/robots.tmp');
        if (($x['stare'] ?? 0) === 200) {
            $eu = false; $dupa = false;
            foreach (preg_split('/\R/', preg_replace('/^\xEF\xBB\xBF/', '', (string)file_get_contents($dir . '/robots.tmp', false, null, 0, 200000))) as $l) {
                if (!preg_match('/^\s*(user-agent|allow|disallow)\s*:\s*([^#]*)/i', $l, $m)) continue;
                $k = strtolower($m[1]); $v = trim($m[2]);
                if ($k === 'user-agent') { if ($dupa) $eu = false; $dupa = false; if ($v === '*') $eu = true; } else { $dupa = true; if ($eu && $v !== '') $R[$b][] = array($v, $k === 'allow'); }
            }
        }
        @unlink($dir . '/robots.tmp');
    }
    $cale = (isset($p['path']) ? $p['path'] : '/') . (isset($p['query']) ? '?' . $p['query'] : ''); $lung = -1; $da = true;
    foreach ($R[$b] as $r) if (preg_match('~^' . str_replace(array('\*', '\$'), array('.*', '$'), preg_quote($r[0], '~')) . '~', $cale) && (strlen($r[0]) > $lung || strlen($r[0]) === $lung && $r[1])) { $lung = strlen($r[0]); $da = $r[1]; }
    return $da;
}
function descarca_tot() {
    $dir = verifica_dosar('finantari'); $c = @json_decode((string)@file_get_contents($dir . '/cerute.json'), true);
    if (!is_array($c) || empty($c['u'])) return;
    $l = fopen($dir . '/lacat', 'c'); if (!$l || !flock($l, LOCK_EX | LOCK_NB)) return;
    $S = @json_decode((string)@file_get_contents($dir . '/stare.json'), true); if (!is_array($S) || ($S['id'] ?? '') !== $c['id']) $S = array('id' => $c['id'], 'f' => array());
    @set_time_limit(0); $t0 = time();
    foreach (array_slice($c['u'], 0, 600) as $u) {
        if (!is_string($u) || isset($S['f'][$u])) continue;
        if (time() - $t0 > DESCARCA_TIMP) break;
        $nume = sha1($u) . '.bin';
        $r = is_string(verifica_tinta($u)) ? array('eroare' => 'adresă nepermisă') : (descarca_robots($u, $dir) ? descarca_una($u, $dir . '/' . $nume) : array('eroare' => 'robots.txt nu permite'));
        if (isset($r['eroare'])) @unlink($dir . '/' . $nume); else $r['f'] = $nume;
        $S['f'][$u] = $r; file_put_contents($dir . '/stare.nou', json_encode($S, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE)); rename($dir . '/stare.nou', $dir . '/stare.json');
        sleep(1);
    }
    flock($l, LOCK_UN);
}
if (!defined('DESCARCA_TEST')) descarca_tot();
