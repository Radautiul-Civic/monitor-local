<?php
/* Datele publice ale monitorului Rădăuți (folderul date/ de pe monitor.radautiulcivic.ro), citite din același cont de
   hosting, pentru pagina monitor.accessinfo.ro. Doar fișierele din listă; nimic intern (litigii, declarații etc.). */
$PERMISE = array('liste.json', 'sedinte.json', 'indicatori.json');
$f = isset($_GET['f']) ? basename((string)$_GET['f']) : '';
$cale = dirname(__DIR__) . '/date/' . $f;
if (!in_array($f, $PERMISE, true) || !is_file($cale)) {
    http_response_code(404);
    header('Content-Type: application/json; charset=utf-8');
    echo '{}';
    exit;
}
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: max-age=600');
readfile($cale);
