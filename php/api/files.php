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
        verify_csrf_token();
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

            // Forward to the AI backend if it is available
            $backendUrl = getBackendUrl();
            $processed = false;
            $ch = curl_init($backendUrl . '/upload');
            // Check mime type
            $mime = mime_content_type($destPath) ?: 'application/octet-stream';
            $cfile = new CURLFile($destPath, $mime, $origName);
            curl_setopt_array($ch, [
                CURLOPT_RETURNTRANSFER => true,
                CURLOPT_TIMEOUT        => 30,
                CURLOPT_POST           => true,
                CURLOPT_POSTFIELDS     => ['file' => $cfile],
                CURLOPT_FOLLOWLOCATION => true,
                CURLOPT_SSL_VERIFYPEER => false,
            ]);
            $ai_resp = curl_exec($ch);
            $ai_code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
            curl_close($ch);

            if ($ai_code === 200) {
                $ai_data = json_decode($ai_resp, true);
                if (isset($ai_data['success']) && $ai_data['success']) {
                    $processed = true;
                    // Update files table to mark it processed
                    $upd_file = $conn->prepare("UPDATE files SET processed=1 WHERE id=?");
                    $upd_file->bind_param("i", $fileId);
                    $upd_file->execute();
                }
            }

            echo json_encode(['success' => true, 'data' => [
                'id' => $fileId,
                'original_name' => $origName,
                'file_type' => $fileType,
                'file_size' => $fileSize,
                'processed' => $processed
            ]]);
        } else {
            unlink($destPath);
            echo json_encode(['success' => false, 'message' => 'Database error']);
        }
        break;

    // --- DELETE a file ---
    case 'DELETE':
        verify_csrf_token();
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

function getBackendUrl() {
    $envPath = __DIR__ . '/../../.env';
    if (file_exists($envPath)) {
        $lines = file($envPath, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
        foreach ($lines as $line) {
            $line = trim($line);
            if (empty($line) || strpos($line, '#') === 0) continue;
            
            // Parse name and value
            if (strpos($line, '=') !== false) {
                list($name, $value) = explode('=', $line, 2);
                $name = trim($name);
                $value = trim($value);
                
                // Remove quotes if present
                if (preg_match('/^"([^"]*)"$/', $value, $matches) || preg_match("/^'([^']*)'$/", $value, $matches)) {
                    $value = $matches[1];
                }
                
                if (!array_key_exists($name, $_SERVER) && !array_key_exists($name, $_ENV)) {
                    putenv("{$name}={$value}");
                    $_ENV[$name] = $value;
                    $_SERVER[$name] = $value;
                }
            }
        }
    }
    
    // 1. Try environment variable
    $envUrl = getenv('AI_BACKEND_URL');
    if (!empty($envUrl)) {
        return rtrim($envUrl, '/');
    }
    
    // 2. Fallback to ai_config.json
    $configFile = __DIR__ . '/../config/ai_config.json';
    if (file_exists($configFile)) {
        $cfg = json_decode(file_get_contents($configFile), true);
        if (!empty($cfg['backend_url'])) {
            return rtrim($cfg['backend_url'], '/');
        }
    }
    
    // 3. System default — use the current host so the app does not require a hard-coded port.
    $isHttps = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') || ($_SERVER['SERVER_PORT'] ?? '') === '443';
    $scheme = $isHttps ? 'https' : 'http';
    $host = $_SERVER['HTTP_HOST'] ?? ($_SERVER['SERVER_NAME'] ?? 'localhost');
    return rtrim($scheme . '://' . $host, '/');
}
?>

