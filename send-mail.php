<?php
header('Content-Type: application/json; charset=utf-8');

$to = 'info@sg-reutlingen.de';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['ok' => false, 'error' => 'Method not allowed']);
    exit;
}

$name      = trim($_POST['name'] ?? '');
$email     = trim($_POST['email'] ?? '');
$betreff   = trim($_POST['betreff'] ?? 'Sonstiges');
$nachricht = trim($_POST['nachricht'] ?? '');

if ($name === '' || $email === '' || $nachricht === '') {
    http_response_code(400);
    echo json_encode(['ok' => false, 'error' => 'Bitte alle Pflichtfelder ausfüllen.']);
    exit;
}

if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    http_response_code(400);
    echo json_encode(['ok' => false, 'error' => 'Ungültige E-Mail-Adresse.']);
    exit;
}

// Prevent header injection
if (preg_match('/[\r\n]/', $name . $email)) {
    http_response_code(400);
    echo json_encode(['ok' => false, 'error' => 'Ungültige Eingabe.']);
    exit;
}

// Simple rate limit via session
session_start();
$now = time();
if (isset($_SESSION['last_mail']) && ($now - $_SESSION['last_mail']) < 60) {
    http_response_code(429);
    echo json_encode(['ok' => false, 'error' => 'Bitte warte eine Minute vor dem nächsten Versand.']);
    exit;
}

$betreff_map = [
    'mitgliedschaft' => 'Mitgliedschaft',
    'fussball'       => 'Fussball',
    'tennis'         => 'Tennis',
    'badminton'      => 'Badminton',
    'volleyball'     => 'Volleyball',
    'gorodki'        => 'Gorodki',
    'jedermann'      => 'Jedermann',
    'sonstiges'      => 'Sonstiges',
];
$betreff_text = $betreff_map[$betreff] ?? 'Sonstiges';
$subject = "Kontaktformular: $betreff_text – von $name";

$body  = "Neue Nachricht über das Kontaktformular der SG Reutlingen Website\n";
$body .= "================================================================\n\n";
$body .= "Name:      $name\n";
$body .= "E-Mail:    $email\n";
$body .= "Betreff:   $betreff_text\n\n";
$body .= "Nachricht:\n";
$body .= "----------\n";
$body .= $nachricht . "\n";

$headers  = "From: info@sg-reutlingen.de\r\n";
$headers .= "Reply-To: " . $email . "\r\n";
$headers .= "Content-Type: text/plain; charset=UTF-8\r\n";
$headers .= "X-Mailer: SG-Reutlingen-Kontaktformular\r\n";

$sent = mail($to, '=?UTF-8?B?' . base64_encode($subject) . '?=', $body, $headers, '-f info@sg-reutlingen.de');

if ($sent) {
    $_SESSION['last_mail'] = $now;
    echo json_encode(['ok' => true]);
} else {
    http_response_code(500);
    echo json_encode(['ok' => false, 'error' => 'Mail konnte nicht gesendet werden.']);
}
