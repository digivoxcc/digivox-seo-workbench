<?php
if (!defined('DIGIVOX_PANEL')) { http_response_code(404); exit; }

function project_action(string $work, string $action): void {
    $id=bin2hex(random_bytes(16));
    $project=input_text($_POST, 'project');
    $job=['id'=>$id,'action'=>$action,'packet'=>'','status'=>'queued','created'=>microtime(true),'language'=>tr('en','ru')];
    if($action==='project_create'){
        $project=$job['project']=$id;
        $job['host']=trim(input_text($_POST, 'host'));
        $job['title']=trim(input_text($_POST, 'title'));
    }else{
        if(!preg_match('/^[a-f0-9]{32}$/D',$project)||!is_file($work.'/projects/'.$project.'/project.json'))
            throw new RuntimeException(tr('Choose an existing project.','Выберите существующий проект.'));
        $job['project']=$project;
        $job['revision']=input_text($_POST, 'revision');
        $job['gsc_revision']=input_text($_POST, 'gsc_revision');
        $job['bundle']=input_text($_POST, 'bundle');
        if($action==='project_build')$job['brief']=posted_brief();
        $job['period']=trim(input_text($_POST, 'period'));
    }
    if($action==='project_source'){
        $job['source']=$_POST['source']??'';
        if(!in_array($job['source'],['gsc','ga4','metrika'],true))
            throw new RuntimeException(tr('Choose an analytics source.','Выберите источник аналитики.'));
    }
    $saved=null;
    if(in_array($action,['project_import','project_source','project_enrich'],true)){
        $upload=$_FILES['upload']??null;
        if(!$upload||$upload['error']!==UPLOAD_ERR_OK||$upload['size']>20*1024*1024||
            strtolower(pathinfo($upload['name'],PATHINFO_EXTENSION))!=='csv')
            throw new RuntimeException(tr('Upload a CSV file up to 20 MiB.','Загрузите CSV размером до 20 МиБ.'));
        $saved=$work.'/uploads/'.$id.'.csv';
        if(!move_uploaded_file($upload['tmp_name'],$saved))
            throw new RuntimeException(tr('Could not save the CSV.','Не удалось сохранить CSV.'));
    }
    try {
        atomic($work.'/jobs/'.$id.'.json',$job);
    } catch (RuntimeException | JsonException $failure) {
        if($saved!==null && is_file($saved)) unlink($saved);
        throw $failure;
    }
    $_SESSION['flash']=tr('Job queued. Refresh this page when it finishes.','Задание добавлено в очередь. После завершения обновите страницу.');
    redirect('/?page=projects&project='.$project);
}

function project_fields(string $action, string $pid='', array $snapshot=[]): string {
    return field('csrf',$_SESSION['csrf']).field('action',$action).field('project',$pid).
        field('revision',$snapshot['revision']??'').field('gsc_revision',$snapshot['gsc']['revision']??'');
}

function project_upload(string $action, string $pid, array $snapshot, string $label, string $source=''): void {
    ?>
    <form method="post" enctype="multipart/form-data" class="upload">
      <?=project_fields($action,$pid,$snapshot).field('source',$source)?>
      <?php if($action!=='project_enrich'):?>
        <label><?=tr('Observation period','Период наблюдения')?> <input name="period" maxlength="80" placeholder="2026-10-01 — 2026-12-31"></label>
      <?php endif;?>
      <input type="file" name="upload" accept=".csv,text/csv" required aria-label="<?=h($label)?>"><button><?=h($label)?></button>
    </form>
    <?php
}

function render_projects(string $work, array $jobs): void {
    $pid=input_text($_GET, 'project');
    $projectList=[];
    foreach(files($work.'/projects/*/project.json') as $path){
        $id=basename(dirname($path));
        if(preg_match('/^[a-f0-9]{32}$/D',$id)) $projectList[$id]=js($path);
    }
    $project=$projectList[$pid]??null;
    $directory=$project ? $work.'/projects/'.$pid : '';
    $current=$project ? js($directory.'/current.json') : [];
    ?>
    <section><h1><?=tr('Site projects','Проекты сайтов')?></h1>
    <?php if($projectList):?>
    <form method="get" class="filters"><?=field('page','projects')?>
      <label><?=tr('Site','Сайт')?> <select name="project" required><option value=""><?=tr('Choose a project','Выберите проект')?></option>
      <?php foreach($projectList as $id=>$item):?>
        <option value="<?=h($id)?>" <?=$pid===$id?'selected':''?>><?=h($item['title'].' · '.$item['host'])?></option>
      <?php endforeach;?>
      </select></label><button><?=tr('Open project','Открыть проект')?></button>
    </form>
    <?php endif;?>
    <details <?=$project?'':'open'?>><summary><?=tr('Add a site','Добавить сайт')?></summary>
      <form method="post" class="filters"><?=project_fields('project_create')?>
        <label><?=tr('Domain','Домен')?> <input name="host" required placeholder="example.com" maxlength="253"></label>
        <label><?=tr('Name','Название')?> <input name="title" maxlength="100"></label>
        <button><?=tr('Create project','Создать проект')?></button>
      </form>
    </details></section>
    <?php if($project):?>
    <section><h2><?=h($project['title'])?> · <?=h($project['host'])?></h2>
      <p><a href="/?project_sample=pages"><?=tr('Download pages template','Скачать шаблон страниц')?></a> · <?=tr('Required: url. Optional: title, text, topic, query, clicks, impressions. Use topic to set a manual group.','Обязательно: url. Дополнительно: title, text, topic, query, clicks, impressions. Topic задаёт ручную группу.')?></p>
      <?php project_upload('project_import',$pid,[],tr('Import and group pages','Импортировать и сгруппировать'));?>
      <?php if($current):
        $revisionDir=$directory.'/revisions/'.$current['revision'];
        $marker=js($revisionDir.'/wordstat.json');
        $wordstatCurrent=$marker&&($marker['gsc_revision']??'')===($current['gsc']['revision']??'');
      ?>
      <p><?=h($current['pages'])?> <?=tr('pages','страниц')?> · <?=h($current['queries'])?> <?=tr('query rows','строк запросов')?> · <?=count($current['packages'])?> <?=tr('packages','пакетов')?></p>
      <h3><?=tr('Analytics sources','Источники аналитики')?></h3>
      <?php foreach([
        'gsc'=>['Google Search Console','url, query, clicks, impressions',$current['gsc']??[]],
        'ga4'=>['Google Analytics 4','url, sessions',js($revisionDir.'/ga4.json')],
        'metrika'=>['Yandex Metrica','url, visits',js($revisionDir.'/metrika.json')],
      ] as $source=>[$name,$columns,$report]):?>
      <details><summary><?=h($name)?> · <?= $report?h($report['rows']).' '.tr('rows','строк'):
        ($source==='gsc'&&$current['queries']?tr('from pages CSV','из CSV страниц'):tr('not imported','нет выгрузки'))?></summary>
        <?php if($report):?><p><?=h($report['period']??tr('Period not specified','Период не указан'))?> · <?=h($report['imported_at'])?></p><?php endif;?>
        <p><a href="/?project_sample=<?=h($source)?>"><?=tr('Download CSV template','Скачать шаблон CSV')?></a> · <code><?=h($columns)?></code></p>
        <?php if($source==='gsc'):?><p><?=tr('A new GSC report may change suggested packages and Wordstat seeds.','Новая выгрузка GSC может изменить предлагаемые пакеты и исходные фразы Wordstat.')?></p><?php endif;?>
        <?php project_upload('project_source',$pid,$current,tr('Import CSV','Импортировать CSV'),$source);?>
      </details>
      <?php endforeach;?>
      <details><summary>Yandex Wordstat · <?= $wordstatCurrent?h($marker['rows']).' '.tr('rows','строк'):
        ($marker?tr('refresh for the current GSC snapshot','обновите для текущей выгрузки GSC'):tr('not imported','нет выгрузки'))?></summary>
        <p><a href="/?project_sample=wordstat"><?=tr('Download CSV template','Скачать шаблон CSV')?></a> · <code>seed, phrase, count</code>. <?=tr('Use seeds from wordstat_seeds.csv inside a project ZIP.','Возьмите исходные фразы из wordstat_seeds.csv внутри ZIP проекта.')?></p>
        <?php project_upload('project_enrich',$pid,$current,tr('Import Wordstat CSV','Импортировать CSV Wordstat'));?>
      </details>
      <?php
        $pagesOfPackages=max(1,(int)ceil(count($current['packages'])/20));
        $batch=min($pagesOfPackages,max(1,(int)input_text($_GET,'batch')));
        $packageUrl='/?page=projects&project='.$pid.'&batch=';
      ?>
      <h3><?=tr('Editorial packages','Редакционные пакеты')?></h3>
      <?php if($pagesOfPackages>1):?><nav aria-label="<?=tr('Package pages','Страницы пакетов')?>">
        <?php if($batch>1):?><a href="<?=h($packageUrl.($batch-1))?>"><?=tr('Previous','Предыдущая')?></a> · <?php endif;?>
        <?=h($batch)?> / <?=h($pagesOfPackages)?>
        <?php if($batch<$pagesOfPackages):?> · <a href="<?=h($packageUrl.($batch+1))?>"><?=tr('Next','Следующая')?></a><?php endif;?>
      </nav><?php endif;?>
      <table><thead><tr><th><?=tr('Topic','Тема')?></th><th><?=tr('Grouping signal','Основание')?></th><th><?=tr('Pages','Страницы')?></th><th><?=tr('AI assignment','Задание для ИИ')?></th></tr></thead><tbody>
      <?php $basis=[
        'query'=>tr('Shared query','Общий запрос'),'section'=>tr('Site section','Раздел сайта'),
        'word'=>tr('Shared terms','Общие слова'),'topic'=>tr('Topic from CSV','Тема из CSV'),'review'=>tr('Review manually','Проверить вручную'),
      ];
      foreach(array_slice($current['packages'],($batch-1)*20,20) as $bundle):?>
        <tr><td><?=h($bundle['id'].' · '.$bundle['title'])?></td>
          <td><?=h($basis[$bundle['basis']]??$basis['review'])?></td>
          <td><details><summary><?=count($bundle['urls'])?> URL</summary><?php foreach($bundle['urls'] as $url):?><small><?=h($url)?></small><?php endforeach;?></details></td>
          <td><form method="post"><?=project_fields('project_build',$pid,$current).field('bundle',$bundle['id']).brief_field()?><button><?=tr('Build ZIP','Собрать ZIP')?></button></form></td></tr>
      <?php endforeach;?></tbody></table>
      <?php endif;?>
    </section>
    <?php endif;?>
    <section id="jobs"><h2><?=tr('Project jobs','Задания проектов')?></h2>
    <?php $labels=[
      'project_create'=>tr('Create project','Создание проекта'),'project_import'=>tr('Import pages','Импорт страниц'),
      'project_source'=>tr('Import analytics','Импорт аналитики'),'project_enrich'=>tr('Import Wordstat','Импорт Wordstat'),
      'project_build'=>tr('Build ZIP','Сборка ZIP'),
    ]; $statuses=[
      'queued'=>tr('queued','в очереди'),'running'=>tr('running','выполняется'),'done'=>tr('done','готово'),
      'failed'=>tr('failed','ошибка'),'interrupted'=>tr('interrupted','прервано'),'cancelled'=>tr('cancelled','отменено'),
    ];
    $recent=array_slice(array_values(array_filter($jobs,fn($j)=>isset($labels[$j['action']])&&(!$project||($j['project']??'')===$pid))),0,30);
    if(!$recent):?><p><?=tr('No project jobs yet.','Заданий пока нет.')?></p><?php endif;?>
    <?php foreach($recent as $job):?>
    <p><?=h(($projectList[$job['project']]['title']??tr('New site','Новый сайт')).' · '.$labels[$job['action']].' · '.($statuses[$job['status']]??$job['status']))?>
      <?php if(isset($job['error'])):?> · <?=h($job['error'])?><?php endif;?>
      <?php if($job['status']==='done'&&$job['action']==='project_build'):?>
        · <a href="/?project_file=<?=h($job['project'].'/'.$job['id'])?>"><?=tr('Download ZIP','Скачать ZIP')?> <?=h($job['bundle'])?></a>
      <?php endif;?>
    </p>
    <?php endforeach;?>
    </section>
    <?php
}
