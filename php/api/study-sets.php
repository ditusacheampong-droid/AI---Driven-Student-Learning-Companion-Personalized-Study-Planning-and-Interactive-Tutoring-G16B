<?php
// ============================================================
// API: Study Sets CRUD
// ============================================================
require_once '../auth/functions.php';
header('Content-Type: application/json');
// Tighten CORS — wildcard + CSRF don't mix
header('Access-Control-Allow-Origin: ' . ($_SERVER['HTTP_ORIGIN'] ?? ''));
header('Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, X-CSRF-Token');
header('Access-Control-Allow-Credentials: true');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') { exit(0); }


if (!isLoggedIn()) {
    echo json_encode(['success' => false, 'message' => 'Unauthorized']); exit();
}

$userId = $_SESSION['user_id'];
$method = $_SERVER['REQUEST_METHOD'];

switch ($method) {

    // --- LIST all study sets for this user ---
    case 'GET':
        $id = intval($_GET['id'] ?? 0);
        if ($id > 0) {
            $stmt = $conn->prepare("SELECT ss.*, COUNT(f.id) AS file_count 
                FROM study_sets ss LEFT JOIN files f ON f.study_set_id = ss.id 
                WHERE ss.id = ? AND ss.user_id = ? GROUP BY ss.id");
            $stmt->bind_param("ii", $id, $userId);
        } else {
            $stmt = $conn->prepare("SELECT ss.*, COUNT(f.id) AS file_count 
                FROM study_sets ss LEFT JOIN files f ON f.study_set_id = ss.id 
                WHERE ss.user_id = ? GROUP BY ss.id ORDER BY ss.updated_at DESC");
            $stmt->bind_param("i", $userId);
        }
        $stmt->execute();
        $result = $stmt->get_result();
        $sets = [];
        while ($row = $result->fetch_assoc()) { $sets[] = $row; }
        echo json_encode(['success' => true, 'data' => $sets]);
        break;

    // --- CREATE a new study set ---
    case 'POST':
        verify_csrf_token();
        $body = json_decode(file_get_contents('php://input'), true) ?? $_POST;
        $title = trim($body['title'] ?? '');
        $description = trim($body['description'] ?? '');
        $subject = trim($body['subject'] ?? '');
        $color = trim($body['color'] ?? '#2563eb');

        if (empty($title)) {
            echo json_encode(['success' => false, 'message' => 'Title is required']); exit();
        }

        $stmt = $conn->prepare("INSERT INTO study_sets (user_id, title, description, subject, color) VALUES (?, ?, ?, ?, ?)");
        $stmt->bind_param("issss", $userId, $title, $description, $subject, $color);

        if ($stmt->execute()) {
            $newId = $conn->insert_id;
            logActivity($userId, 'study_set_created', "Created study set: $title", $newId);
            $stmt2 = $conn->prepare("SELECT ss.*, COUNT(f.id) AS file_count FROM study_sets ss LEFT JOIN files f ON f.study_set_id = ss.id WHERE ss.id = ? GROUP BY ss.id");
            $stmt2->bind_param("i", $newId);
            $stmt2->execute();
            $newSet = $stmt2->get_result()->fetch_assoc();
            echo json_encode(['success' => true, 'data' => $newSet]);
        } else {
            echo json_encode(['success' => false, 'message' => 'Failed to create study set']);
        }
        break;

    // --- UPDATE a study set ---
    case 'PUT':
        verify_csrf_token();
        $body = json_decode(file_get_contents('php://input'), true);
        $id = intval($body['id'] ?? 0);
        $title = trim($body['title'] ?? '');
        $description = trim($body['description'] ?? '');
        $subject = trim($body['subject'] ?? '');
        $color = trim($body['color'] ?? '#2563eb');

        if (!$id || empty($title)) {
            echo json_encode(['success' => false, 'message' => 'ID and title are required']); exit();
        }

        $stmt = $conn->prepare("UPDATE study_sets SET title=?, description=?, subject=?, color=? WHERE id=? AND user_id=?");
        $stmt->bind_param("ssssii", $title, $description, $subject, $color, $id, $userId);
        $stmt->execute();
        echo json_encode(['success' => true]);
        break;

    // --- DELETE a study set ---
    case 'DELETE':
        verify_csrf_token();
        $id = intval($_GET['id'] ?? 0);
        if (!$id) { echo json_encode(['success' => false, 'message' => 'ID required']); exit(); }
        $stmt = $conn->prepare("DELETE FROM study_sets WHERE id=? AND user_id=?");
        $stmt->bind_param("ii", $id, $userId);
        $stmt->execute();
        echo json_encode(['success' => true]);
        break;
}

function logActivity($userId, $type, $desc, $relId = null) {
    global $conn;
    $stmt = $conn->prepare("INSERT INTO activity_log (user_id, action_type, description, related_id) VALUES (?,?,?,?)");
    $stmt->bind_param("issi", $userId, $type, $desc, $relId);
    $stmt->execute();
}
?>
