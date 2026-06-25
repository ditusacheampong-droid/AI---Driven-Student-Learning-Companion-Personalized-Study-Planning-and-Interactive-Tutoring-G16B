<?php
/**
 * AI backend auto-start helper.
 * Attempts to launch the local FastAPI service in the background when needed.
 */

function getAiProjectRoot() {
    return dirname(__DIR__, 2);
}

function loadAiEnv() {
    $envPath = getAiProjectRoot() . DIRECTORY_SEPARATOR . '.env';
    if (!file_exists($envPath)) {
        return;
    }
    $lines = file($envPath, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    foreach ($lines as $line) {
        $line = trim($line);
        if ($line === '' || strpos($line, '#') === 0) {
            continue;
        }
        if (strpos($line, '=') === false) {
            continue;
        }
        list($name, $value) = explode('=', $line, 2);
        $name = trim($name);
        $value = trim($value);
        if (preg_match('/^"(.*)"$/', $value, $m) || preg_match("/^'(.*)'$/", $value, $m)) {
            $value = $m[1];
        }
        if (!array_key_exists($name, $_SERVER) && !array_key_exists($name, $_ENV)) {
            putenv("{$name}={$value}");
            $_ENV[$name] = $value;
            $_SERVER[$name] = $value;
        }
    }
}

function getAiBackendUrl() {
    loadAiEnv();
    $url = getenv('AI_BACKEND_URL');
    if (!empty($url)) {
        return rtrim($url, '/');
    }
    return 'http://127.0.0.1:8000';
}

function getAiBackendPort() {
    $url = getAiBackendUrl();
    if (preg_match('#^https?://[^:/]+:(\d+)#', $url, $matches)) {
        return (int)$matches[1];
    }
    return 8000;
}

function locatePythonBinary() {
    if (!empty(getenv('PYTHON_CMD'))) {
        return getenv('PYTHON_CMD');
    }
    
    $root = getAiProjectRoot();
    $candidates = [
        $root . DIRECTORY_SEPARATOR . '.venv' . DIRECTORY_SEPARATOR . 'Scripts' . DIRECTORY_SEPARATOR . 'python.exe',
        'python',
        'python3',
        'C:\\Python312\\python.exe',
        'C:\\Python311\\python.exe',
        'C:\\Python310\\python.exe',
        'C:\\Python39\\python.exe',
        'C:\\Python38\\python.exe'
    ];

    foreach ($candidates as $candidate) {
        $command = strpos($candidate, '\\') !== false ? escapeshellarg($candidate) : $candidate;
        $output = null;
        $returnVar = null;
        @exec("$command --version 2>&1", $output, $returnVar);
        if ($returnVar === 0 && !empty($output)) {
            return $candidate;
        }
    }

    // Try system PATH lookup
    $output = null;
    $returnVar = null;
    @exec('where python 2>NUL', $output, $returnVar);
    if ($returnVar === 0 && !empty($output)) {
        return trim($output[0]);
    }

    return null;
}

function isLocalAiBackendRemote() {
    $url = getAiBackendUrl();
    return stripos($url, 'pythonanywhere.com') !== false || stripos($url, 'http://') !== 0 && stripos($url, 'https://') !== 0;
}

function isAiServiceAvailable() {
    $url = getAiBackendUrl() . '/health';
    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 3,
        CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_SSL_VERIFYPEER => false,
    ]);
    $resp = curl_exec($ch);
    $http = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $err = curl_error($ch);
    curl_close($ch);

    if ($err || $http !== 200) {
        return false;
    }
    $json = json_decode($resp, true);
    return is_array($json) && isset($json['status']) && $json['status'] === 'ready';
}

function startAiBackendProcess() {
    static $alreadyStarted = false;
    if ($alreadyStarted) {
        return ['success' => false, 'message' => 'AI backend start already attempted'];
    }
    $alreadyStarted = true;

    if (isLocalAiBackendRemote()) {
        return ['success' => false, 'message' => 'Backend URL points to a remote AI service'];
    }

    if (isAiServiceAvailable()) {
        return ['success' => true, 'message' => 'AI service already running'];
    }

    $python = locatePythonBinary();
    if (!$python) {
        return ['success' => false, 'message' => 'Python executable not found'];
    }

    $root = getAiProjectRoot();
    $script = $root . DIRECTORY_SEPARATOR . 'ai-service' . DIRECTORY_SEPARATOR . 'app.py';
    if (!file_exists($script)) {
        return ['success' => false, 'message' => 'AI service script not found: ' . $script];
    }

    $port = getAiBackendPort();
    $cmd = sprintf(
        'cmd /c start "" /B cmd /c "set FASTAPI_PORT=%d && %s %s" > NUL 2>&1',
        $port,
        escapeshellarg($python),
        escapeshellarg($script)
    );

    if (function_exists('popen')) {
        @pclose(@popen($cmd, 'r'));
    } elseif (function_exists('exec')) {
        @exec($cmd);
    } else {
        return ['success' => false, 'message' => 'No background process launcher available'];
    }

    // Give the backend a few seconds to initialize.
    for ($i = 0; $i < 6; $i++) {
        sleep(1);
        if (isAiServiceAvailable()) {
            return ['success' => true, 'message' => 'AI backend started successfully'];
        }
    }

    return ['success' => false, 'message' => 'Failed to start AI backend after multiple attempts'];
}

function ensureAiBackendRunning() {
    if (isLocalAiBackendRemote()) {
        return ['success' => false, 'message' => 'Remote backend configured'];
    }
    if (isAiServiceAvailable()) {
        return ['success' => true, 'message' => 'AI backend already available'];
    }
    return startAiBackendProcess();
}
