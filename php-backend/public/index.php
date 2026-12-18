<?php
declare(strict_types=1);

$backendRoot = dirname(__DIR__);
$projectRoot = dirname($backendRoot);
$schemaPath = $backendRoot . DIRECTORY_SEPARATOR . 'feature_schema.json';
$schema = json_decode((string) file_get_contents($schemaPath), true);

function respond(int $status, array $body): void
{
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($body, JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE);
    exit;
}

if (!is_array($schema) || $schema === [] || array_keys($schema) !== range(0, count($schema) - 1)) {
    respond(500, ['error' => 'Feature schema is missing or invalid']);
}

$features = array_column($schema, 'name');
$mode = 'real';

$modelPath = $backendRoot . DIRECTORY_SEPARATOR . 'models' . DIRECTORY_SEPARATOR . 'full_pipeline.pkl';
$configPath = $backendRoot . DIRECTORY_SEPARATOR . 'models' . DIRECTORY_SEPARATOR . 'model_config.json';
$pythonOverride = getenv('PYTHON_BIN');
if ($pythonOverride !== false && $pythonOverride !== '') {
    $pythonPath = $pythonOverride;
} elseif (PHP_OS_FAMILY === 'Windows') {
    $pythonPath = $projectRoot . DIRECTORY_SEPARATOR . '.venv' . DIRECTORY_SEPARATOR . 'Scripts' . DIRECTORY_SEPARATOR . 'python.exe';
} else {
    $pythonPath = $projectRoot . DIRECTORY_SEPARATOR . '.venv' . DIRECTORY_SEPARATOR . 'bin' . DIRECTORY_SEPARATOR . 'python';
}
$pythonReady = is_file($pythonPath) && is_executable($pythonPath);
$modelReady = is_file($modelPath) && is_file($configPath) && $pythonReady;

$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);
$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';

if ($path === '/health' && $method === 'GET') {
    $ready = $modelReady;
    respond($ready ? 200 : 503, [
        'status' => $ready ? 'ok' : 'model_unavailable',
        'mode' => $mode,
        'features' => count($features),
        'model_ready' => $mode === 'real' && $modelReady,
    ]);
}

if ($path === '/schema' && $method === 'GET') {
    respond(200, ['features' => $schema, 'mode' => $mode]);
}

if ($path === '/predict' && $method === 'POST') {
    $decoded = json_decode((string) file_get_contents('php://input'));
    if (!is_object($decoded)) {
        respond(400, ['error' => 'Expected JSON object']);
    }

    $body = (array) $decoded;
    $missing = array_values(array_diff($features, array_keys($body)));
    $extra = array_values(array_diff(array_keys($body), $features));
    if ($missing || $extra) {
        respond(400, ['error' => 'Input schema mismatch', 'missing' => $missing, 'extra' => $extra]);
    }

    foreach ($schema as $feature) {
        $name = $feature['name'];
        $value = $body[$name];
        if ($value === null || $value === '') {
            respond(400, ['error' => 'Required input: ' . $name]);
        }
        if ($feature['kind'] === 'number') {
            if ((!is_int($value) && !is_float($value) && !is_string($value)) || !is_numeric($value) || !is_finite((float) $value)) {
                respond(400, ['error' => 'Invalid numeric value: ' . $name]);
            }
        }
    }

    if (!$modelReady) {
        respond(503, [
            'error' => 'Model unavailable; check the copied model files and configured Python environment',
            'mode' => 'real',
        ]);
    }

    $process = proc_open(
        [$pythonPath, $backendRoot . DIRECTORY_SEPARATOR . 'inference.py'],
        [
            0 => ['pipe', 'r'],
            1 => ['pipe', 'w'],
            2 => ['file', 'php://stderr', 'w'],
        ],
        $pipes,
        $projectRoot
    );
    if (!is_resource($process)) {
        respond(503, ['error' => 'Unable to start the Python model runner', 'mode' => 'real']);
    }

    fwrite($pipes[0], json_encode($body, JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE));
    fclose($pipes[0]);
    $output = stream_get_contents($pipes[1]);
    fclose($pipes[1]);
    $exitCode = proc_close($process);
    $result = json_decode((string) $output, true);

    if ($exitCode === 0 && is_array($result)) {
        respond(200, $result);
    }
    if ($exitCode === 3 && is_array($result)) {
        respond(400, $result);
    }
    if ($exitCode === 2) {
        respond(503, ['error' => 'Model unavailable; check Python dependencies and model files', 'mode' => 'real']);
    }
    respond(500, ['error' => 'Model inference failed; verify the saved feature schema and preprocessing', 'mode' => 'real']);
}

if (in_array($path, ['/health', '/schema', '/predict'], true)) {
    header('Allow: ' . ($path === '/predict' ? 'POST' : 'GET'));
    respond(405, ['error' => 'Method not allowed']);
}

respond(404, ['error' => 'Endpoint not found']);
