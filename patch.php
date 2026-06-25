<?php
require 'php/config/database.php';
$conn->query('ALTER TABLE users ADD COLUMN last_active_date DATE DEFAULT NULL');
echo "Done! " . $conn->error;
?>
