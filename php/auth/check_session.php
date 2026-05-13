<?php
require_once 'functions.php';

header('Content-Type: application/json');

if (isLoggedIn()) {
    $user = getUserById($_SESSION['user_id']);
    echo json_encode([
        'success' => true,
        'user' => $user
    ]);
} else {
    echo json_encode([
        'success' => false,
        'message' => 'Not logged in'
    ]);
}
?>
