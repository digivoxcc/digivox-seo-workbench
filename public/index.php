<?php
declare(strict_types=1);

$port = getenv('DIGIVOX_PORT') ?: '8765';
if (($_SERVER['REMOTE_ADDR'] ?? '') !== '127.0.0.1' ||
    !in_array($_SERVER['HTTP_HOST'] ?? '', ['127.0.0.1:'.$port, 'localhost:'.$port], true)) {
    http_response_code(403);
    exit('Loopback access only.');
}
header("Content-Security-Policy: default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'");
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header('Cache-Control: no-store');

$root = dirname(__DIR__);
$work = $root.'/workspace';
function input_text(array $input, string $key): string {
    return is_string($input[$key] ?? null) ? $input[$key] : '';
}
function h($value): string {
    return htmlspecialchars((string)$value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}
function js(string $path): array {
    $value = is_file($path) ? json_decode((string)@file_get_contents($path), true) : [];
    return is_array($value) ? $value : [];
}
function files(string $pattern): array {
    return glob($pattern) ?: [];
}
function atomic(string $path, array $value): void {
    $temporary = $path.'.'.bin2hex(random_bytes(6)).'.tmp';
    try {
        $json = json_encode($value, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE);
        if (file_put_contents($temporary, $json, LOCK_EX) !== strlen($json) || !rename($temporary, $path)) {
            throw new RuntimeException(tr('Could not queue the job.', 'Не удалось добавить задание.'));
        }
    } finally {
        if (is_file($temporary)) unlink($temporary);
    }
}
function field(string $name, string $value = ''): string {
    return '<input type="hidden" name="'.h($name).'" value="'.h($value).'">';
}
function redirect(string $location): never {
    session_write_close();
    header('Location: '.$location, true, 303);
    header('Content-Length: 0');
    exit;
}
function tr(string $en, string $ru): string {
    return ($_SESSION['language'] ?? 'en') === 'en' ? $en : $ru;
}
function brief_field(): string {
    return '<details><summary>'.tr('Optional brief', 'Дополнительный бриф').'</summary><label>'.
        tr('Language, audience and requirements', 'Язык, аудитория и требования').
        '<br><textarea name="brief" rows="4" maxlength="8000"></textarea></label></details>';
}
function posted_brief(): string {
    $brief = input_text($_POST, 'brief');
    if (strlen($brief) > 32000 || str_contains($brief, "\0") || preg_match('/\A.{0,8000}\z/us', $brief) !== 1) {
        throw new RuntimeException(tr('Use up to 8,000 UTF-8 characters in the brief.', 'Бриф ограничен 8000 символами.'));
    }
    return $brief;
}

$heartbeat = js($work.'/heartbeat.json');
$online = abs(time() - ($heartbeat['time'] ?? 0)) < 10;
if (isset($_GET['health'])) {
    header('Content-Type: application/json');
    if (!$online) http_response_code(503);
    echo json_encode(['instance' => $online ? $heartbeat['instance'] : null]);
    exit;
}
$method = $_SERVER['REQUEST_METHOD'];
if (!in_array($method, ['GET', 'POST'], true)) {
    header('Allow: GET, POST');
    http_response_code(405);
    exit;
}
$sessions = $work.'/sessions';
if (!is_dir($sessions) && !@mkdir($sessions, 0700, true) && !is_dir($sessions)) {
    http_response_code(500);
    exit('Could not prepare session storage.');
}
session_save_path($sessions);
session_name('DIGIVOX'.$port);
session_set_cookie_params(['httponly' => true, 'samesite' => 'Strict']);
session_start();
$_SESSION['csrf'] ??= bin2hex(random_bytes(32));

define('DIGIVOX_PANEL', true);
require __DIR__.'/projects.php';
require __DIR__.'/help.php';

$lang = input_text($_GET, 'lang');
if ($method === 'GET' && in_array($lang, ['en', 'ru'], true)) $_SESSION['language'] = $lang;
$project = input_text($_GET, 'project');
$projectQuery = preg_match('/\A[a-f0-9]{32}\z/', $project) ? '&project='.$project : '';
if ($method === 'POST') {
    if (!hash_equals($_SESSION['csrf'], input_text($_POST, 'csrf'))) {
        http_response_code(403);
        exit('Reload the project and resubmit the form.');
    }
    $action = input_text($_POST, 'action');
    if (!in_array($action, ['project_create', 'project_import', 'project_source', 'project_enrich', 'project_build'], true)) {
        http_response_code(400);
        exit('Unknown operation.');
    }
    try {
        project_action($work, $action);
    } catch (RuntimeException | JsonException $failure) {
        $_SESSION['flash'] = $failure instanceof JsonException ? 'The form must use UTF-8 text.' : $failure->getMessage();
        redirect('/?page=projects'.$projectQuery);
    }
}
if (isset($_GET['project_sample'])) {
    $samples = [
        'pages' => 'url;title;text;topic;query;clicks;impressions', 'gsc' => 'url;query;clicks;impressions',
        'ga4' => 'url;sessions', 'metrika' => 'url;visits', 'wordstat' => 'seed;phrase;count;kind;region;retrieved_at',
    ];
    $source = input_text($_GET, 'project_sample');
    if (!isset($samples[$source])) {
        http_response_code(404);
        exit;
    }
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="digivox-'.$source.'-template.csv"');
    echo "\xEF\xBB\xBF".$samples[$source]."\r\n";
    exit;
}
if (isset($_GET['project_file'])) {
    if (!preg_match('~\A([a-f0-9]{32})/([a-f0-9]{32})\z~', input_text($_GET, 'project_file'), $match)) {
        http_response_code(404);
        exit;
    }
    $path = $work.'/projects/'.$match[1].'/exports/'.$match[2].'.zip';
    $stream = is_file($path) ? @fopen($path, 'rb') : false;
    if ($stream === false) {
        http_response_code(404);
        exit;
    }
    session_write_close();
    header('Content-Type: application/zip');
    header('Content-Disposition: attachment; filename="Digivox-'.$match[2].'.zip"');
    header('Content-Length: '.fstat($stream)['size']);
    fpassthru($stream);
    fclose($stream);
    exit;
}
$help = input_text($_GET, 'page') === 'help';
$jobRows = [];
if (!$help) {
    foreach (files($work.'/jobs/*.json') as $path) {
        $job = js($path);
        if (isset($job['id'], $job['action'], $job['project'], $job['status'], $job['created'])) $jobRows[] = $job;
    }
    usort($jobRows, fn($a, $b) => $b['created'] <=> $a['created']);
}
$flash = $_SESSION['flash'] ?? '';
unset($_SESSION['flash']);
session_write_close();
$currentPage = $help ? '/?page=help' : '/?page=projects'.$projectQuery;
$version = trim((string)file_get_contents($root.'/VERSION'));
ob_start();
?><!doctype html>
<html lang="<?=tr('en', 'ru')?>">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Digivox SEO Workbench</title><link rel="stylesheet" href="/style.css"></head>
<body><header>
<a href="/" class="brand">Digivox <span>SEO Workbench</span></a>
<nav class="head-status" aria-label="<?=tr('Main navigation', 'Главное меню')?>">
<?= $online ? tr('Worker online', 'Обработчик запущен') : tr('Worker offline', 'Обработчик не отвечает') ?> ·
<a href="/"><?=tr('Projects', 'Проекты')?></a> · <a href="/?page=help"><?=tr('Help', 'Справка')?></a> ·
<a href="<?=h($currentPage)?>"><?=tr('Refresh', 'Обновить')?></a> ·
<a href="<?=h($currentPage.'&lang=en')?>" lang="en" aria-label="English">EN</a> ·
<a href="<?=h($currentPage.'&lang=ru')?>" lang="ru" aria-label="Русский">RU</a>
</nav></header>
<main>
<?php if ($flash):?><div class="notice" role="status"><?=h($flash)?></div><?php endif;?>
<?php if ($help) render_help(); else render_projects($work, $jobRows); ?>
</main><footer>Digivox SEO Workbench <?=h($version)?></footer></body></html>
<?php
$output = ob_get_clean();
header('Content-Length: '.strlen($output));
echo $output;
