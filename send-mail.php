<?php
header('Content-Type: application/json; charset=utf-8');

$config = [
    'to'        => 'info@sg-reutlingen.de',
    'smtp_host' => 'smtp.ionos.de',
    'smtp_port' => 587,
    'smtp_user' => 'info@sg-reutlingen.de',
    'smtp_pass' => file_get_contents(__DIR__ . '/.smtp-pass'),
];

if ($config['smtp_pass'] === false) {
    http_response_code(500);
    echo json_encode(['ok' => false, 'error' => 'Mailkonfiguration fehlt.']);
    exit;
}
$config['smtp_pass'] = trim($config['smtp_pass']);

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
if (preg_match('/[\r\n]/', $name . $email)) {
    http_response_code(400);
    echo json_encode(['ok' => false, 'error' => 'Ungültige Eingabe.']);
    exit;
}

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

$body  = "Neue Nachricht über das Kontaktformular der SG Reutlingen Website\r\n";
$body .= "================================================================\r\n\r\n";
$body .= "Name:      $name\r\n";
$body .= "E-Mail:    $email\r\n";
$body .= "Betreff:   $betreff_text\r\n\r\n";
$body .= "Nachricht:\r\n";
$body .= "----------\r\n";
$body .= $nachricht . "\r\n";

$encoded_subject = '=?UTF-8?B?' . base64_encode($subject) . '?=';

$message  = "From: info@sg-reutlingen.de\r\n";
$message .= "To: {$config['to']}\r\n";
$message .= "Reply-To: $email\r\n";
$message .= "Subject: $encoded_subject\r\n";
$message .= "MIME-Version: 1.0\r\n";
$message .= "Content-Type: text/plain; charset=UTF-8\r\n";
$message .= "\r\n";
$message .= $body;

$error = '';
$sent = smtp_send($config, $message, $error);

if ($sent) {
    $_SESSION['last_mail'] = $now;
    echo json_encode(['ok' => true]);
} else {
    http_response_code(500);
    echo json_encode(['ok' => false, 'error' => 'Mail konnte nicht gesendet werden.']);
}

function smtp_send(array $cfg, string $message, string &$error): bool {
    $sock = @fsockopen($cfg['smtp_host'], $cfg['smtp_port'], $errno, $errstr, 10);
    if (!$sock) {
        $error = "Connect failed: $errstr ($errno)";
        return false;
    }
    stream_set_timeout($sock, 10);

    if (!smtp_ok($sock, 220, $error)) return false;

    smtp_cmd($sock, "EHLO sg-reutlingen.de", 250, $error);

    smtp_cmd($sock, "STARTTLS", 220, $error);
    if (!stream_socket_enable_crypto($sock, true, STREAM_CRYPTO_METHOD_TLSv1_2_CLIENT | STREAM_CRYPTO_METHOD_TLSv1_3_CLIENT)) {
        $error = "STARTTLS failed";
        fclose($sock);
        return false;
    }

    smtp_cmd($sock, "EHLO sg-reutlingen.de", 250, $error);

    smtp_cmd($sock, "AUTH LOGIN", 334, $error);
    smtp_cmd($sock, base64_encode($cfg['smtp_user']), 334, $error);
    if (!smtp_cmd($sock, base64_encode($cfg['smtp_pass']), 235, $error)) {
        fclose($sock);
        return false;
    }

    smtp_cmd($sock, "MAIL FROM:<{$cfg['smtp_user']}>", 250, $error);
    smtp_cmd($sock, "RCPT TO:<{$cfg['to']}>", 250, $error);

    if (!smtp_cmd($sock, "DATA", 354, $error)) {
        fclose($sock);
        return false;
    }

    fwrite($sock, $message . "\r\n.\r\n");
    if (!smtp_ok($sock, 250, $error)) {
        fclose($sock);
        return false;
    }

    smtp_cmd($sock, "QUIT", 221, $error);
    fclose($sock);
    return true;
}

function smtp_cmd($sock, string $cmd, int $expect, string &$error): bool {
    fwrite($sock, $cmd . "\r\n");
    return smtp_ok($sock, $expect, $error);
}

function smtp_ok($sock, int $expect, string &$error): bool {
    $response = '';
    while ($line = fgets($sock, 512)) {
        $response .= $line;
        if (isset($line[3]) && $line[3] === ' ') break;
    }
    $code = (int)substr($response, 0, 3);
    if ($code !== $expect) {
        $error = "Expected $expect, got: $response";
        return false;
    }
    return true;
}
