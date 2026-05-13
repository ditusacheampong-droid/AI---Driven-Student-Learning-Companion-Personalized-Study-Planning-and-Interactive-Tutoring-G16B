<?php
/**
 * AI Tutor Proxy — forwards frontend requests to the Colab/FastAPI backend.
 * The backend URL is stored server-side so users never see it.
 *
 * Usage:  POST /php/api/ai_proxy.php?action=chat
 *         POST /php/api/ai_proxy.php?action=upload   (multipart)
 *         POST /php/api/ai_proxy.php?action=quiz
 *         POST /php/api/ai_proxy.php?action=reminder
 *         GET  /php/api/ai_proxy.php?action=health
 *         GET  /php/api/ai_proxy.php?action=progress
 */

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') { http_response_code(200); exit; }

// ── Backend URL config ─────────────────────────────────────
// Reads from ai_config.json (created by admin settings page)
$configFile = __DIR__ . '/../config/ai_config.json';

function getBackendUrl() {
    global $configFile;
    if (file_exists($configFile)) {
        $cfg = json_decode(file_get_contents($configFile), true);
        if (!empty($cfg['backend_url'])) return rtrim($cfg['backend_url'], '/');
    }
    return 'http://localhost:8000'; // fallback
}

function saveBackendUrl($url) {
    global $configFile;
    $cfg = [];
    if (file_exists($configFile)) {
        $cfg = json_decode(file_get_contents($configFile), true) ?: [];
    }
    $cfg['backend_url'] = $url;
    $cfg['updated_at']  = date('c');
    file_put_contents($configFile, json_encode($cfg, JSON_PRETTY_PRINT));
}

// ── Proxy helpers ──────────────────────────────────────────
function proxyJson($endpoint, $data = null, $method = 'POST') {
    $url = getBackendUrl() . $endpoint;
    $ch  = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT        => 60,
        CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_SSL_VERIFYPEER => false,
    ]);

    if ($method === 'POST' && $data !== null) {
        curl_setopt($ch, CURLOPT_POST, true);
        curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($data));
        curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/json']);
    }

    $resp = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $err  = curl_error($ch);
    curl_close($ch);

    if ($err) return ['error' => "Connection failed: $err", '_http' => 0];
    $json = json_decode($resp, true);
    $json['_http'] = $code;
    return $json;
}

function proxyUpload($endpoint) {
    $url = getBackendUrl() . $endpoint;

    if (empty($_FILES['file'])) {
        return ['error' => 'No file uploaded', '_http' => 400];
    }

    $file = $_FILES['file'];
    $cfile = new CURLFile($file['tmp_name'], $file['type'], $file['name']);

    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT        => 120,
        CURLOPT_POST           => true,
        CURLOPT_POSTFIELDS     => ['file' => $cfile],
        CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_SSL_VERIFYPEER => false,
    ]);

    $resp = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $err  = curl_error($ch);
    curl_close($ch);

    if ($err) return ['error' => "Upload failed: $err", '_http' => 0];
    $json = json_decode($resp, true);
    $json['_http'] = $code;
    return $json;
}

// ── Route actions ──────────────────────────────────────────
$action = $_GET['action'] ?? '';

switch ($action) {

    case 'health':
        $r = proxyJson('/health', null, 'GET');
        $http = $r['_http'] ?? 0; unset($r['_http']);
        http_response_code($http ?: 502);
        echo json_encode($http ? $r : ['status' => 'offline', 'error' => $r['error'] ?? 'Cannot reach AI service']);
        break;

    case 'upload':
        $r = proxyUpload('/upload');
        $http = $r['_http'] ?? 0; unset($r['_http']);
        http_response_code($http ?: 502);
        echo json_encode($r);
        break;

    case 'chat':
        $body = json_decode(file_get_contents('php://input'), true);
        $r = proxyJson('/chat', $body);
        $http = $r['_http'] ?? 0; unset($r['_http']);
        http_response_code($http ?: 502);
        echo json_encode($r);
        break;

    case 'quiz':
        $body = json_decode(file_get_contents('php://input'), true);
        $r = proxyJson('/quiz', $body);
        $http = $r['_http'] ?? 0; unset($r['_http']);
        http_response_code($http ?: 502);
        echo json_encode($r);
        break;

    case 'reminder':
        $body = json_decode(file_get_contents('php://input'), true);
        $r = proxyJson('/reminder', $body);
        $http = $r['_http'] ?? 0; unset($r['_http']);
        http_response_code($http ?: 502);
        echo json_encode($r);
        break;

    case 'progress':
        $r = proxyJson('/progress', null, 'GET');
        $http = $r['_http'] ?? 0; unset($r['_http']);
        http_response_code($http ?: 502);
        echo json_encode($r);
        break;

    default:
        http_response_code(400);
        echo json_encode(['error' => 'Invalid action. Use: health, upload, chat, quiz, reminder, progress']);
}
