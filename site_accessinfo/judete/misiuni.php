<?php
/* Contorul comun al misiunilor (monitor.accessinfo.ro/judete/misiuni.json): câte misiuni s-au făcut în fiecare localitate.
     GET  ?judet=cluj&loc=turda     {"pornit":true,"n":43}   (n apare doar de la PRAG în sus)
     POST judet=cluj&loc=turda      încă una
   Nu se citește și nu se păstrează nimic despre om: nici adresa IP, nici ce misiune a făcut. Împotriva umflării e doar o limită pe oră pentru fiecare localitate.
   Pornit doar în județele lansate (lansare.php); în rest răspunde „pornit: false” și nu scrie nimic. */
require_once __DIR__ . '/lansare.php';
const CONTOR_PRAG = 10, CONTOR_PE_ORA = 60;

function contor_raspuns($d, $cod = 200) {
    http_response_code($cod); header('Content-Type: application/json; charset=utf-8'); header('X-Content-Type-Options: nosniff'); header('Cache-Control: no-store');
    echo json_encode($d); exit;
}
function contor_citeste($f) { $d = json_decode((string)@file_get_contents($f), true); return is_array($d) ? $d : array(); }

$post = isset($_SERVER['REQUEST_METHOD']) && $_SERVER['REQUEST_METHOD'] === 'POST';
$q = $post ? $_POST : $_GET; $j = isset($q['judet']) ? $q['judet'] : ''; $l = isset($q['loc']) ? $q['loc'] : '';
if (!is_string($j) || !judet_lansat($j)) contor_raspuns(array('pornit' => false));
if (!is_string($j) || !is_string($l) || !preg_match('/^[a-z-]{2,40}$/', $j) || !preg_match('/^[a-z0-9-]{2,60}$/', $l) || !is_file(__DIR__ . "/date/$j/loc/$l.json")) contor_raspuns(array('eroare' => 'localitate necunoscută'), 404);
$dir = __DIR__ . '/contor'; $f = $dir . '/misiuni.json'; $k = $j . '/' . $l;
if ($post) {
    if (isset($_SERVER['HTTP_SEC_FETCH_SITE']) && $_SERVER['HTTP_SEC_FETCH_SITE'] !== 'same-origin') contor_raspuns(array('eroare' => 'doar de pe site'), 403);
    if (!is_dir($dir)) @mkdir($dir, 0755, true);
    $h = @fopen($dir . '/lacat', 'c');
    if ($h && flock($h, LOCK_EX)) {
        $d = contor_citeste($f); $ora = (int)floor(time() / 3600);
        $o = isset($d['ora'][$k]) && $d['ora'][$k][0] === $ora ? $d['ora'][$k][1] : 0;
        if ($o < CONTOR_PE_ORA) {
            foreach (isset($d['ora']) ? $d['ora'] : array() as $x => $v) if ($v[0] !== $ora) unset($d['ora'][$x]);
            $d['ora'][$k] = array($ora, $o + 1); $d['n'][$k] = (isset($d['n'][$k]) ? $d['n'][$k] : 0) + 1;
            if (@file_put_contents($f . '.nou', json_encode($d)) !== false) @rename($f . '.nou', $f);
        }
        flock($h, LOCK_UN);
    }
}
$d = contor_citeste($f); $n = isset($d['n'][$k]) ? $d['n'][$k] : 0;
contor_raspuns(array('pornit' => true) + ($n >= CONTOR_PRAG ? array('n' => $n) : array()));
