<?php
// ============================================================
// API: CSRF Token Endpoint
// GET  php/api/csrf_token.php  → returns the current session token
// The JS layer fetches this once per page load and attaches the
// token to every POST/PUT/DELETE request via X-CSRF-Token header.
// ============================================================
require_once '../auth/functions.php';
header('Content-Type: application/json');

if (!isLoggedIn()) {
    echo json_encode(['success' => false, 'message' => 'Unauthorized']);
    exit;
}

echo json_encode([
    'success' => true,
    'token'   => generate_csrf_token()
]);
?>
