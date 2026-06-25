<?php
// ============================================================
// Duolingo-style Emotionally-Triggered Email Reminder System
// Run via cron job daily (e.g., at 6 PM)
// ============================================================
require_once __DIR__ . '/../config/database.php';

// Prevent direct web access if not CLI (optional, but good for security)
if (php_sapi_name() !== 'cli' && !isset($_GET['trigger'])) {
    die("Access denied");
}

$today = date('Y-m-d');
$yesterday = date('Y-m-d', strtotime('-1 day'));

// Find users who haven't been active today
$stmt = $conn->prepare("SELECT id, name, email, streak, last_active_date FROM users WHERE last_active_date < ? OR last_active_date IS NULL");
$stmt->bind_param("s", $today);
$stmt->execute();
$result = $stmt->get_result();

$sentCount = 0;

// Emotionally-triggering motivational speeches based on different psychological drivers
$motivationalSpeeches = [
    // Future Self (Aspirational)
    "Think about where you want to be a year from now. The person you become then is built by the small choices you make today. Your future self is begging you to spend just 10 minutes on your goals right now. Let's make it happen.",
    
    // Compounding Effect (Logical/Encouraging)
    "Knowledge compounds like interest. Reading one document or taking one quick quiz today might seem small, but doing it consistently changes your life. Don't break the chain. Plant a seed today.",
    
    // FOMO / Reality Check (Slightly aggressive but motivating)
    "Time is going to pass anyway. You can either spend the next 20 minutes scrolling, or you can spend it investing in your brain. Which choice will make you proud when you put your head on the pillow tonight?",
    
    // Empathy / Forgiving (For users who might feel overwhelmed)
    "We know studying is hard. We know life gets in the way. But you don't need to be perfect, you just need to be present. Show up for just 5 minutes. No pressure. Let the AI tutor guide you through just one concept.",
    
    // The "Start Small" Trigger
    "The hardest part is just opening the app. Tell yourself you'll only study for 2 minutes. Once you start, momentum takes over. Prove to yourself that you can take that first step today."
];

while ($user = $result->fetch_assoc()) {
    $email = $user['email'];
    $name = explode(' ', $user['name'])[0];
    $streak = intval($user['streak']);
    $lastActive = $user['last_active_date'];

    if ($streak > 0 && $lastActive === $yesterday) {
        // High urgency: Loss Aversion for streak
        $subject = "🚨 You're about to lose your $streak-day streak, $name!";
        $body = "Hi $name,\n\nYou've worked so hard to build a $streak-day learning streak. It takes discipline to do what you've done, and it would be a shame to start over from zero.\n\n" .
                "It takes less than 3 minutes to keep the flame alive. Log in, take a quick quiz, or read a summary, and secure your progress.\n\n" .
                "We believe in you!\nThe StudyBuddy Team";
    } else {
        // General emotional motivation
        $randomSpeech = $motivationalSpeeches[array_rand($motivationalSpeeches)];
        $subject = "$name, a quick thought for you 💡";
        $body = "Hi $name,\n\n$randomSpeech\n\n" .
                "Your AI Tutor is ready whenever you are. Let's take one step forward today.\n\n" .
                "Keep growing,\nThe StudyBuddy Team";
    }

    $headers = "From: motivation@studying-ai.com\r\n";
    $headers .= "Reply-To: support@studying-ai.com\r\n";
    $headers .= "X-Mailer: PHP/" . phpversion();

    @mail($email, $subject, $body, $headers);
    echo "Sent emotionally-triggered reminder to $email (Streak: $streak)\n";
    $sentCount++;
}

echo "Finished sending $sentCount emotional reminders.\n";
?>
