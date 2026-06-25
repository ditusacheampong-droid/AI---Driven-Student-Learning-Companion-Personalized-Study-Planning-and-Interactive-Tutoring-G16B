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
$method = $_SERVER['REQUEST_METHOD'];

// ── POST: Save quiz result ────────────────────────────────────────────────────
if ($method === 'POST') {
    verify_csrf_token(); // CSRF protection for all POST requests

    $action = $_GET['action'] ?? '';

    if ($action === 'save_quiz') {
        $body = json_decode(file_get_contents('php://input'), true) ?? [];

        $setId         = intval($body['set_id'] ?? 0);
        $score         = floatval($body['score'] ?? 0);
        $correctCount  = intval($body['correct_count'] ?? 0);
        $totalQ        = intval($body['total_questions'] ?? 0);
        $timeTaken     = intval($body['time_taken'] ?? 0);
        $answersJson   = isset($body['answers']) ? json_encode($body['answers']) : null;

        // Clamp score to valid range
        $score = max(0.0, min(100.0, $score));

        if ($totalQ <= 0) {
            echo json_encode(['success' => false, 'message' => 'Invalid quiz data']);
            exit();
        }

        // Insert quiz result
        $stmt = $conn->prepare(
            "INSERT INTO quiz_results (user_id, study_set_id, score, total_questions, correct_answers, time_taken, answers_json)
             VALUES (?, ?, ?, ?, ?, ?, ?)"
        );
        $studySetId = $setId > 0 ? $setId : null;
        $stmt->bind_param("iidiiis", $userId, $studySetId, $score, $totalQ, $correctCount, $timeTaken, $answersJson);

        if (!$stmt->execute()) {
            echo json_encode(['success' => false, 'message' => 'Failed to save quiz: ' . $conn->error]);
            exit();
        }

        $quizResultId = $conn->insert_id;

        // Log to activity feed
        $scoreRounded = round($score, 1);
        $desc = "Scored {$scoreRounded}% on a quiz ({$correctCount}/{$totalQ} correct)";
        $actStmt = $conn->prepare(
            "INSERT INTO activity_log (user_id, action_type, description, related_id)
             VALUES (?, 'quiz_completed', ?, ?)"
        );
        $actStmt->bind_param("isi", $userId, $desc, $quizResultId);
        $actStmt->execute();

        echo json_encode([
            'success'      => true,
            'quiz_id'      => $quizResultId,
            'score'        => $score,
            'message'      => 'Quiz result saved successfully'
        ]);
        exit();
    }

    // Unknown POST action
    echo json_encode(['success' => false, 'message' => 'Unknown action']);
    exit();
}
// ─────────────────────────────────────────────────────────────────────────────
// GET: Dashboard statistics (read-only — no CSRF needed)
// ─────────────────────────────────────────────────────────────────────────────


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
