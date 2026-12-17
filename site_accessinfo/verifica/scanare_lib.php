<?php
/* Funcțiile proxy-ului verificatorului (scanare.php): aduce o singură pagină publică pentru motorul din browser.
 *
 * Protecții: doar http/https pe porturile 80 și 443, fără utilizator și parolă în adresă; numele se rezolvă aici
 * și se cere ca toate adresele IP să fie publice (fără rețele interne, loopback, link-local, CGNAT), iar conexiunea
 * se face exact la IP-ul verificat (CURLOPT_RESOLVE), ca un DNS schimbat între timp să nu ducă în rețeaua internă;
 * redirecționările se urmează de mână, fiecare verificată la fel; corpul se taie la 3 MB și se păstrează doar pentru
 * HTML, XML, JSON și text; limită de cereri pe IP și cache de 12 ore pe adresă.
 * VERIFICA_PERMITE_LOCAL=1 (doar în teste) lasă și loopback-ul. Datele de lucru: verifica_baza().
 */

const VERIFICA_MAX = 3145728;
const VERIFICA_UA = 'MonitorLocal-Verificator/1.0 (+https://monitor.accessinfo.ro/verifica; Asociatia Radautiul Civic)';
const VERIFICA_CACHE_ORE = 12;
const VERIFICA_LIMITA = 400;            // cereri pe IP la 15 minute (o scanare face 80-130); VERIFICA_LIMITA din mediu, doar în teste
const VERIFICA_FEREASTRA = 900;

/* Folderul de lucru al verificatorului (cache, limită, corecții): verificator-date/, lângă accessinfo/ și intern/
   (la rădăcina contului FTP, deci colectorul poate citi corecțiile), închis pentru web prin .htaccess.
   VERIFICA_DATE îl schimbă (teste); dacă nu se poate scrie acolo, folderul temporar al serverului. */
function verifica_baza() {
    static $baza = null;
    if ($baza !== null) return $baza;
    $c = getenv('VERIFICA_DATE') ?: dirname(__DIR__, 2) . DIRECTORY_SEPARATOR . 'verificator-date';
    if (!is_dir($c)) @mkdir($c, 0700, true);
    if (is_dir($c) && is_writable($c)) {
        if (!is_file($c . '/.htaccess')) @file_put_contents($c . '/.htaccess', VERIFICA_HTACCESS);
        if (!is_file($c . '/index.html')) @file_put_contents($c . '/index.html', '');
    } else {
        $c = sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'verificator';
    }
    return $baza = $c;
}
const VERIFICA_HTACCESS = "# verificatorul de transparență: date de lucru, nu se servesc pe web\n<IfModule mod_authz_core.c>\nRequire all denied\n</IfModule>\n<IfModule !mod_authz_core.c>\nOrder allow,deny\nDeny from all\n</IfModule>\n";

function verifica_dosar($nume) {
    $d = verifica_baza() . DIRECTORY_SEPARATOR . $nume;
    if (!is_dir($d)) @mkdir($d, 0700, true);
    return $d;
}

function verifica_ip_public($ip) {
    if (getenv('VERIFICA_PERMITE_LOCAL') === '1' && ($ip === '127.0.0.1' || $ip === '::1')) return true;
    if (!filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE)) return false;
    if (filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4)) {
        $n = ip2long($ip);
        $blocate = array(array('100.64.0.0', 10), array('192.0.0.0', 24), array('198.18.0.0', 15), array('0.0.0.0', 8), array('169.254.0.0', 16), array('224.0.0.0', 3));
        foreach ($blocate as $b) {
            $masca = -1 << (32 - $b[1]);
            if (($n & $masca) === (ip2long($b[0]) & $masca)) return false;
        }
        return true;
    }
    $l = strtolower($ip);
    if ($l === '::1' || $l === '::' || strpos($l, 'fe80:') === 0 || strpos($l, 'fc') === 0 || strpos($l, 'fd') === 0 || strpos($l, '::ffff:') === 0) return false;
    return true;
}

/* adresa -> array(url, gazdă, port, ip) sau mesaj de eroare (string) */
function verifica_tinta($url) {
    $p = parse_url($url);
    if (!$p || empty($p['scheme']) || empty($p['host'])) return 'adresă invalidă';
    $s = strtolower($p['scheme']);
    if ($s !== 'http' && $s !== 'https') return 'doar http și https';
    if (isset($p['user']) || isset($p['pass'])) return 'adresă cu utilizator';
    $port = isset($p['port']) ? (int)$p['port'] : ($s === 'https' ? 443 : 80);
    if ($port !== 80 && $port !== 443 && getenv('VERIFICA_PERMITE_LOCAL') !== '1') return 'port nepermis';
    $gazda = strtolower(rtrim($p['host'], '.'));
    $gazda = trim($gazda, '[]');
    if (filter_var($gazda, FILTER_VALIDATE_IP)) {
        $ipuri = array($gazda);
    } else {
        if (!preg_match('/^[a-z0-9.-]+$/', $gazda) || strpos($gazda, '.') === false) return 'nume de gazdă invalid';
        $ipuri = gethostbynamel($gazda) ?: array();
        $v6 = @dns_get_record($gazda, DNS_AAAA) ?: array();
        foreach ($v6 as $r) if (!empty($r['ipv6'])) $ipuri[] = $r['ipv6'];
        if (!$ipuri) return 'numele nu se rezolvă';
    }
    foreach ($ipuri as $ip) if (!verifica_ip_public($ip)) return 'adresă internă, nepermisă';
    return array($url, $gazda, $port, $ipuri[0]);
}

function verifica_text($tip) {
    return $tip === '' || preg_match('~(html|xml|json|text/plain)~i', $tip);
}

function verifica_utf8($corp, $tip) {
    $cs = '';
    if (preg_match('/charset=["\']?([\w-]+)/i', $tip, $m)) $cs = strtolower($m[1]);
    elseif (preg_match('/<meta[^>]+charset=["\']?([\w-]+)/i', substr($corp, 0, 4096), $m)) $cs = strtolower($m[1]);
    if (!in_array($cs, array('iso-8859-2', 'windows-1250', 'iso-8859-1', 'windows-1252'), true)) {
        if (!function_exists('mb_check_encoding') || mb_check_encoding($corp, 'UTF-8')) return $corp;
        $cs = 'windows-1250';                               // text care nu e UTF-8 valid: cel mai probabil codarea românească veche
    }
    if (function_exists('iconv')) {
        $c = @iconv(strtoupper($cs), 'UTF-8//IGNORE', $corp);
        if ($c !== false && $c !== '') return $c;
    }
    if (function_exists('mb_convert_encoding')) {
        // mbstring nu are Windows-1250; ISO-8859-2 are aceleași coduri pentru ă, â, î, ș, ț
        try { return mb_convert_encoding($corp, 'UTF-8', $cs === 'windows-1252' || $cs === 'iso-8859-1' ? 'Windows-1252' : 'ISO-8859-2'); } catch (\Throwable $e) { }
    }
    return $corp;
}

/* Unele site-uri (primariasv.ro) trimit doar certificatul lor, fără intermediarul emitentului. Browserele îl iau
   singure din adresa „CA Issuers” a certificatului; curl nu. Facem la fel: aducem intermediarul (tot printr-o adresă
   publică verificată) și îl adăugăm la autoritățile de încredere ale sistemului. Verificarea rămâne completă: lanțul
   trebuie să ajungă tot la o autoritate rădăcină cunoscută. Întoarce calea unui fișier de autorități sau null. */
function verifica_lant($gazda, $port, $ip) {
    $f = verifica_dosar('lant') . DIRECTORY_SEPARATOR . sha1($gazda) . '.pem';   // în folderul de lucru, nu în cel temporar comun
    if (is_file($f) && filemtime($f) > time() - 7 * 86400) return $f;
    $ctx = stream_context_create(array('ssl' => array('capture_peer_cert' => true, 'verify_peer' => false, 'verify_peer_name' => false, 'SNI_enabled' => true, 'peer_name' => $gazda)));
    $ipc = strpos($ip, ':') !== false ? '[' . $ip . ']' : $ip;
    $s = @stream_socket_client('ssl://' . $ipc . ':' . $port, $en, $es, 6, STREAM_CLIENT_CONNECT, $ctx);
    if (!$s) return null;
    $p = stream_context_get_params($s); fclose($s);
    if (empty($p['options']['ssl']['peer_certificate'])) return null;
    $info = openssl_x509_parse($p['options']['ssl']['peer_certificate']);
    $aia = isset($info['extensions']['authorityInfoAccess']) ? $info['extensions']['authorityInfoAccess'] : '';
    if (!preg_match('~CA Issuers - URI:(https?://\S+)~', $aia, $m)) return null;
    $t = verifica_tinta($m[1]);
    if (is_string($t)) return null;
    $der = ''; $ch = curl_init($m[1]);
    curl_setopt_array($ch, array(CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 10, CURLOPT_RESOLVE => array($t[1] . ':' . $t[2] . ':' . $t[3]), CURLOPT_USERAGENT => VERIFICA_UA));
    $der = curl_exec($ch); curl_close($ch);
    if (!$der || strlen($der) > 20000) return null;
    $pem = strpos($der, '-----BEGIN CERTIFICATE-----') !== false ? $der
        : "-----BEGIN CERTIFICATE-----\n" . chunk_split(base64_encode($der), 64, "\n") . "-----END CERTIFICATE-----\n";
    if (!@openssl_x509_parse($pem)) return null;
    $loc = openssl_get_cert_locations();
    $sistem = '';
    foreach (array(ini_get('curl.cainfo'), ini_get('openssl.cafile'), $loc['default_cert_file'], '/etc/ssl/certs/ca-certificates.crt', '/etc/pki/tls/certs/ca-bundle.crt') as $c) {
        if ($c && is_readable($c)) { $sistem = file_get_contents($c); break; }
    }
    if ($sistem === '') return null;
    file_put_contents($f, $sistem . "\n" . $pem);
    return $f;
}

/* o cerere, fără redirecționări automate */
function verifica_o_cerere($t, $ca = null) {
    list($url, $gazda, $port, $ip) = $t;
    $tip = ''; $status = 0; $loc = ''; $corp = ''; $text = null;
    $ch = curl_init($url);
    $ipc = strpos($ip, ':') !== false ? '[' . $ip . ']' : $ip;
    curl_setopt_array($ch, array(
        CURLOPT_RESOLVE => array($gazda . ':' . $port . ':' . $ipc),
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_CONNECTTIMEOUT => 6,
        CURLOPT_TIMEOUT => 15,
        CURLOPT_USERAGENT => VERIFICA_UA,
        CURLOPT_HTTPHEADER => array('Accept: text/html,application/xhtml+xml,application/xml,application/json;q=0.9,*/*;q=0.5', 'Accept-Language: ro,en;q=0.5'),
        CURLOPT_ENCODING => '',
        CURLOPT_SSL_VERIFYPEER => true,
        CURLOPT_HEADERFUNCTION => function ($ch, $h) use (&$tip, &$loc) {
            if (preg_match('/^content-type:\s*(.+)$/i', trim($h), $m)) $tip = trim($m[1]);
            if (preg_match('/^location:\s*(.+)$/i', trim($h), $m)) $loc = trim($m[1]);
            return strlen($h);
        },
        CURLOPT_WRITEFUNCTION => function ($ch, $d) use (&$corp, &$tip, &$text) {
            if ($text === null) $text = verifica_text($tip);
            if (!$text) return 0;                                // document: ne ajung antetele
            $corp .= $d;
            return strlen($corp) > VERIFICA_MAX ? 0 : strlen($d);
        },
    ));
    if (defined('CURLOPT_PROTOCOLS')) curl_setopt($ch, CURLOPT_PROTOCOLS, CURLPROTO_HTTP | CURLPROTO_HTTPS);
    if ($ca) curl_setopt($ch, CURLOPT_CAINFO, $ca);
    curl_exec($ch);
    $err = curl_errno($ch);
    if ($err === 60 && !$ca && stripos($url, 'https:') === 0) {   // lanț de certificate incomplet: îl completăm și reîncercăm
        curl_close($ch);
        $lant = verifica_lant($gazda, $port, $ip);
        if ($lant) return verifica_o_cerere($t, $lant);
        return array('ok' => false, 'status' => 0, 'url' => $url, 'eroare' => 'certificatul site-ului nu poate fi verificat');
    }
    $status = (int)curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
    curl_close($ch);
    if ($err && $err !== 23 && !$status) return array('ok' => false, 'status' => 0, 'url' => $url, 'eroare' => 'conexiune eșuată (' . $err . ')');
    return array('status' => $status, 'url' => $url, 'tip' => $tip, 'corp' => $corp, 'loc' => $loc);
}

function verifica_adu($url) {
    for ($i = 0; $i < 6; $i++) {
        $t = verifica_tinta($url);
        if (is_string($t)) return array('ok' => false, 'status' => 0, 'url' => $url, 'eroare' => $t);
        $r = verifica_o_cerere($t);
        if (isset($r['eroare'])) return $r;
        if ($r['status'] >= 300 && $r['status'] < 400 && $r['loc'] !== '') {
            $url = verifica_absolut($r['loc'], $url);
            continue;
        }
        $corp = verifica_text($r['tip']) ? verifica_utf8(substr($r['corp'], 0, VERIFICA_MAX), $r['tip']) : '';
        return array('ok' => $r['status'] >= 200 && $r['status'] < 300, 'status' => $r['status'], 'url' => $url, 'tip' => $r['tip'], 'corp' => $corp);
    }
    return array('ok' => false, 'status' => 0, 'url' => $url, 'eroare' => 'prea multe redirecționări');
}

function verifica_absolut($rel, $baza) {
    if (preg_match('~^https?://~i', $rel)) return $rel;
    $b = parse_url($baza);
    $orig = $b['scheme'] . '://' . $b['host'] . (isset($b['port']) ? ':' . $b['port'] : '');
    if (strpos($rel, '//') === 0) return $b['scheme'] . ':' . $rel;
    if (strpos($rel, '/') === 0) return $orig . $rel;
    $dir = isset($b['path']) ? preg_replace('~/[^/]*$~', '/', $b['path']) : '/';
    return $orig . $dir . $rel;
}

/* true dacă IP-ul mai are cereri; numără cererea ($tip: alt contor, de exemplu pentru corecții) */
function verifica_limita($ip, $tip = '') {
    $f = verifica_dosar('limita') . DIRECTORY_SEPARATOR . sha1($tip . $ip) . '.json';
    $h = @fopen($f, 'c+');
    if (!$h) return true;
    flock($h, LOCK_EX);
    $t = json_decode(stream_get_contents($h), true) ?: array();
    $acum = time();
    $t = array_values(array_filter($t, function ($x) use ($acum) { return $x > $acum - VERIFICA_FEREASTRA; }));
    $ok = count($t) < (getenv('VERIFICA_LIMITA') ? (int)getenv('VERIFICA_LIMITA') : VERIFICA_LIMITA);
    if ($ok) $t[] = $acum;
    ftruncate($h, 0); rewind($h); fwrite($h, json_encode($t));
    flock($h, LOCK_UN); fclose($h);
    return $ok;
}

function verifica_din_cache($url) {
    $f = verifica_dosar('cache') . DIRECTORY_SEPARATOR . sha1($url) . '.json';
    if (is_file($f) && filemtime($f) > time() - VERIFICA_CACHE_ORE * 3600) {
        $r = json_decode(file_get_contents($f), true);
        if (is_array($r)) { $r['cache'] = true; return $r; }
    }
    $r = verifica_adu($url);
    if (!isset($r['eroare'])) @file_put_contents($f, json_encode($r, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE));
    return $r;
}
