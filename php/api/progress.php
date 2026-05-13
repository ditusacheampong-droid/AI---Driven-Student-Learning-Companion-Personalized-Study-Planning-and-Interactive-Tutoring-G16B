<?php
// ============================================================
// API: Progress & Dashboard Stats
// ============================================================
require_once '../auth/functions.php';
header('Content-Type: application/json');

if (!isLoggedIn()) {
    echo json_encode(['success' => false, 'message' => 'Unauthorized']); exit();
}

$userId = $_SESSION['user_id'];

// --- Study set count ---
$r = $conn->prepare("SELECT COUNT(*) AS cnt FROM study_sets WHERE user_id=?");
$r->bind_param("i", $userId); $r->execute();
$studySetsCount = $r->get_result()->fetch_assoc()['cnt'];

// --- Files uploaded ---
$r = $conn->prepare("SELECT COUNT(*) AS cnt FROM files WHERE user_id=?");
$r->bind_param("i", $userId); $r->execute();
$filesCount = $r->get_result()->fetch_assoc()['cnt'];

// --- Quizzes taken ---
$r = $conn->prepare("SELECT COUNT(*) AS cnt FROM quiz_results WHERE user_id=?");
$r->bind_param("i", $userId); $r->execute();
$quizCount = $r->get_result()->fetch_assoc()['cnt'];

// --- Average score ---
$r = $conn->prepare("SELECT AVG(score) AS avg_score FROM quiz_results WHERE user_id=?");
$r->bind_param("i", $userId); $r->execute();
$avgScore = round($r->get_result()->fetch_assoc()['avg_score'] ?? 0, 1);

// --- Chat sessions ---
$r = $conn->prepare("SELECT COUNT(*) AS cnt FROM chat_sessions WHERE user_id=?");
$r->bind_param("i", $userId); $r->execute();
$chatCount = $r->get_result()->fetch_assoc()['cnt'];

// --- Recent quiz results ---
$r = $conn->prepare("SELECT qr.*, ss.title AS study_set_title 
    FROM quiz_results qr LEFT JOIN study_sets ss ON ss.id = qr.study_set_id
    WHERE qr.user_id = ? ORDER BY qr.created_at DESC LIMIT 10");
$r->bind_param("i", $userId); $r->execute();
$result = $r->get_result();
$quizHistory = [];
while ($row = $result->fetch_assoc()) { $quizHistory[] = $row; }

// --- Recent activity ---
$r = $conn->prepare("SELECT * FROM activity_log WHERE user_id=? ORDER BY created_at DESC LIMIT 15");
$r->bind_param("i", $userId); $r->execute();
$result = $r->get_result();
$activity = [];
while ($row = $result->fetch_assoc()) { $activity[] = $row; }

// --- Score trend (last 10 quizzes) ---
$r = $conn->prepare("SELECT score, created_at FROM quiz_results WHERE user_id=? ORDER BY created_at DESC LIMIT 10");
$r->bind_param("i", $userId); $r->execute();
$result = $r->get_result();
$scoreTrend = [];
while ($row = $result->fetch_assoc()) { $scoreTrend[] = $row; }
$scoreTrend = array_reverse($scoreTrend);

echo json_encode([
    'success' => true,
    'stats' => [
        'study_sets' => $studySetsCount,
        'files' => $filesCount,
        'quizzes_taken' => $quizCount,
        'avg_score' => $avgScore,
        'chat_sessions' => $chatCount
    ],
    'quiz_history' => $quizHistory,
    'activity' => $activity,
    'score_trend' => $scoreTrend
]);
?>
