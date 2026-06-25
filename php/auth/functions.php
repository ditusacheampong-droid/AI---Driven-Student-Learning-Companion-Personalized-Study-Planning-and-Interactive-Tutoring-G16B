<?php
// ============================================================
// Core Auth Functions
// ============================================================

// Harden session before starting it
ini_set('session.cookie_httponly', 1);   // JS cannot access the cookie
ini_set('session.cookie_samesite', 'Strict'); // No cross-site sends
ini_set('session.use_strict_mode', 1);   // Reject unknown session IDs
ini_set('session.gc_maxlifetime', 86400); // 24-hour session lifetime

// Only set Secure flag when serving over HTTPS (safe for local dev too)
if (isset($_SERVER['HTTPS']) && $_SERVER['HTTPS'] === 'on') {
    ini_set('session.cookie_secure', 1);
}

session_start();
require_once '../config/database.php';
require_once '../config/csrf.php';


// Helper functions
function sanitizeInput($data) {
    $data = trim($data);
    $data = stripslashes($data);
    $data = htmlspecialchars($data);
    return $data;
}

function validateEmail($email) {
    return filter_var($email, FILTER_VALIDATE_EMAIL);
}

function hashPassword($password) {
    return password_hash($password, PASSWORD_DEFAULT);
}

function verifyPassword($password, $hash) {
    return password_verify($password, $hash);
}

function isLoggedIn() {
    return isset($_SESSION['user_id']);
}

function requireLogin() {
    if (!isLoggedIn()) {
        header("Location: ../../login.html");
        exit();
    }
}

function getUserById($userId) {
    global $conn;
    // Fallback to avoid crashes if last_active_date hasn't been added to the database yet
    $stmt = $conn->prepare("SELECT id, name, email, xp, level, streak, last_active_date, created_at FROM users WHERE id = ?");
    if (!$stmt) {
        $stmt = $conn->prepare("SELECT id, name, email, xp, level, streak, created_at FROM users WHERE id = ?");
    }
    $stmt->bind_param("i", $userId);
    $stmt->execute();
    $result = $stmt->get_result();
    return $result->fetch_assoc();
}

function updateUserStreak($userId) {
    global $conn;
    $stmt = $conn->prepare("SELECT streak, last_active_date FROM users WHERE id = ?");
    if (!$stmt) {
        // Column probably doesn't exist yet, gracefully exit
        return;
    }
    $stmt->bind_param("i", $userId);
    $stmt->execute();
    $row = $stmt->get_result()->fetch_assoc();

    if (!$row) return;

    $today = date('Y-m-d');
    $lastActive = $row['last_active_date'];

    if ($lastActive === $today) {
        // Already active today
        return;
    }

    $yesterday = date('Y-m-d', strtotime('-1 day'));
    
    if ($lastActive === $yesterday) {
        // Streak continues
        $newStreak = intval($row['streak']) + 1;
    } else {
        // Streak broken
        $newStreak = 1;
    }

    // Update streak and last_active_date
    $updateStmt = $conn->prepare("UPDATE users SET streak = ?, last_active_date = ? WHERE id = ?");
    if ($updateStmt) {
        $updateStmt->bind_param("isi", $newStreak, $today, $userId);
        $updateStmt->execute();
    }
}

function createUser($name, $email, $password) {
    global $conn;
    
    // Check if email already exists
    $stmt = $conn->prepare("SELECT id FROM users WHERE email = ?");
    $stmt->bind_param("s", $email);
    $stmt->execute();
    $result = $stmt->get_result();
    
    if ($result->num_rows > 0) {
        return ['success' => false, 'message' => 'Email already exists'];
    }
    
    // Create new user with default gamification stats
    $hashedPassword = hashPassword($password);
    $stmt = $conn->prepare("INSERT INTO users (name, email, password, xp, level, streak) VALUES (?, ?, ?, 0, 1, 0)");
    $stmt->bind_param("sss", $name, $email, $hashedPassword);
    
    if ($stmt->execute()) {
        return ['success' => true, 'user_id' => $conn->insert_id];
    } else {
        return ['success' => false, 'message' => 'Registration failed'];
    }
}

function authenticateUser($email, $password) {
    global $conn;
    
    $stmt = $conn->prepare("SELECT id, name, email, password, xp, level, streak FROM users WHERE email = ?");
    $stmt->bind_param("s", $email);
    $stmt->execute();
    $result = $stmt->get_result();
    
    if ($result->num_rows === 1) {
        $user = $result->fetch_assoc();
        if (verifyPassword($password, $user['password'])) {
            // Set session
            $_SESSION['user_id'] = $user['id'];
            $_SESSION['user_name'] = $user['name'];
            $_SESSION['user_email'] = $user['email'];
            
            // Update streak
            updateUserStreak($user['id']);

            // Remove password from user data
            unset($user['password']);
            return ['success' => true, 'user' => $user];
        }
    }
    
    return ['success' => false, 'message' => 'Invalid email or password'];
}

function logout() {
    session_destroy();
    header("Location: ../../login.html");
    exit();
}
?>
