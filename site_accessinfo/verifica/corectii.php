<?php
/* Corecțiile cetățenilor, trimise anonim din pagina verificatorului: unde a greșit scanarea automată.
 * POST JSON {site, versiune, scor, corectii: {id: {automat, corectat, unde}}}. Nu păstrăm nimic despre cine trimite:
 * nici IP-ul (doar contorul limitei, cu IP-ul trecut printr-un hash, 15 minute), nici numele din petiție.
 * Se adaugă câte un rând în verificator-date/corectii/corectii-AAAA-LL.jsonl, citit de fluxul de noapte. */
require __DIR__ . '/scanare_lib.php';

header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');

function raspuns($r, $cod = 200) { http_response_code($cod); echo json_encode($r, JSON_UNESCAPED_UNICODE); exit; }

if ($_SERVER['REQUEST_METHOD'] !== 'POST') raspuns(array('ok' => false, 'eroare' => 'doar POST'), 405);
$corp = file_get_contents('php://input', false, null, 0, 30000);
$j = json_decode((string)$corp, true);
if (!is_array($j) || !isset($j['corectii']) || !is_array($j['corectii'])) raspuns(array('ok' => false, 'eroare' => 'date invalide'), 400);
if (!verifica_limita($_SERVER['REMOTE_ADDR'] ?? '', 'corectii')) raspuns(array('ok' => false, 'eroare' => 'prea multe trimiteri'), 429);

$STARI = array('gasit', 'negasit', 'vechi', 'partial', 'nu_se_aplica');
$site = parse_url((string)($j['site'] ?? ''), PHP_URL_HOST);
if (!$site || !preg_match('/^[a-z0-9.-]{3,200}$/i', $site)) raspuns(array('ok' => false, 'eroare' => 'site invalid'), 400);
$rand = array(
    'primit' => gmdate('c'),
    'site' => strtolower(preg_replace('/^www\./i', '', $site)),
    'versiune' => substr(preg_replace('/[^0-9a-z.-]/i', '', (string)($j['versiune'] ?? '')), 0, 20),
    'scor' => max(0, min(100, (int)($j['scor'] ?? 0))),
    'corectii' => array(),
);
foreach (array_slice($j['corectii'], 0, 80, true) as $id => $c) {
    if (!preg_match('/^[a-z0-9_]{1,40}$/', (string)$id) || !is_array($c)) continue;
    $a = (string)($c['automat'] ?? ''); $n = (string)($c['corectat'] ?? '');
    if (!in_array($a, $STARI, true) || !in_array($n, $STARI, true)) continue;
    $u = (string)($c['unde'] ?? '');
    if ($u !== '' && (strlen($u) > 500 || !preg_match('~^https?://[^\s<>"]+$~i', $u))) $u = '';
    $rand['corectii'][$id] = array('automat' => $a, 'corectat' => $n, 'unde' => $u);
}
if (!$rand['corectii']) raspuns(array('ok' => false, 'eroare' => 'nicio corecție validă'), 400);

$f = verifica_dosar('corectii') . DIRECTORY_SEPARATOR . 'corectii-' . gmdate('Y-m') . '.jsonl';
if (is_file($f) && filesize($f) > 20 * 1048576) raspuns(array('ok' => false, 'eroare' => 'spațiu plin'), 507);
$ok = @file_put_contents($f, json_encode($rand, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . "\n", FILE_APPEND | LOCK_EX);
raspuns(array('ok' => $ok !== false));
