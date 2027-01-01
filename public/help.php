<?php
if (!defined('DIGIVOX_PANEL')) { http_response_code(404); exit; }

function render_help(): void {
?>
<section id="help">
    <h1><?=tr('Digivox SEO Workbench help','Справка Digivox SEO Workbench')?></h1>
    <h2><?=tr('Add a site and build a package','Добавьте сайт и соберите пакет')?></h2>
    <ol>
      <li><?=tr('In Projects, enter a domain and create a project. Download the pages template and list the site’s absolute URLs.','В «Проектах» укажите домен и создайте проект. Скачайте шаблон страниц и добавьте абсолютные URL сайта.')?></li>
      <li><?=tr('Add page titles, text and optional topics. Import the file and review the groups. An explicit topic groups pages before automatic signals are considered.','Добавьте заголовки, тексты и при необходимости темы. Импортируйте файл и проверьте группы. Явная тема имеет приоритет над автоматической группировкой.')?></li>
      <li><?=tr('Add optional reports. GSC can change suggested groups and update Wordstat seeds. GA4 and Metrica reports provide traffic context for each package.','При необходимости загрузите аналитику. GSC может изменить предлагаемые группы и обновить исходные фразы Wordstat. GA4 и Метрика дополняют пакет данными о трафике.')?></li>
      <li><?=tr('Build the ZIP and open it when the job finishes. In your AI tool, ask it to follow RUN_CHATGPT.md and USER_BRIEF.md. If it cannot open ZIP files, attach the extracted inputs.','Соберите ZIP и скачайте после завершения задания. Попросите ИИ выполнить RUN_CHATGPT.md и учесть USER_BRIEF.md. Если ИИ не открывает ZIP, передайте файлы отдельно.')?></li>
    </ol>

    <details open><summary><?=tr('CSV reports and matching','Отчёты CSV и сопоставление')?></summary>
      <p><?=tr('Use UTF-8 CSV and the templates on the project page. Match absolute landing-page URLs exactly. Use one date range per report and record it when you import the file.','Используйте CSV в UTF-8 и шаблоны на странице проекта. Абсолютные URL страниц входа должны совпадать. Используйте один период на отчёт и указывайте его при импорте.')?></p>
      <ul>
        <li><b>Google Search Console</b> · <code>url, query, clicks, impressions</code>. <?=tr('Prepare one row per page and query. Up to ten visible queries per URL become Wordstat seeds.','Подготовьте одну строку на пару страница и запрос. До десяти видимых запросов на URL становятся исходными фразами Wordstat.')?></li>
        <li><b>Google Analytics 4</b> · <code>url, sessions</code>. <?=tr('Prepare one row per landing page.','Подготовьте одну строку на страницу входа.')?></li>
        <li><b>Yandex Metrica</b> · <code>url, visits</code>. <?=tr('Prepare one row per landing page. GA4 sessions and Metrica visits stay in separate reports.','Подготовьте одну строку на страницу входа. Сессии GA4 и визиты Метрики хранятся в отдельных отчётах.')?></li>
        <li><b>Yandex Wordstat</b> · <code>seed, phrase, count</code>. <?=tr('Use seeds from the ZIP’s wordstat_seeds.csv. Optional columns include kind, region and retrieved_at. Refresh the Wordstat import after changing GSC.','Возьмите исходные фразы из wordstat_seeds.csv. Необязательные поля: kind, region, retrieved_at. После изменения GSC обновите импорт Wordstat.')?></li>
      </ul>
      <p><?=tr('New projects use local CSV imports. A missing row indicates missing coverage. A reported zero remains zero.','Новые проекты используют локальный импорт CSV. Отсутствие строки означает отсутствие наблюдения. Явный ноль сохраняется.')?></p>
    </details>

    <details><summary><?=tr('What to ask the AI for','Как задать требования к редактуре')?></summary>
      <p><?=tr('README_PACKAGE.md describes the inputs and expected output. Use the optional brief to set the language, audience, tone and constraints. The result is a draft for an editor.','README_PACKAGE.md описывает состав архива и формат результата. В дополнительном брифе укажите язык, аудиторию, тон и ограничения. Результат — черновик для редактора.')?></p>
      <pre><?=tr('Write in English for small business owners. Answer the main question first.
Preserve verified details and flag claims that require an editor’s check.','Пишите по-русски для владельцев малого бизнеса. Сначала ответьте на главный вопрос.
Сохраните проверенные детали и отметьте утверждения, которые должен сверить редактор.')?></pre>
    </details>
</section>
<?php
}
