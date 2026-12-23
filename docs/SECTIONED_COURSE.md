# Python 1 — разделовые тесты, задачи и явная локальная загрузка

[Актуальная редакция Python Core](PYTHON_CORE_COMPLETION.md) содержит 6 разделов, 103 вопроса, 35 задач и 22 термина. [Базовая версия](PYTHON_CORE_MERGE.md) содержала 90 вопросов, 30 задач и 16 терминов. Описания раздельной загрузки ниже сохраняют историю двух исходных пакетов. Для новой установки Python Core используется явная команда `tools/python_core.py --create` с указанием локальной базы и подтверждением. Для перехода с базовой версии применяется `--upgrade` после проверки резервной копии и исходного состояния. Исторический Attempt сохраняет исходную тему, текущая навигация и доступ к практике следуют за разделом.

Пользователь утвердил полный вариант 10 декабря 2026 года. Это расширение действующих контрактов для новых тем; новый номер задачи не назначается. При миграции исторические результаты и старый Draft C05 сохраняются. После ручной приёмки пользователь отдельно разрешил commit/push принятого пакета и проверку CI; deployment остаётся отложенным.

## Режимы и данные

- `Topic.assessment_mode`: `legacy_topic` по умолчанию для всех существующих строк; `sectioned` для новых курсов. Nullable UNIQUE `curriculum_code` задаёт устойчивый код импортируемого курса. Режим и код существующей темы не редактируются через ORM/Admin.
- `Question.section` и `Attempt.section`: nullable FK PROTECT. Старые строки остаются NULL; раздел не выводится из текста, позиции, даты или snapshot. Вопрос нового курса принадлежит разделу той же темы, UNIQUE(section, position). Каждый Published-раздел требует минимум 10 полных RU/EN вопросов; Python 1 содержит 15.
- `PracticeTask.topic_practice`: FK вместо OneToOne; добавлены nullable `section` и положительная `position`. UNIQUE(topic_practice) при section=NULL сохраняет одну старую задачу. UNIQUE(section, position) упорядочивает новые задачи; section PROTECT. Старый `TopicPractice.task` обращается только к legacy-задаче, не выбирает первую из списка. Раздел существующей задачи неизменяем.
- Миграции learning.0005, assessments.0006 и practice.0002 аддитивны: существующие ID, Topic/SectionProgress, даты, Attempt/PracticeSubmission/snapshots и generation сохраняются. Provenance migration assessments.0005 не переигрывается и её guard не обходится.
- Content Admin сохраняет прежнюю контентную allowlist; новых моделей разрешений нет. Он редактирует привязку нового вопроса, порядок задач и RU/EN под Topic lock/revision. Learner-модели ему недоступны. Published edit/publication проверяется атомарно; история работает по snapshot.

## Доступ и API

Все запросы требуют действующей Django session. POST требует CSRF и текущий `X-Progress-Generation`, с прежним порядком блокировок User → Topic. GET допускает только один `language=ru|en`. Section/task проверяются одновременно с их Topic, режимом и Published-статусом; подмена ID даёт 404.

| Метод и путь `/api/v1` | Назначение |
| --- | --- |
| POST `/topics/{tid}/sections/{sid}/attempts/` | Явный start теста прочитанного раздела; JSON `{"language":"ru"}`, 201 |
| GET `/attempts/{id}/` | Своя попытка по immutable snapshot, как раньше |
| POST `/attempts/{id}/submit/` | Тот же окончательный payload, Answer/Finish, 400 incomplete_answers и 409 без перезаписи |
| GET `/topics/{tid}/sections/{sid}/practice/` | Упорядоченный список опубликованных задач и только собственные статусы/последние submission_id |
| GET `/topics/{tid}/sections/{sid}/practice/{task_id}/` | Preview конкретной задачи |
| POST `/topics/{tid}/sections/{sid}/practice/{task_id}/submissions/` | Start конкретной задачи, JSON `{"language":"ru"}`, 201 |
| GET `/practice-submissions/{id}/` | Собственная работа, как раньше |
| POST `/practice-submissions/{id}/submit/` | Прежний `{language, answer_text}`, verdict; одинаковый повтор 200, изменённый 409 |
| POST `/practice-submissions/{id}/delete/` | Прежний явный delete собственной работы, 204 |

Sectioned TopicReading/SectionArticle добавляют только `assessment_mode=sectioned`. Pending/submitted Attempt и PracticeSubmission нового типа добавляют публичные `section_id`, `section_title` из snapshot в выбранном/сохранённом языке. Прежние ответы legacy API не получают новых обязательных полей.

Start теста требует Read именно указанного Published-раздела. Другие разделы читать предварительно не нужно. Practice этого раздела требует его Read и любую собственную submitted-попытку именно его теста; балл не является дополнительным gate. До Read — 403 `section_read_required`; после Read без submitted-теста — 403 `practice_locked`.

Старый topic-wide test/practice start и Practice preview для sectioned возвращают 403 `section_assessment_required`. Они не дают общий банк из 45 вопросов или первую задачу. Для legacy маршруты и смысл остаются прежними. После unpublish новые start запрещены; уже начатые работы завершаются и читаются владельцем по snapshot.

Section Practice list имеет точную форму:

```json
{
  "data": {
    "topic_id": "5", "section_id": "7", "language": "ru",
    "tasks": [{
      "topic_id": "5", "section_id": "7", "task_id": "2", "position": 10,
      "practice_kind": "single_correct_answer", "language": "ru", "title": "Задача 1",
      "can_start": false, "blocked_by": ["article_not_read", "test_not_submitted"],
      "normalization_mode": "lf_exact_v1", "answer_max_length": 5000,
      "status": "unattempted", "submission_id": null
    }]
  }
}
```

Это пример формы одного элемента, а не сокращение реально импортируемого банка. Result Attempt по-прежнему содержит только correct_count/total_count/percentage, PracticeResult — только verdict. API не возвращает expected_answer, сохранённый ответ, correct-key или внутренний snapshot. Копии редакционных JSON не попадают в frontend assets.

## Completion, mastery и reset

Для sectioned: N — число Published-разделов; r — число собственных прочитанных разделов среди них. M — Published-тесты этих разделов плюс Published-задачи этих разделов; S — число успешных компонентов. Тест успешен по лучшему сохранённому результату с точной проверкой `100*correct_count >= 80*total_count`, задача — при наличии хотя бы одной собственной сохранённой correct.

`completion = (N>0 ? 30*r/N : 0) + (M>0 ? 70*S/M : 0)`. Для Python 1 N=3, M=18 (три теста и 15 задач); чтение одного раздела даёт 10%, каждый успешный компонент — 70/18. Округление выполняется только сервером после точного вычисления; среднее Published-тем также вычисляется до округления. Failed и unattempted дают 0, но имеют разные текстовые статусы.

Mastery: все текущие Published-разделы прочитаны и по каждому их тесту есть submitted ≥80%. Practice не участвует в mastery. Добавление/снятие публикации раздела или задачи меняет текущий набор компонентов, сохраняя прежние отметки и snapshots. Published Topic без разделов/полного банка запрещён; N=0/M=0 остаются защитой расчёта для неполных/исторических данных. Legacy сохраняет прежние 30/70 либо 30/35/35 и один общий тест.

Completion API сохраняет прежние поля темы. Для sectioned дополнительно выдаёт `assessment_mode` и `sections`: section_id, article_read_at, test(status, best_result), practice[{task_id,status}]. Top-level test — сводный статус всех тестов разделов с best_result=null; practice=null, реальные задачи перечислены по разделам. Frontend использует серверные проценты и показывает детали компонентов без собственного расчёта. Reset остаётся общим: удаляет только собственные обе категории Attempt/Submission и Read с generation-защитой; прежние ID дают 404.

## Reader и маршруты UI

- `/topics/{tid}` — оглавление; `/topics/{tid}/sections/{sid}` — одна статья выбранного RU/EN.
- `/topics/{tid}/sections/{sid}/test` — отдельный start, затем прежний `/attempts/{id}` с Answer → следующий вопрос и явным Finish.
- `/topics/{tid}/sections/{sid}/practice/{task_id}` — preview/start конкретной задачи, затем `/practice-submissions/{id}`. «Пройти заново» создаёт новую работу той же задачи/языка, сохраняя старый результат. Delete требует подтверждения.
- `/progress` — серверный общий процент, статусы тестов/задач разделов и отдельное mastery. Имена технических режимов в learner UI не показываются.

Кнопка старта теста сохраняет один DOM-элемент при загрузке перевода. До готовности выбранного языка она явно disabled; готовность старого языка не разрешает POST. Смена RU/EN сама не начинает попытку. После загрузки явное нажатие отправляет один start на выбранном языке; прежняя обработка uncertain остаётся. Regression удерживает GET перевода, проверяет DOM identity/disabled и отсутствие POST, затем освобождает GET и проверяет единственный английский start.

Ограниченный React Markdown-renderer применяется к новым статьям: заголовки нормализуются от h2 с сохранением вложенности, абзацы, списки, таблицы, inline/fenced code/output. Текст code сохраняет пробелы. HTML/JS/изображения не выполняются, `dangerouslySetInnerHTML` не используется; ссылки допускают только HTTPS без credentials и безопасные внутренние якоря. Текст опасной ссылки остаётся подписью. Таблицы/код прокручиваются внутри своей области, не расширяя страницу. Soft Neutral/light/dark, focus underline, reduced motion и прежний section auto-read сохранены.

## Утверждённый source pack и явный импорт

[Исходники и инструкция](../content/courses/python1/README.md): 11 файлов окончательной редакции с закреплёнными SHA-256, исходные P1/P2/P3 IDs, coverage/verification и карта редакторских изменений. Переменная в общем словаре определяется дословным вводным абзацем утверждённого P1. Генератор не сочиняет новые объяснения.

`prepare_python1_pack.py` механически выделяет RU/EN, переносит HTML source anchors в `{#id}` заголовков, отделяет редакционный раздел источников и сохраняет inline ссылки. Stems/options/keys, task code/expected_answer/mode преобразуются без редакции. Исходные файлы и coverage сохраняются отдельно. `--check` проверяет точную воспроизводимость `course.json` и все pinned SHA.

Импортёр читает только этот source pack из репозитория и не запускается автоматически. Он проверяет структуру/переводы/порядок, 3×15/5, каноничность эталонов и готовность всех миграций, затем под advisory lock кода PYTHON1 и Topic lock атомарно создаёт новую полную Published-тему. Совпадающие код/название с другим, частичным или изменённым набором — отказ без перезаписи. Точное совпадение всех строк — no-op с сохранением ID/дат/revision; параллельный одинаковый импорт создаёт один набор. Ошибка БД/неизвестный COMMIT не выдаётся за откат: CLI требует проверки текущего состояния до повтора.

До dev-записи нужна новая защищённая backup текущей БД с проверкой восстановления; только затем migrate/check и импорт. Импорт не преобразует и не удаляет старый C05 Draft, Published-пилоты и пользовательские данные. Без доказанного provenance старые Read не backfill-ятся. После приёмки пользователь отдельно разрешил локальное удаление тем №1–4 с их историей: оно выполнено после свежей backup и проверки на восстановленной копии; Python 1 №5, разделы 7–9, попытка №26, аккаунты, сессии и generation сохранены. Репозиторные fixtures и исторические миграции остаются.

## Проверки и пределы

### Явный выбор Python 1 / Python 2

Генератор `tools/prepare_python1_pack.py` сохраняет прежнее имя и default `python1`; импортёр также по умолчанию использует только PYTHON1. Оба CLI принимают только `--course python1|python2`, связывая каталог `content/courses/python1|python2` с соответствующим кодом PYTHON1/PYTHON2. Произвольные пути, URL или третий курс через CLI не принимаются. Старые команды и точные байты пакета Python 1 сохраняются. P1/P2/P3 — локальные коды разделов внутри каждого курса; существующие ID и snapshots не перепривязываются.

Python 2: «Python 2: коллекции, функции и файлы» / «Python 2: collections, functions and files». Для него проверяются 12 pinned файлов: прежние девять P1/P2/P3 Markdown/question/task файлов, coverage.json, verification.json и отдельный `editorial/glossary.json`. Словарь имеет schema `qil-course-glossary-v1`, 10–15 упорядоченных terms с полными RU/EN name/definition и evidence для обоих языков. Ссылки evidence имеют вид `P1.md#ru-anchor` и должны указывать на существующий якорь соответствующего языка. Генератор механически переносит position/translations в terms, а evidence остаётся редакционным. Python 1 сохраняет свой исходный словарь без изменений.

Для готового и отдельно одобренного пакета Python 2 используются `tools/prepare_python1_pack.py --course python2 --check`, `tools/import_sectioned_course.py --course python2 --validate-only` и явный импорт с `--course python2 --database <точная_локальная_БД> --confirm-import`. Подготовка инструментов сама по себе не означает готовность редакционного пакета или выполненный импорт. До dev-записи обязательны актуальный preflight и свежая приватная backup с восстановлением; прежние количества Read/Attempt/Submission не фиксируются как требование — сохраняется фактическое текущее состояние Python 1. Advisory lock изолирован по коду выбранного курса, конфликт/частичное совпадение не перезаписывается, повтор полного совпадения — no-op. Автоматического seed и миграций ради второго курса нет.

15 декабря 2026 года полный [Python 2](../content/courses/python2/README.md) получил редакционный READY и parent QA PASS: 3 раздела/45 вопросов/15 задач/15 терминов, 12 consumed и 7 supporting SHA. Фактический пакет прошёл временные PostgreSQL/HTTPX и Chromium desktop/mobile; после новой проверенной backup/restore добавлен локальный Published Topic6 с разделами10/11/12. Точные13content-table deltas, no-op и все прежние rows/metadata проверены; независимая postcommit-проверка через исключение только нового FK-scoped контента подтвердила сохранность старых строк. Default Python 1 остаётся побайтно прежним. Пользовательская вычитка Python 2 NOT_RUN; commit/push/CI/deploy этого этапа не выполнялись.

Целевые PostgreSQL/HTTPX тесты покрывают отдельный gate, 15/5, failed/best/80%, 30*r/N+70*S/M, отсутствие Practice, scope/foreign ID, ownership второго пользователя, CSRF, reset/late generation, snapshot после unpublish, повтор/delete, ограничения и permissions Admin. Проверяются точный импорт/no-op, конфликт, финальный rollback и конкурентный импорт, а также аддитивные миграции с сохранностью legacy ID/дат/snapshots/generation.

Frontend unit проверяют строгие decoder, отдельные URL/CSRF/generation, scoped retry/delete, single-flight и безопасный Markdown. Реальные E2E проверяют синтетический критический путь и неизменённые утверждённые статьи на desktop 1280×900/mobile 390×844, языки/историю/focus/таблицы/палитры во всех имеющихся движках. Фактические результаты локальных прогонов и dev-публикации фиксируются в итоговом отчёте; старые PASS и внешний редакторский прогон не выдаются за новые тесты приложения.

## Локальная подготовка 11 декабря 2026 года

- Backend: 665 тестов и 46 подтестов PASS на временной PostgreSQL; миграции, Django checks, makemigrations/migrate --check, pip check и cleanup PASS. Frontend: 440 unit, type-check/build PASS.
- Финальная выбранная матрица: по 24 сценария Chromium/Firefox/WebKit, exit 0, без skipped/errors; одинаковые nodeids и неизменная сборка проверены по всем файлам dist. Дополнительный Firefox-case проверил усиленное ожидание начального heading focus перед кликом. Desktop 1280×900 и mobile 390×844 входят в набор.
- Это согласованный критический набор, а не утверждение о полном Firefox/WebKit suite. Ранний полный Chromium-прогон 203 PASS относится к предыдущей редакции сборки; ранние падения WebKit и неподтверждённый полный Firefox не объявляются PASS. Исправлены исторические migration-тесты на корректные historical models и подтверждённое исчезновение кнопки при held translation GET; ожидания результатов, focus и timeout не ослаблялись.
- Защищённая копия dev-БД от 10 декабря проверена восстановлением: 30 таблиц, данные/схема/миграции/sequences. Перед записью 11 декабря повторно совпали SHA файла, закрытые ACL и полная canonical fingerprint исходной БД. Исторический provenance не выдумывался; guard assessments.0005 не обходился.
- Аддитивные learning.0005, assessments.0006 и practice.0002 применены. Локальная новая Published PYTHON1 получила Topic ID 5 и разделы 7/8/9; это результат конкретной загрузки, не требование к ID в других БД. Точный повтор importer — no-op. Проекции всех прежних столбцов/строк совпали, старые scopes NULL и режимы legacy_topic сохранены. C05 остался Draft.
- Реальный HTTP/UI smoke локального приложения сверил все шесть RU/EN body с source pack, три списка по пять задач, блокировку unread start, оглавление и два viewport. Использован только собственный временный learner; его account/session удалены, все бизнес-строки после cleanup совпали. Неиспользованный номер user sequence допустим; чужие записи не удалялись.
- Backend и frontend оставлены локально доступными. Ручная приёмка пользователем ожидается. Установок, commit/push, CI и deployment в рамках этого этапа не выполнялось.
