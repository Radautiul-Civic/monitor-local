<?php
/* Proxy-ul verificatorului de transparență: scanare.php?u=<adresa> întoarce JSON {ok, status, url, tip, corp}.
 * Aduce o singură pagină publică; scanarea o conduce motor.js din browser. Regulile de siguranță: scanare_lib.php. */
require __DIR__ . '/scanare_lib.php';

header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');

function iesire($r, $cod = 200) {
    http_response_code($cod);
    echo json_encode($r, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE);
    exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'GET') iesire(array('ok' => false, 'eroare' => 'doar GET'), 405);
$u = isset($_GET['u']) ? trim((string)$_GET['u']) : '';
if ($u === '' || strlen($u) > 2000) iesire(array('ok' => false, 'eroare' => 'lipsește adresa'), 400);
if (!verifica_limita($_SERVER['REMOTE_ADDR'] ?? '')) iesire(array('ok' => false, 'status' => 429, 'eroare' => 'Prea multe cereri. Încearcă din nou peste câteva minute.'), 429);

iesire(verifica_din_cache($u));
