<?php
require_once __DIR__ . '/../php/config/database.php';

$queries = [
    "ALTER TABLE users ADD COLUMN xp INT DEFAULT 0 AFTER avatar_url",
    "ALTER TABLE users ADD COLUMN level INT DEFAULT 1 AFTER xp",
    "ALTER TABLE users ADD COLUMN streak INT DEFAULT 0 AFTER level"
];

foreach ($queries as $sql) {
    if ($conn->query($sql)) {
        echo "Successfully executed: $sql\n";
    } else {
        echo "Error executing $sql: " . $conn->error . "\n";
    }
}
?>
