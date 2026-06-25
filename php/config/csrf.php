<?php
// ============================================================
// CSRF Protection Helper
// ============================================================
// Include this file in any endpoint that mutates state (POST/PUT/DELETE).
// It provides two public functions:
//
//   generate_csrf_token()  — returns a token string (and stores it in session)
//   verify_csrf_token()    — validates the token from the request; dies on failure
//
// Tokens are scoped per session and regenerated every 2 hours.
// ============================================================

if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

/**
 * Generate (or retrieve the existing) CSRF token for this session.
 * The token is rotated automatically after $ttl_seconds.
 */
function generate_csrf_token(int $ttl_seconds = 7200): string {
    $now = time();

    // Rotate if expired or missing
    if (
        empty($_SESSION['csrf_token']) ||
        empty($_SESSION['csrf_token_time']) ||
        ($now - $_SESSION['csrf_token_time']) > $ttl_seconds
    ) {
        $_SESSION['csrf_token']      = bin2hex(random_bytes(32));
        $_SESSION['csrf_token_time'] = $now;
    }

    return $_SESSION['csrf_token'];
}

/**
 * Verify the CSRF token supplied by the client.
 * Accepts the token from:
 *   1. X-CSRF-Token request header  (for JS fetch() calls)
 *   2. _csrf field in POST body     (for HTML form submissions)
 *
 * Terminates with 403 + JSON error on failure.
 */
function verify_csrf_token(): void {
    $expected = $_SESSION['csrf_token'] ?? '';

    // Read token from header first, then fall back to POST body
    $provided = $_SERVER['HTTP_X_CSRF_TOKEN']
        ?? $_POST['_csrf']
        ?? '';

    // Also check JSON body for fetch() requests with application/json
    if ($provided === '') {
        $raw = file_get_contents('php://input');
        if ($raw) {
            $body = json_decode($raw, true);
            $provided = $body['_csrf'] ?? '';
        }
    }

    if ($expected === '' || !hash_equals($expected, $provided)) {
        http_response_code(403);
        header('Content-Type: application/json');
        echo json_encode([
            'success' => false,
            'message' => 'Invalid or missing CSRF token. Refresh the page and try again.'
        ]);
        exit;
    }
}
?>
