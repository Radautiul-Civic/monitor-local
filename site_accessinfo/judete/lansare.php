<?php
/* Județele lansate: paginile lor pot fi găsite pe Google, iar contorul comun al misiunilor e pornit pentru localitățile lor. Restul rămân cu noindex.
   Un județ se adaugă aici doar cu acordul lui Luca. Suceava: județul de probă, 25.12.2026.
   Bacău, Botoșani, Buzău, Cluj, Olt și Vâlcea: 2.01.2027, după poarta de lansare (docs/PLAN.md). */
if (!defined('JUDETE_LANSATE')) define('JUDETE_LANSATE', 'suceava bacau botosani buzau cluj olt valcea');

function judet_lansat($judet) { return $judet !== '' && in_array($judet, explode(' ', JUDETE_LANSATE), true); }

/* Adresa principală a unei localități: aceeași pagină se deschide la mai multe adrese, iar motoarele de căutare trebuie să o rețină pe una singură.
   $reg = localitățile cu monitor complet (uat/index.json); $slug = numele din registru sau din județ. */
function adresa_principala($judet, $loc, $inrolat, $JUDETE) {
    if ($inrolat === 'radauti') return 'https://monitor.radautiulcivic.ro/';   // Rădăuțiul are monitorul lui
    if ($inrolat !== '' && !isset($JUDETE[$inrolat])) return "https://$inrolat.accessinfo.ro/";
    return "https://$judet.accessinfo.ro/" . ($loc !== '' ? "$loc/" : '');
}
function pagina_lansata($t, $judet, $adresa) {
    if (!judet_lansat($judet)) return $t;
    return preg_replace('~<meta name="robots"[^>]*>~', '<meta name="robots" content="index, follow">' . "\n" . '<link rel="canonical" href="' . htmlspecialchars($adresa, ENT_QUOTES, 'UTF-8') . '">', $t, 1);
}
