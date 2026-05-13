<?php
// ============================================================
// SYSTEM DIAGNOSTICS - REORGANIZED STRUCTURE
// ============================================================

error_reporting(E_ALL);
ini_set('display_errors', 1);

echo "<h1>StudyBuddy Diagnostics</h1>";
echo "<p>Checking system health for the project...</p>";

// 1. Check folder structure
echo "<h3>1. Directory Structure</h3>";
$folders = ['css', 'js', 'php', 'php/auth', 'php/api', 'php/config', 'php/setup', 'assets', 'uploads'];
foreach ($folders as $f) {
    echo "Folder '$f': " . (is_dir(__DIR__ . '/' . $f) ? "✅ OK" : "❌ MISSING") . "<br>";
}

// 2. Check Database Connection
echo "<h3>2. Database Connection</h3>";
$db_file = __DIR__ . '/php/config/database.php';
if (file_exists($db_file)) {
    echo "File 'php/config/database.php': Found ✅<br>";
    include $db_file;
    if (isset($conn) && $conn->query('SELECT 1')) {
        echo "Database connection: Successful ✅<br>";
        
        $res = $conn->query("SELECT COUNT(*) as cnt FROM users");
        if ($res) {
            echo "Users table: Found (" . $res->fetch_assoc()['cnt'] . " users) ✅<br>";
        } else {
            echo "Users table: ❌ FAILED (" . $conn->error . ")<br>";
        }
    } else {
        echo "Database connection: ❌ FAILED<br>";
    }
} else {
    echo "File 'php/config/database.php': ❌ NOT FOUND<br>";
}

// 3. System Components
echo "<h3>3. System Components</h3>";
echo "Core PHP Auth: " . (file_exists(__DIR__ . '/php/auth/functions.php') ? "✅ OK" : "❌ MISSING") . "<br>";
echo "API Route - Files: " . (file_exists(__DIR__ . '/php/api/files.php') ? "✅ OK" : "❌ MISSING") . "<br>";
echo "API Route - Study Sets: " . (file_exists(__DIR__ . '/php/api/study-sets.php') ? "✅ OK" : "❌ MISSING") . "<br>";

// 4. Session Test
echo "<h3>4. Session Test</h3>";
session_start();
$_SESSION['diag_test'] = time();
echo "Session started: ✅<br>";
echo "Session value: " . $_SESSION['diag_test'] . " (Refresh to update)<br>";

echo "<h3>5. Quick Links</h3>";
echo "<ul>";
echo "<li><a href='index.html'>Go to Landing Page</a></li>";
echo "<li><a href='login.html'>Go to Login</a></li>";
echo "<li><a href='php/setup/install.php'>Re-run DB Setup</a></li>";
echo "</ul>";
?>
