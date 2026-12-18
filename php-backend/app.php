<?php
declare(strict_types=1);

if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}

$publicDirectory = __DIR__ . DIRECTORY_SEPARATOR . 'public';
$router = $publicDirectory . DIRECTORY_SEPARATOR . 'index.php';
$server = proc_open(
    [PHP_BINARY, '-S', '127.0.0.1:8000', '-t', $publicDirectory, $router],
    [
        0 => ['file', 'php://stdin', 'r'],
        1 => ['file', 'php://stdout', 'w'],
        2 => ['file', 'php://stderr', 'w'],
    ],
    $pipes,
    dirname(__DIR__)
);

if (!is_resource($server)) {
    fwrite(STDERR, "Could not start PHP's built-in web server.\n");
    exit(1);
}

exit(proc_close($server));
