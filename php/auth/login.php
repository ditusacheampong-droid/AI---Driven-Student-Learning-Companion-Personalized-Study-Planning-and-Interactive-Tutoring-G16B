<?php
require_once 'functions.php';
require_once __DIR__ . '/../api/ai_auto_start.php';

header('Content-Type: application/json');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    echo json_encode(['success' => false, 'message' => 'Invalid request method']);
    exit();
}

// Get and validate input
$email = sanitizeInput($_POST['email'] ?? '');
$password = $_POST['password'] ?? '';

// Validation
$errors = [];

if (empty($email)) {
    $errors[] = 'Email is required';
} elseif (!validateEmail($email)) {
    $errors[] = 'Invalid email format';
}

if (empty($password)) {
    $errors[] = 'Password is required';
}

if (!empty($errors)) {
    echo json_encode(['success' => false, 'message' => implode(', ', $errors)]);
    exit();
}

// Authenticate user
$result = authenticateUser($email, $password);

if ($result['success']) {
    // Start the AI backend automatically on successful login if it is not running.
    $startup = ensureAiBackendRunning();
    if (!$startup['success']) {
        // Do not block login because the chat UI may still use fallback mode.
        error_log('AI backend auto-start failed: ' . $startup['message']);
    }
}

echo json_encode($result);
?>
