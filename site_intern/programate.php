<?php
// Rulat de cron-ul din cPanel la 5 minute (doar din linia de comandă, nu de pe web): dacă o publicare programată din
// panou a ajuns la oră, pornește fluxul GitHub „Publicare pe rețele”. Cron-ul GitHub („*/10”) întârzie uneori ore întregi.
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
date_default_timezone_set('Europe/Bucharest');
$INTERN = __DIR__ . '/date/';
@file_put_contents($INTERN . 'programate-rulat.json', json_encode(['la' => date('c')]));   // semn că rulează cron-ul
function citeste($f) { if (!is_file($f)) return []; $d = json_decode(file_get_contents($f), true); return is_array($d) ? $d : []; }
$P = array_merge(citeste($INTERN . 'publicari.json'), citeste($INTERN . 'publicari-chat.json'));   // din panou și din discuția cu Claude
$S = citeste($INTERN . 'publicari-stare.json');
$acum = date('Y-m-d\TH:i');
$scadente = 0;
foreach ($P as $c) {
  if (($c['stare'] ?? '') !== 'in_asteptare') continue;
  $st = $S[$c['id'] ?? ''] ['stare'] ?? '';
  if (in_array($st, ['publicat', 'partial', 'eroare', 'in_lucru', 'fara_acces'], true)) continue;
  if (($c['cand'] ?? '') === '' || $c['cand'] <= $acum) $scadente++;
}
if (!$scadente) exit(0);
// nu mai des de o dată la 10 minute: fluxul are nevoie de câteva minute ca să termine și să scrie starea
$marca = $INTERN . 'flux-pornit-social.json';
$u = citeste($marca);
if (time() - intval($u['la'] ?? 0) < 600) exit(0);
$h = getenv('HOME') ?: '';
if ($h === '' && preg_match('#^(/home\d*/[^/]+)/#', __DIR__, $m)) $h = $m[1];
$tok = trim((string) @file_get_contents($h . '/monitor-chei/github-token'));
if (!preg_match('/^[A-Za-z0-9_]{20,255}$/', $tok)) { fwrite(STDERR, "lipsește tokenul GitHub\n"); exit(1); }
$ch = curl_init('https://api.github.com/repos/Radautiul-Civic/monitor-local/actions/workflows/social.yml/dispatches');
curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_POSTFIELDS => '{"ref":"main"}', CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 15,
  CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . $tok, 'Accept: application/vnd.github+json', 'X-GitHub-Api-Version: 2022-11-28',
    'User-Agent: monitor-local-intern', 'Content-Type: application/json']]);
curl_exec($ch); $cod = curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
if ($cod === 204) { file_put_contents($marca, json_encode(['la' => time()])); echo "pornit: $scadente\n"; exit(0); }
fwrite(STDERR, "GitHub a răspuns $cod\n"); exit(1);
