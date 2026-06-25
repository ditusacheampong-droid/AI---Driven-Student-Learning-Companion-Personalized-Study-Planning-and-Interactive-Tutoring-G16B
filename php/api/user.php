<?php
require_once '../auth/functions.php';
header('Content-Type: application/json');

if (!isLoggedIn()) {
    echo json_encode(['success' => false, 'message' => 'Unauthorized']);
    exit;
}

$user_id = $_SESSION['user_id'];
$action = $_GET['action'] ?? '';

if ($action === 'add_xp') {
    verify_csrf_token(); // CSRF check for state-mutating action
    $data = json_decode(file_get_contents('php://input'), true);
    $xp_to_add = intval($data['xp'] ?? 0);

    if ($xp_to_add > 0) {
        $stmt = $conn->prepare("UPDATE users SET xp = xp + ? WHERE id = ?");
        $stmt->bind_param("ii", $xp_to_add, $user_id);
        
        if ($stmt->execute()) {
            $conn->query("UPDATE users SET level = FLOOR(xp / 1000) + 1 WHERE id = $user_id");
            $user = getUserById($user_id);
            echo json_encode([
                'success' => true, 
                'xp' => $user['xp'], 
                'level' => $user['level'],
                'added' => $xp_to_add
            ]);
        } else {
            echo json_encode(['success' => false, 'message' => 'Save failed']);
        }
    }
} elseif ($action === 'stats') {
    $user = getUserById($user_id);
    echo json_encode(['success' => true, 'data' => $user]);
}
?>
