<?php
/* Formularul „Scrie-ne” de pe monitor.accessinfo.ro/despre/. Același cod ca la Monitorul Rădăuți (contact.php, din rădăcina hostingului):
   mesajele ajung în intern/date/mesaje.json, cu parolă, și se citesc în panoul intern, la „Mesaje”. */
define('MESAJ_ORIGINE', '#^https://monitor\.accessinfo\.ro(/|$)#');
require dirname(__DIR__, 2) . '/contact.php';
