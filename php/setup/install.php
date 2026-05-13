<?php
// ============================================================
// AI for Studying — Database Installer
// Visit: http://localhost/ai-studying/setup/install.php
// ============================================================
session_start();
$installed = false;
$error = '';
$success = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $host = $_POST['db_host'] ?? 'localhost';
    $user = $_POST['db_user'] ?? 'root';
    $pass = $_POST['db_pass'] ?? '';
    $dbname = $_POST['db_name'] ?? 'ai_studying';

    // Connect without database
    $conn = new mysqli($host, $user, $pass);
    if ($conn->connect_error) {
        $error = "Connection failed: " . $conn->connect_error;
    } else {
        // Read and execute SQL file
        $sqlFile = __DIR__ . '/database.sql';
        if (!file_exists($sqlFile)) {
            $error = "database.sql not found in setup directory";
        } else {
            $sql = file_get_contents($sqlFile);
            $conn->multi_query($sql);
            // Consume all results
            do {
                if ($result = $conn->store_result()) $result->free();
            } while ($conn->more_results() && $conn->next_result());

            if ($conn->error && !strpos($conn->error, 'Duplicate entry')) {
                $error = "SQL Error: " . $conn->error;
            } else {
                $installed = true;
                $success = "Database '$dbname' installed successfully! All tables created.";

                // Update database config file
                $configContent = "<?php\n// Database configuration\ndefine('DB_HOST', '$host');\ndefine('DB_USER', '$user');\ndefine('DB_PASS', '$pass');\ndefine('DB_NAME', '$dbname');\n\n\$conn = new mysqli(DB_HOST, DB_USER, DB_PASS, DB_NAME);\nif (\$conn->connect_error) {\n    die(json_encode(['success' => false, 'message' => 'Database connection failed']));\n}\n\$conn->set_charset('utf8mb4');\n?>\n";
                file_put_contents(__DIR__ . '/../config/database.php', $configContent);
            }
            $conn->close();
        }
    }
}

// Ensure uploads directory exists
$uploadsDir = __DIR__ . '/../uploads';
if (!is_dir($uploadsDir)) {
    mkdir($uploadsDir, 0755, true);
    file_put_contents($uploadsDir . '/.htaccess', "Options -Indexes\n");
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Install – AI for Studying</title>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    *{box-sizing:border-box;margin:0;padding:0}
    body{font-family:'DM Sans',sans-serif;background:#f0f2f5;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}
    .card{background:#fff;border-radius:16px;padding:40px;max-width:500px;width:100%;box-shadow:0 8px 24px rgba(0,0,0,.1)}
    .logo{font-size:22px;font-weight:700;text-align:center;margin-bottom:8px}.logo span{color:#2563eb}
    .subtitle{text-align:center;color:#9ca3af;font-size:14px;margin-bottom:28px}
    .form-group{margin-bottom:18px}
    .label{font-size:13px;font-weight:600;color:#374151;margin-bottom:5px;display:block}
    .input{width:100%;padding:10px 12px;border:1px solid #e5e7eb;border-radius:8px;font-family:inherit;font-size:14px}
    .input:focus{outline:none;border-color:#2563eb;box-shadow:0 0 0 3px rgba(37,99,235,.1)}
    .btn{width:100%;padding:12px;border:none;border-radius:8px;font-family:inherit;font-size:15px;font-weight:600;cursor:pointer;background:#2563eb;color:#fff;transition:background .15s}
    .btn:hover{background:#1d4ed8}
    .msg{padding:12px;border-radius:8px;margin-bottom:18px;font-size:14px}
    .msg-success{background:#f0fdf4;color:#16a34a;border:1px solid #bbf7d0}
    .msg-error{background:#fef2f2;color:#dc2626;border:1px solid #fecaca}
    .hint{font-size:12px;color:#9ca3af;margin-top:4px}
    .success-actions{margin-top:20px;display:flex;flex-direction:column;gap:10px}
    .success-actions a{display:block;text-align:center;padding:10px;border-radius:8px;text-decoration:none;font-weight:600;font-size:14px}
    .link-primary{background:#2563eb;color:#fff}.link-primary:hover{background:#1d4ed8}
    .link-secondary{background:#f3f4f6;color:#374151}.link-secondary:hover{background:#e5e7eb}
    .checklist{margin-top:16px;font-size:13px;color:#4b5563}
    .checklist li{padding:4px 0;list-style:none}
    .checklist li::before{content:'✅ ';margin-right:4px}
  </style>
</head>
<body>
<div class="card">
  <div class="logo"><span>AI</span> for Studying</div>
  <p class="subtitle">Database Installation</p>

  <?php if ($success): ?>
    <div class="msg msg-success"><?= $success ?></div>
    <ul class="checklist">
      <li>Database created: <strong>ai_studying</strong></li>
      <li>Tables: users, study_sets, files, chat_sessions, chat_messages, quiz_questions, quiz_results, activity_log</li>
      <li>Test user: test@aistudying.com / test123</li>
      <li>Config updated: config/database.php</li>
      <li>Uploads directory created</li>
    </ul>
    <div class="success-actions">
      <a href="../index.html" class="link-primary">Go to Homepage</a>
      <a href="../register.html" class="link-secondary">Create Your Account</a>
    </div>
  <?php elseif ($error): ?>
    <div class="msg msg-error"><?= $error ?></div>
  <?php endif; ?>

  <?php if (!$installed): ?>
  <form method="POST">
    <div class="form-group">
      <label class="label">MySQL Host</label>
      <input type="text" name="db_host" value="localhost" class="input">
    </div>
    <div class="form-group">
      <label class="label">MySQL Username</label>
      <input type="text" name="db_user" value="root" class="input">
    </div>
    <div class="form-group">
      <label class="label">MySQL Password</label>
      <input type="password" name="db_pass" value="" class="input">
      <p class="hint">Leave empty for default XAMPP setup</p>
    </div>
    <div class="form-group">
      <label class="label">Database Name</label>
      <input type="text" name="db_name" value="ai_studying" class="input">
    </div>
    <button type="submit" class="btn">🚀 Install Database</button>
  </form>
  <?php endif; ?>
</div>
</body>
</html>
