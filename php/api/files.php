<?php
// ============================================================
// API: File Upload & Management
// ============================================================
require_once '../auth/functions.php';
header('Content-Type: application/json');

if (!isLoggedIn()) {
    echo json_encode(['success' => false, 'message' => 'Unauthorized']); exit();
}

$userId = $_SESSION['user_id'];
$method = $_SERVER['REQUEST_METHOD'];
$uploadDir = __DIR__ . '/../uploads/';

// Ensure uploads directory exists
if (!is_dir($uploadDir)) { mkdir($uploadDir, 0755, true); }

switch ($method) {

    // --- LIST files in a study set ---
    case 'GET':
        $studySetId = intval($_GET['study_set_id'] ?? 0);
        if (!$studySetId) { echo json_encode(['success' => false, 'message' => 'study_set_id required']); exit(); }

        $stmt = $conn->prepare("SELECT f.* FROM files f 
            JOIN study_sets ss ON ss.id = f.study_set_id 
            WHERE f.study_set_id = ? AND ss.user_id = ? ORDER BY f.created_at DESC");
        $stmt->bind_param("ii", $studySetId, $userId);
        $stmt->execute();
        $result = $stmt->get_result();
        $files = [];
        while ($row = $result->fetch_assoc()) {
            unset($row['upload_path']); // Don't expose server path
            $files[] = $row;
        }
        echo json_encode(['success' => true, 'data' => $files]);
        break;

    // --- UPLOAD a file ---
    case 'POST':
        $studySetId = intval($_POST['study_set_id'] ?? 0);
        if (!$studySetId) { echo json_encode(['success' => false, 'message' => 'study_set_id required']); exit(); }

        // Verify the study set belongs to this user
        $check = $conn->prepare("SELECT id FROM study_sets WHERE id=? AND user_id=?");
        $check->bind_param("ii", $studySetId, $userId);
        $check->execute();
        if ($check->get_result()->num_rows === 0) {
            echo json_encode(['success' => false, 'message' => 'Study set not found']); exit();
        }

        if (!isset($_FILES['file'])) {
            echo json_encode(['success' => false, 'message' => 'No file uploaded']); exit();
        }

        $file = $_FILES['file'];
        $origName = $file['name'];
        $fileSize = $file['size'];
        $tmpPath = $file['tmp_name'];
        $ext = strtolower(pathinfo($origName, PATHINFO_EXTENSION));

        // Allowed extensions
        $allowed = ['pdf', 'pptx', 'ppt', 'docx', 'doc', 'txt', 'jpg', 'jpeg', 'png', 'gif', 'mp4', 'xlsx', 'csv'];
        if (!in_array($ext, $allowed)) {
            echo json_encode(['success' => false, 'message' => "File type .$ext is not allowed"]); exit();
        }

        // Max size: 50MB
        if ($fileSize > 50 * 1024 * 1024) {
            echo json_encode(['success' => false, 'message' => 'File too large. Maximum size is 50MB']); exit();
        }

        // Save with a unique name
        $safeName = uniqid('file_') . '_' . preg_replace('/[^a-zA-Z0-9._-]/', '_', $origName);
        $destPath = $uploadDir . $safeName;

        if (!move_uploaded_file($tmpPath, $destPath)) {
            echo json_encode(['success' => false, 'message' => 'Failed to save file']); exit();
        }

        // Determine file type category
        $typeMap = ['pdf'=>'pdf','pptx'=>'presentation','ppt'=>'presentation','docx'=>'document','doc'=>'document',
                    'txt'=>'text','jpg'=>'image','jpeg'=>'image','png'=>'image','gif'=>'image','mp4'=>'video',
                    'xlsx'=>'spreadsheet','csv'=>'spreadsheet'];
        $fileType = $typeMap[$ext] ?? 'other';

        $stmt = $conn->prepare("INSERT INTO files (study_set_id, user_id, filename, original_name, file_type, file_size, upload_path, processed) VALUES (?,?,?,?,?,?,?,0)");
        $stmt->bind_param("iisssiss", $studySetId, $userId, $safeName, $origName, $fileType, $fileSize, $destPath);

        if ($stmt->execute()) {
            $fileId = $conn->insert_id;
            // Log activity
            $stmt2 = $conn->prepare("INSERT INTO activity_log (user_id, action_type, description, related_id) VALUES (?,?,?,?)");
            $action = 'file_uploaded';
            $desc = "Uploaded: $origName";
            $stmt2->bind_param("issi", $userId, $action, $desc, $fileId);
            $stmt2->execute();
            // Update study set updated_at
            $upd = $conn->prepare("UPDATE study_sets SET updated_at=NOW() WHERE id=?");
            $upd->bind_param("i", $studySetId);
            $upd->execute();

            echo json_encode(['success' => true, 'data' => [
                'id' => $fileId,
                'original_name' => $origName,
                'file_type' => $fileType,
                'file_size' => $fileSize,
                'processed' => false
            ]]);
        } else {
            unlink($destPath);
            echo json_encode(['success' => false, 'message' => 'Database error']);
        }
        break;

    // --- DELETE a file ---
    case 'DELETE':
        $fileId = intval($_GET['id'] ?? 0);
        if (!$fileId) { echo json_encode(['success' => false, 'message' => 'id required']); exit(); }

        $stmt = $conn->prepare("SELECT f.* FROM files f JOIN study_sets ss ON ss.id=f.study_set_id WHERE f.id=? AND ss.user_id=?");
        $stmt->bind_param("ii", $fileId, $userId);
        $stmt->execute();
        $row = $stmt->get_result()->fetch_assoc();
        if (!$row) { echo json_encode(['success' => false, 'message' => 'File not found']); exit(); }

        if (file_exists($row['upload_path'])) { unlink($row['upload_path']); }
        $del = $conn->prepare("DELETE FROM files WHERE id=?");
        $del->bind_param("i", $fileId);
        $del->execute();
        echo json_encode(['success' => true]);
        break;
}
?>
