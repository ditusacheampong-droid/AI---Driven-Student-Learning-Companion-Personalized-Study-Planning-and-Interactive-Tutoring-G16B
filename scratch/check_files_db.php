<?php
require_once 'php/config/database.php';
$res = $conn->query("SELECT id, original_name, file_type, LENGTH(extracted_text) as text_len, SUBSTRING(extracted_text, 1, 100) as snippet FROM files");
while($row = $res->fetch_assoc()) {
    print_r($row);
}
?>
