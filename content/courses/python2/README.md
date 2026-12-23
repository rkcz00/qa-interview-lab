# Python 2 — утверждённый пакет для явного локального импорта

Код темы: `PYTHON2`. Названия: «Python 2: коллекции, функции и файлы» / «Python 2: collections, functions and files». Это второй учебный курс на Python 3.14, а не использование устаревшего интерпретатора Python 2.

Три самостоятельных раздела RU/EN: P1 «Коллекции и тестовые данные», P2 «Расширенные возможности функций», P3 «Стандартная библиотека и файлы». После каждого — 15 вопросов и пять детерминированных задач; всего 45 вопросов, 15 задач и 15 двуязычных терминов. OOP и pytest в этот пакет не входят.

- `editorial/` — неизменяемые авторские статьи, банки, словарь и редакционные доказательства. Полный READY и родительское содержательное ревью получены 15 декабря 2026 года; пользовательская ручная вычитка Python 2 ещё NOT_RUN.
- [approved_sources.json](approved_sources.json) закрепляет точные SHA-256 12 файлов, потребляемых генератором, включая glossary.json и verification.json.
- [supporting_sources.json](supporting_sources.json) закрепляет остальные семь сопроводительных файлов. Verification фиксирует CPython 3.14.2, 351 content subprocess и три hash-seed probes; это редакционные результаты, не повторный прогон приложения.
- [course.json](course.json) — механическая проекция RU/EN, порядка, вариантов/ключей, кода/канонических ответов и словаря. Evidence остаётся редакционным; общие источники не смешиваются с текстом статьи. Learner API и frontend assets не получают эталоны или внутренние snapshots.

После загрузки существующего окружения процесса, из корня проекта:

```powershell
.\.venv\Scripts\python.exe -B tools/prepare_python1_pack.py --course python2 --check
.\.venv\Scripts\python.exe -B tools/import_sectioned_course.py --course python2 --validate-only
```

Явная запись только после реальных проверок на временной PostgreSQL, актуального preflight и свежего приватного backup с проверенным восстановлением:

```powershell
.\.venv\Scripts\python.exe -B tools/import_sectioned_course.py --course python2 --database qa_interview_lab --confirm-import
```

Инструмент создаёт только полный новый Published-контент, одинаковый повтор — точный no-op. Конфликт или частичное совпадение не перезаписывается. Default CLI по-прежнему относится к Python 1. Миграции, автоматический seed, reset, исполнение пользовательского кода и внешние API не используются. Существующие Python 1 и все пользовательские записи сохраняются; общий completion учитывает добавленную Published-тему по прежней формуле.

[Генератор](../../../tools/prepare_python1_pack.py), [импортёр](../../../tools/import_sectioned_course.py), [контракт](../../../docs/SECTIONED_COURSE.md). Фактические API/UI, backup/restore и локальная загрузка фиксируются отдельно после выполнения; готовность редакционного пакета сама по себе их не заменяет.

## Фактическая локальная загрузка 15 декабря 2026 года

LOCAL_IMPORT_PASS: реальный sourcepack проверен HTTPX/TCP на временной PostgreSQL (все 45 вопросов/15 задач, RU/EN, gates, ownership, private fields, repeat/no-op) и Chromium desktop/mobile (три reader, Answer/Finish, Practice/retry/delete). Создана новая приватная backup текущей dev-БД; restore, все 30 таблиц/данные/schema/migrations/sequences и cleanup проверены. Затем одна atomic-операция добавила Published Topic6 и разделы10/11/12; точные изменения 13 контентных таблиц и прежние rows hashes проверены до COMMIT и независимо после него. Python 1, все пользовательские записи и исходные SHA сохранены. Повтор — точный no-op. Эти ID — результат конкретной локальной загрузки, а не требование для других БД.

Открыть локально: `http://127.0.0.1:5173/topics/6`. Backend/frontend оставлены работающими на принятой сборке; миграции, reset, старый cleanup и deployment не выполнялись. Новая Published-тема участвует в общем completion по прежней формуле; прогресс Python 1 не сбрасывался. Пользовательская ручная вычитка Python 2 — NOT_RUN, следующий этап.
