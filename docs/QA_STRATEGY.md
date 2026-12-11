# QA-стратегия QA Interview Lab

## Python 1 — разделовые тесты, несколько задач и импорт

[Контракт и QA](SECTIONED_COURSE.md): проверять 3×15/5, gate одного раздела, точные 80%/лучший результат и M=18, отсутствие влияния Practice на mastery, собственные списки работ и второй аккаунт, CSRF/409/idempotency/reset/late generation, unpublish и snapshot. Миграционный тест сохраняет legacy ID/даты/JSON/generation без угадывания Section. Явный импорт проверяется на временной PostgreSQL: точный no-op, конфликт, финальный rollback и гонка двух импортёров. Pinned 11 SHA и генератор сверяются с окончательным редакционным пакетом. Frontend unit/E2E проверяют scoped URL, retry/delete, Answer focus, RU/EN/Back/Forward, безопасные HTTPS/якоря, экранирование HTML, таблицы/код, 1280×900/390×844 и все установленные движки. Фактические итоги нового финального прогона и dev backup/import фиксируются отдельно; CI в этом локальном этапе не запускается.

## Явный импорт утверждённых вопросов — QIL-052

[Контракт оператора](INTERVIEWER_IMPORT.md): строгий редакционный JSON/RU/EN/порядок, единственная точная Published-тема, local DB identity/confirmation, migration readiness и Topic revision/lock. Отдельная временная PostgreSQL проверяет 8/16, no-op со стабильными ID/датой, partial/different/ambiguous refusal, rollback, stale revision, конкурентный импорт, CLI без чувствительных сообщений и запрет pending assessments.0005. Для ошибки БД/неожиданного сбоя проверяются одинаковый безопасный `import_outcome_unverified` при принятом COMMIT без подтверждения и отказе до фиксации, отсутствие ложного обещания отката и повтор без дублей; известные бизнес-коды сохраняются. Реальный HTTPX сверяет публичные RU/EN/common IDs и неизменность progress. Исходный dev guard `verified_provenance_required` не ослаблен: QIL-054 отдельно сохранил legacy без backfill по явному решению, не выдавая это за доказанный provenance. Импорт не добавляется в startup, миграции или CI seed; commit/push автоматически не выполняются.

Фактическое завершение 4 декабря: после `migrate --check` и проверки единственной Published-темы новую копию текущей dev-БД восстановили в изолированную PostgreSQL и сверили данные/схему/миграции/sequences. CLI добавил 8/16, revision 3→4; повтор сохранил ID, даты и revision. Реальный HTTPX/TCP на одноразовой копии импортированной dev-БД подтвердил обе локализации и публичный JSON; прогресс не изменился. После исправления CLI новый адресный PostgreSQL/HTTPX-прогон — 69 PASS; dev-импорт не повторялся. Прежние широкие тесты QIL-052 относятся к 2 декабря, новый CI для незакоммиченного diff не запускался.

Отдельная CLI-регрессия QIL-052 проверяет отказ `--source` для произвольного JSON даже с source_status=editorially_approved: код 2, ноль записей и неизменная revision. Рабочий CLI привязан к утверждённому docs/DEMO_INTERVIEWER_QUESTIONS.json; альтернативные входы доступны только прямому вызову функции в тестах.

## Темы оформления — QIL-050

[Контракт и матрица](APPEARANCE_THEMES.md): neutral по умолчанию, три точных ID/названия, header/mobile-menu/Auth, persistence/reload, invalid ID и отказ storage/getItem/setItem с neutral fallback. Unit проверяют единственную сохраняемую строку, контраст 4.5:1/3:1 и неизменную типографику. Реальные Chromium/Firefox/WebKit на 1280×900/390×844 проверяют все route families, длинную статью, независимые RU/EN, selected/confirmed answers, focus после Answer, keyboard select, busy submit, поля/статусы, устные вопросы, Progress/reset dialog и отсутствие overflow. Переключение не создаёт POST и не меняет серверный progress. Faults ограничены browser storage/clipboard boundary или удержанием реального запроса; успешные API не подменяются. Снимки синтетического контента только локальные, без паролей/сессий; CI artifacts не расширяются.

## Вопросы для интервьюера — QIL-049

[Контракт и матрица](INTERVIEWER_QUESTIONS.md): optional 0/1/несколько, RU/EN, порядок position/id и точные публичные поля; session/404/400/405 без Read gate и записей progress/attempt. PostgreSQL/реальные Admin HTTPX проверяют полную Published-пару, атомарный inline, revision+1, rollback, concurrent first-write/409, constraints и additive migration с сохранностью старых snapshots/дат. Allowlist Content Admin ровно 15 контентных моделей, без learner data. Frontend unit проверяют strict decoder, независимый канал, exact plain-text copy, single-flight и безопасный clipboard denial. Playwright проверяет native disclosure/Enter/Space, язык/focus, copy/fallback, ошибки/сессию/unpublish и desktop/mobile во всех трёх движках. HTTP критического пути не подменяется; только clipboard boundary изолирован, чтобы не менять буфер пользователя. Демо JSON/loader остаются неизменными. Общие safe JUnit/summary и правила cleanup сохраняются.

## Soft Neutral — QIL-048

Утверждённый preview QIL-047 переносится в production-компоненты по [SOFT_NEUTRAL_UI](SOFT_NEUTRAL_UI.md). Unit проверяют tokens/контраст и адаптер Practice 0/1 без поддельных задач; реальные cross-browser `tests/e2e/test_soft_neutral.py` проверяют Auth/session, каталог/reader RU/EN, underline focus, сохранённый Answer focus, Practice, Progress/reset на 1280×900 и 390×844. Старые visual/focus/section/ownership/reset сценарии не ослабляются; скрытое мобильное меню открывается штатной кнопкой. Backend, формулы, миграции, API и CI-reporting не меняются. Все E2E используют временную PostgreSQL и verified provenance, не dev-БД. Локальные публичные снимки остаются в игнорируемой `.cache/qil048-*`; в CI нет новых media artifacts. Итог локального regression и шести CI executions фиксируется для точного SHA в отчёте задачи, до завершения не считается PASS.

Статус: QA-стратегия MVP и согласованной Practice. QIL-030: полный ручной прогон с временной PostgreSQL — PASS: npm ci, 332 backend/HTTPX-теста и 22 подтеста, 198 frontend unit, 96 Playwright, Django/миграции/pip, type-check/build и cleanup. Совпадение проверенных файлов подтверждено; CI проверяется отдельно для точного SHA. Ограничения Codex не выдаются за PASS. [Backend](PRACTICE_BACKEND.md), [UI и runner](PRACTICE_UI.md).

Основание: [PRD](PRD.md), [архитектура](ARCHITECTURE.md), [backlog](BACKLOG.md), [Practice: требования и QA-план](PRACTICE_SPEC.md).

QIL-033 задаёт приёмку [progress/reset/test flow](PROGRESS_SPEC.md) и [sections](TOPIC_SECTIONS_SPEC.md). Backend QIL-034 проверяет completion/reset/generation; QIL-035 — [Progress/reset UI](COMPLETION_UI.md). Текущий QIL-038 проверяет TFL-01–TFL-05 (Answer/Finish/strict submit); [результаты](ANSWER_FINISH.md). QIL-041 покрывает SEC; TFL-06/login остаётся NOT_RUN / NOT_IMPLEMENTED. Старый CI не доказывает новое поведение.

QIL-042 утвердила [отдельный reader и TopicSectionProgress](TOPIC_SECTIONS_SPEC.md). QIL-043 покрывает серверные SRP-01–SRP-09 и совместимость текущего reader; [переход, тесты и ограничения](SECTION_PROGRESS_BACKEND.md). QIL-044 добавляет SRP-10–SRP-12 для отдельных reader-страниц, shared pending, explicit GET/retry, keyboard/focus и legacy hash; [фактические проверки](SECTION_READER_UI.md). Полная сквозная приёмка QIL-045 остаётся отдельной задачей. Новые оракулы заменяют прежние проверки одного final marker, свободного Test start и сохранения mastery при добавлении раздела; результаты QIL-041 остаются историческими.

## 1. Цели и приоритеты

Проверить основной сценарий подготовки к интервью и наиболее опасные ошибки: доступ к чужим данным, утечку ключей ответов, неверное оценивание, потерю прогресса и рассогласование переводов.

Тесты добавляются вместе с соответствующей функцией, а не отдельной большой задачей после разработки. E2E дополняют более быстрые unit/integration/API-проверки и не заменяют их.

| Приоритет | Риск | Что служит доказательством |
| --- | --- | --- |
| P0 | Пароль или данные одного пользователя доступны другому | DB-проверка хеша, HTTP-проверки двух пользователей и всех защищённых действий |
| P0 | Learner API раскрывает правильные ответы или внутренний snapshot до/после submit | Проверка разрешённых схем payload, вложенных структур, истории и ошибок API |
| P0 | Multiple-choice или порог 80% считаются неверно | Таблицы решений и граничные unit/API-тесты |
| P1 | Результаты теряются, дублируются или меняются после редактирования | Новый вход, повтор отправки, конкурентная отправка, тест снимка |
| P1 | Язык влияет на ID, ответы или прогресс | Все четыре комбинации языков и переключение внутри попытки |
| P1 | Неполная тема опубликована или снятие публикации нарушает доступ/прогресс | Негативные проверки публикации, запрет новых попыток/чтения Draft и сохранность истории/освоения |

## 2. Уровни тестирования

| Уровень | Инструменты и окружение | Что проверяем |
| --- | --- | --- |
| Unit | Python + Pytest, без сети и DB | Single-choice/Multiple-choice, нормализацию наборов, пропуски, порог освоения |
| Integration | Pytest + Django и отдельная PostgreSQL | Уникальность email/переводов/прогресса, транзакции, snapshots, публикацию и выборки владельца |
| API | Pytest + HTTPX, реально поднятый Django и отдельная PostgreSQL | HTTP-статусы, схемы, cookies/CSRF, права, языки, историю и идемпотентность |
| E2E | Playwright + Python + Pytest, реальный frontend/backend/PostgreSQL | Критический пользовательский путь, переключатели, формы, сохранение результата |
| Ручная проверка | Браузер и Django Admin | Полноценность переводов, учебную точность, удобство и администрирование |
| Сборка/конфигурация | Django checks, TypeScript/Vite build, GitHub Actions | Совместимость каркасов, настройки и обязательные jobs |

Возможности для lifecycle Django test DB и интеграции Playwright с Pytest согласуются как служебные зависимости в QIL-002. Их наличие сейчас не предполагается. Отдельный JS-тестовый framework на этапе документации не добавляется.

## 3. Матрица обязательных проверок

Каждый ID QA ниже — запланированный набор сценариев, а не отчёт об уже выполненном тесте.

| ID | Требования | Сценарии и ожидаемый результат | Уровень |
| --- | --- | --- | --- |
| QA-01 | FR-01 | Валидный email; повтор в другом регистре/с внешними пробелами; невалидный email/пароль; гонка двух регистраций. Создан не более одного аккаунта; пароль — проверяемый хеш Django | Integration, API |
| QA-02 | FR-02, FR-13 | Верный/неверный login, неактивный аккаунт, новый вход и logout; старая session после logout не работает | API, E2E |
| QA-03 | FR-02, NFR-01 | Без CSRF/с неверным CSRF отклоняются register, login и изменяющие действия пользователя; после login токен обновлён. Штатные Set-Cookie и CSRF bootstrap разрешены, секретов в иных ответах и диагностике нет | API |
| QA-04 | FR-03 | Published видна, Draft отсутствует в списке; статья и словарь Draft возвращают 404 по известному ID; отдельный section до видимости конца не отмечается; оглавление не пишет Read, section POST сохраняет только собственную отметку с CSRF | API, E2E |
| QA-05 | FR-04 | Термины и определения на обоих языках; просмотр словаря не изменяет ни чтение, ни освоение | API, E2E |
| QA-06 | FR-05, FR-06 | Оба типа, exact-set и перестановки; непустой неполный правильный набор даёт 0. QIL-038: пропуск/пустой ответ первого submit → 400 incomplete_answers; исторический scoring/повтор с пропусками сохранён | Unit, API, E2E |
| QA-07 | FR-06, NFR-01 | Ни до, ни после submit Learner API не выдаёт правильные ответы, внутренний snapshot или submitted_answers, включая GET завершённой попытки, историю и ошибки. После submit result содержит ровно correct_count, total_count, percentage, без вопросов, вариантов и по-вопросных оценок | API |
| QA-08 | FR-05, FR-06, FR-13 | Чужой choice_id, неизвестный question_id, дубли, несколько вариантов Single-choice, подставленные percentage/correct_count/user_id. Невалидный запрос даёт 400, результата и изменения чужих данных нет | API |
| QA-09 | FR-07 | Read каждого section после его конца; общий Read только N>0/r=N; повтор/RU/EN не меняют первую дату section. Явный reset удаляет отметку, поздний старый POST не восстанавливает её | Integration, API, E2E |
| QA-10 | FR-08 | Нет отметки/нет успешной попытки/есть оба условия; ниже, ровно и выше 80%; худшая повторная попытка не сбрасывает освоение; неудачные попытки не суммируются | Unit, API |
| QA-11 | FR-09 | Две новые попытки — две записи. Тот же attempt_id и нормализованный payload дают 200 с прежним результатом, без новой истории или изменения submitted_at; смена набора ответов или языка после submit даёт 409 attempt_already_submitted. Конкурентная отправка фиксирует один результат | Integration, API |
| QA-12 | FR-09, FR-13 | Content Admin переводит Published в Draft и меняет контент: новые попытки, статья/словарь дают 404; сохранённые отметки/история/результаты не меняются; root unpublish при прежнем наборе sections сохраняет Read/mastery, новый Published-раздел может снять их. Начатая попытка завершается по исходному snapshot; наружу выдаются только агрегаты. История доступна после нового входа | Integration, API, E2E |
| QA-13 | FR-10 | ru/ru, ru/en, en/ru, en/en; смена языка сохраняет topic_id/question_id/choice_id, текущие ответы и прогресс; переключение не создаёт новую попытку | API, E2E |
| QA-14 | FR-11 | Пропущенный или пустой перевод, ноль вопросов или терминов и неверные ключи блокируют публикацию. Неполная правка Published даёт `400 incomplete_content` с откатом. Два POST из одной ревизии дают одну запись и `409 edit_conflict` для второго запроса | Integration, Admin HTTP |
| QA-15 | FR-12 | Content Admin: 8 базовых + 3 Practice, после QIL-041 ещё 2 sections =13. Не superuser; нет доступа к User, Attempt, TopicProgress, TopicSectionProgress (QIL-043), PracticeSubmission, UserProgressState/permissions по прямым URL. Массовая публикация сохраняет проверки; тема с историей защищена | Integration, ручная |
| QA-16 | FR-13 | B запрашивает список и ID попытки A, отправляет её ответы или повторяет её submit; чужих данных нет, состояние A неизменно. То же проверяется для staff, Content Admin и superuser в Learner API; ownership не обходится | API |
| QA-17 | NFR-01 | Session ID отсутствует в JSON; штатные Set-Cookie/CSRF bootstrap разрешены. Пароли, хеши, session/CSRF-секреты не попадают в логи и артефакты. Текст с HTML/JavaScript не исполняется; настройки HTTPS/cookie/debug проверены перед публичным запуском | API, E2E, конфигурация |
| QA-18 | NFR-02 | Чистая тестовая PostgreSQL и повторный запуск; jobs backend_api, frontend_unit, frontend_check_build, playwright_e2e присутствуют и обязательны для MVP. Провал или пропуск обязательной проверки не считается успешной приёмкой; безопасные отчёты доступны | Integration, CI |
| QA-19 | NFR-03 | Понятные ошибки; кнопки и варианты доступны с клавиатуры; сетевой сбой не показывает выдуманный балл и допускает безопасный повтор отправки | E2E, ручная |

## 4. Оракулы оценивания

### 4.1. Выбор вариантов

| Тип / ключ | Пользователь выбрал | Ожидание |
| --- | --- | --- |
| Single-choice, `{A}` | `{A}` | Один балл |
| Single-choice, `{A}` | `{B}` или пусто | Ноль |
| Single-choice, `{A}` | `{A, B}` | Невалидный запрос, без результата |
| Multiple-choice, `{A, C}` | `{A, C}` или `{C, A}` | Один балл |
| Multiple-choice, `{A, C}` | `{A}` | Ноль |
| Multiple-choice, `{A, C}` | `{A, B, C}` | Ноль |
| Multiple-choice, `{A, C}` | `{B}` или пусто | Ноль |
| Любой тип | Неизвестный ID, повтор ID или вариант другого вопроса | Невалидный запрос, без результата |

Таблица является оракулом чистого scoring и исторических snapshot, а не разрешением неполного нового HTTP-submit. В QIL-038 отсутствующий вопрос/пустой choice_ids первого in_progress даёт 400 incomplete_answers без submitted; непустой неверный выбор допустим и даёт 0. Генерация ожидаемых баллов не вызывает тестируемую функцию; ожидания независимы и явны.

### 4.2. Освоение

При наличии отметки «Прочитано» проверяем 79/100 — false, 80/100 — true, 81/100 — true. Без отметки все три случая дают false. Дополнительно: 4/5 — true, 3/5 — false, а 199/250 (79,6%) — false, даже если UI округляет процент до целого.

Проверяем `total_count = 0` как невалидное состояние теста. Нельзя допустить деления на ноль или трактовать пустой тест как успешный. При двух неуспешных попытках баллы не объединяются; проверяется успех хотя бы одной самостоятельной попытки.

Для исторических snapshot/миграции проверяется успех теста до section Read; новый start в QIL-043 до полного чтения всегда 403 section_read_required. При добавлении раздела старый passed тест сохраняется, mastery=false до чтения нового раздела. Словарь не участвует ни в одном условии.

### 4.3. Auth UI — QIL-018

Frontend unit-тесты проверяют политику регистрации, отсутствие этих ограничений при login, фиксированные маршруты, безопасные русские сообщения и запоздалые ответы восстановления сессии. Публичный словарь распространённых паролей и Unicode-правила сверяются с locked Django/Python командой `python frontend/tools/check_password_policy.py`; 218 примеров проверяются без обращения к DB. Backend остаётся окончательным валидатором.

Playwright запускает production-сборку через Vite preview и реальный Django с отдельной случайной PostgreSQL-базой. Проверяются прямые маршруты, регистрация без auto-login, вход, восстановление после reload, выход/просроченная сессия, duplicate email, already_authenticated, CSRF-отказ, двойной submit, loading/disabled, timeout/network error, неизвестное состояние при сбое `auth/me/`, клавиатура и мобильная ширина. Успешные запросы и серверные отказы проходят настоящий API; только сетевые сбои/потеря CSRF управляются прерыванием запроса. Пароль и cookies не должны попадать в UI/console/Web Storage.

Fixtures закрывают browser contexts, завершают собственные Django/Vite-процессы и удаляют только свою тестовую базу даже при падении. Исходный `test_frontend_smoke.py` сохранён без изменений и работает без DB/backend. Auth E2E не создаёт trace/HAR/video/auth state с секретами. Это покрытие Auth; Learning добавлен отдельно в QIL-019, приёмка всего MVP ещё предстоит.

### 4.4. Learning UI — QIL-019

Unit-тесты покрывают маршруты, RU по умолчанию, язык материала, безопасные цели после login, порядок API, пустой каталог, 403/404/сетевые ошибки, запоздалые ответы и неизвестную отметку при сбое GET. Это исторический UI QIL-019; целевой autoRead каждого раздела описан в SRP. Видимость конца текущего section вызывает read, двойной in-flight POST блокируется. Потеря ответа требует подтверждающего GET, без автоматического повторения записи.

Playwright использует реальную SPA/Django/изолированную PostgreSQL. `learning_data.py` ограничен случайной базой прогона; создаёт полный RU/EN-контент через существующие модели и test factory. Fixture разрешает менять/удалять только созданные им topic IDs. Проверяются Published/Draft/missing, порядок, статья/словарь RU/EN, reload/Back/Forward, login с переходом на главную, CSRF и автоматическая отметка при видимости конца статьи, общий прогресс RU/EN, отдельное состояние второго пользователя, снятие публикации перед POST, клавиатура и узкий viewport. HTML/JavaScript статьи выводится текстом. Сетевой сбой управляемо прерывается; серверные отказы и данные проходят настоящий API. Quiz/attempts/scoring UI не входят в эту задачу.

### 4.5. Assessment UI — QIL-020

Frontend unit-тесты проверяют radio/checkbox, пропуски, точный payload только из ID, порядок snapshot, независимый язык теста, сохранение выбора и номера вопроса при переводе, GET-восстановление, безопасную проекцию трёх агрегатов и отсутствие клиентского scoring. Покрыты двойные start/submit, 400/403/404/409, поздние ответы и фиксированный payload при неизвестном исходе; автоматических повторов POST нет.

Playwright использует реальный Django/PostgreSQL и существующий изолированный E2E setup. Проверяются четыре пары языка статьи/теста, Back/Forward/reload, оба типа вопросов, CSRF, серверный результат, эквивалентный повтор без второй истории, потеря уже сохранённого ответа submit, явный повтор того же payload, timeout, validation_error, csrf_failed, чужая/отсутствующая попытка, конфликт завершённой попытки, Draft до start и завершение начатой попытки после Draft. Отдельно проверяются потерянный ответ start без автоматического повтора и недоступный GET после 409 без повторной отправки изменённых ответов. Запросы прерываются или портятся только в направленных негативных сценариях; успешные результаты не подменяются.

Тестовый oracle задан factory: Multiple-choice — позиции 10 и 20, Single-choice — 10; ожидаемые агрегаты заданы явно, frontend не импортирует scoring. Fixture удаляет Attempt/TopicProgress только для собственных topic IDs в случайной базе прогона. Вопросы и выбранные ответы не показываются на экране результата; UI не получает правильные ключи или внутренний snapshot. Сохраняются прежние Auth/Learning/smoke; полная приёмка MVP остаётся следующей задачей.

### 4.6. Общий прогресс — QIL-021 / уточнение QIL-027

Прежняя доля mastered Published / все Published — принятый baseline QIL-027. Целевой QIL-034 использует completion-progress: 30% Read, 70% между Published activity, среднее тем; mastery отдельно. Проверяются M=0/пустой каталог, все статусы, лучший результат, отсутствие Practice и изменение весов. Draft исключена из среднего, сохранённые данные не удаляются без reset. In_progress не добавляет вклад и счётчики; история скрыта только в UI, до явного полного reset собственные API/result URL сохраняются.

Loading и 403/404/timeout/network не подменяются нулём. Проверяются очистка приватных значений при истечении сессии, поздние ответы, новый вход, reload и Back/Forward. Sidebar и страница разделяют один запрос прогресса; passive refresh после чтения/submit сохраняет DOM меню и фокус.

### 4.7. Сквозная приёмка — QIL-022

[Матрица QIL-022](MVP_ACCEPTANCE.md) связывает 13 пользовательских шагов с реальными браузерными и API-проверками. `test_mvp_acceptance.py` добавляет четыре полных истории RU/RU, RU/EN, EN/RU, EN/EN: UI-регистрация без auto-login → login/reload → каталог/статья/словарь → чтение → radio/checkbox и смена языка внутри попытки → submit/три агрегата → нормализованный повтор/409 → прогресс/история → logout/новый вход. Эти же истории проверяют desktop/mobile и клавиатуру.

Отдельный сценарий снимает тему с публикации и через `revise_draft` изменяет только публичные тексты собственного Draft-контента, используя существующую транзакционную операцию. Он сверяет прежние публичные RU/EN-проекции вопросов, завершение старой попытки, запрет новых чтения/start и сохранение прогресса. B работает в отдельном browser context; GET прогресса/истории и GET/POST чужой попытки проверяются напрямую через backend. Серверные snapshot и ключи не запрашиваются.

Проверки используют production-сборку, существующий HTTPX/Playwright setup и случайную PostgreSQL-БД; успешные ответы не подменяются. Прежние 54 E2E и smoke сохранены. Публичные ответы проверяются положительными списками полей без дампа данных; пароль/cookies не попадают в console/UI/Web Storage. Допустимые локальные screenshots содержат только синтетический прогресс. Trace/HAR/video/auth state не создаются.

### 4.8. Редакторский сценарий и демо-набор — QIL-024

[Матрица Content Admin](CONTENT_ADMIN_ACCEPTANCE.md) связывает FR-11/FR-12 и QA-12/QA-14/QA-15/QA-16 с реальными формами Django Admin и learner SPA. Content Admin без superuser создаёт все восемь сущностей двуязычного дерева, получает отказ неполной публикации, публикует полную тему, редактирует Published и проверяет `409 edit_conflict`/`400 incomplete_content` без частичного сохранения. Learner видит статью, словарь и оба типа вопросов; живой ключ меняется через Admin, после Draft старая попытка завершается по прежним данным, история/отметка/освоение сохраняются. User/Group/Attempt/TopicProgress недоступны редактору, включая прямые URL и learner ownership.

[Демо-набор и загрузчик](DEMO_CONTENT.md) отделены от технической factory. Шесть PostgreSQL-тестов проверяют явное создание полного Draft, точную идентичность БД, отказ повторной загрузки, сохранность существующих данных, полный rollback и реальную CLI-команду. Seed не запускается автоматически и не содержит аккаунтов или секретов. Существующие HTTPX/TCP, E2E и smoke не ослабляются; временная база и процессы очищаются. Workflow и политика artifacts не меняются. Смысловую эквивалентность и педагогическое качество текста перед публичным использованием подтверждает человек.

### 4.9. Фокус и общая навигация — QIL-026

Unit-тесты проверяют однократный фокус готовой страницы, повторный вход на маршрут, выбор активного раздела, первый исправляемый Auth-контрол, блокировку двойного logout и подтверждение потерянного ответа через GET. Learning store меняет язык без пересоздания и игнорирует запоздалые ответы, сохраняя общую отметку. Контекст темы в результате остаётся отдельным от Result; правильные ответы и внутренние поля не добавляются.

`tests/e2e/test_focus_navigation.py` работает через production-сборку и реальный HTTP/Django на временной PostgreSQL существующего harness. На 1280×900 и 390×844 проверяются RU→EN→RU с сохранением фокуса radio, однократный h1, номер вопроса и выбор checkbox/radio после перевода и Back/Forward, `aria-current`, путь topic→test→result→progress, контекст сохранённого результата и logout. Реальный общий `400 validation_error` регистрации без `fields` направляет фокус на Email; детали причины не угадываются. Прежние Auth/Learning/Assessment/Progress, ownership, Draft и smoke сохраняются. Снимки по явному локальному флагу ограничены `.cache/qil026-*` и синтетическим контентом без browser recordings; CI и его политика отчётов не меняются.

### 4.10. Общие стили и состояния — QIL-027

Frontend unit проверяют различие busy и обычного disabled, роли сообщений, разрешение CSS tokens и контраст фактически используемых пар: текст не ниже 4.5:1, focus/границы контролов не ниже 3:1 относительно проверяемого фона. Это ограниченные автоматические оракулы, не заявление о полном WCAG-аудите.

`tests/e2e/test_visual_system.py` работает через реальный frontend/Django/HTTP/PostgreSQL. На 1280×900 и 390×844 проверяются общая шкала заголовков, controls и keyboard focus-visible, busy/disabled без второго POST, reduced motion, success/error/empty и отсутствие горизонтального переполнения. Длинные RU/EN-статьи с длинной непрерывной последовательностью создаются только для собственных fixture topic IDs в случайной тестовой БД; отображаемый текст сравнивается с реальным learner API без преобразований. Демо-контент и dev-БД не меняются. Существующие Auth/Learning/Assessment/Progress, smoke и сценарии QIL-026 остаются обязательными.

Визуальный просмотр снимков всех основных маршрутов и длинной статьи дополняет assertions. Локальные снимки разрешены только явным `QIL_VISUAL_SYSTEM_DIR` в `.cache/qil027-*`: синтетический публичный контент, формы без введённых паролей. Trace, HAR, video, auth state и публикация снимков в CI не добавляются; политика [CI_REPORTS](CI_REPORTS.md) сохранена.

### 4.11. Сценарий после ручной приёмки — QIL-027

Гость на главной и защищённых маршрутах получает login; после входа открывается каталог на /. Регистрация не создаёт сессию автоматически. Проверяются меню Published-тем, выделение выбранной темы на статье/тесте/результате, mobile раскрытие, keyboard, focus и отсутствие переполнения.

Конец длинной статьи до прокрутки не сохраняет чтение. IntersectionObserver в активной вкладке вызывает один POST с cookie/header CSRF; повторная видимость, reload и RU/EN сохраняют первую дату. Проверяются pending без двойной записи, неизвестное состояние при ошибке GET, настоящий CSRF-отказ, безопасная явная проверка перед повтором, истечение сессии и Published→Draft перед автоматическим POST. Автосохранение не переводит фокус на сообщение. Короткая статья может сохраниться, если целиком видна сразу.

История скрыта только в UI. Сохраняются backend/API-проверки попыток, snapshot, идемпотентности, истории и доступа второго пользователя. Full frontend smoke без backend теперь проверяет безопасное состояние ошибки проверки сессии; полноценный вход и каталог проверяются реальным E2E harness.

### 4.12. Объективная практика — QIL-028 / план QIL-029

Полная матрица PQA-01–PQA-24 и критерии приёмки находятся в [PRACTICE_SPEC.md](PRACTICE_SPEC.md#10-qa-план-и-критерии-приёмки). Проверяются FK-включение, одна задача на тему, RU/EN, SQL scalar-result, оба режима нормализации, условно допустимая пустота, лимит до нормализации, snapshot/edit/unpublish, атомарность и конкурентный submit/delete, ownership/CSRF и permissions 11 моделей без submissions.

Нормализация — самостоятельный оракул; код и SQL пользователя не выполняются даже при публикации. Правильный и неправильный допустимые ответы дают 200 с PracticeResult.verdict; тип/лимит/недопустимая пустота начатой работы дают 400. Повтор одинакового нормализованного ответа и языка сохраняет дату/результат; изменённый завершённый payload даёт 409. После удаления всей работы действует 404.

Frontend/Playwright QIL-030 проверяют пустую отправку без HTML required, code-point лимит, языки, отсутствие эталона, сохранность ввода/GET и сетевую неопределённость без автоповтора. Backend QIL-034 сохраняет независимость Practice от mastery/Read, но её лучший сохранённый verdict и публикация участвуют в completion_progress; удаление последнего correct может его снизить. Полный reset — отдельное исключение. Существующие jobs/artifacts сохраняются; серверные PGR и клиентская защита проверяются отдельно, старый CI не доказывает новое поведение.

### 4.13. Кроссбраузерная приёмка — QIL-031

Минимальный scope утверждён пользователем: полный Chromium suite сохраняется; Firefox/WebKit выполняют существующие сценарии с marker `cross_browser`. Сборка содержит 18 critical cases: четыре RU/EN MVP journey, четыре focus/navigation, два автоматического Read и восемь Practice start/submit/delete, frozen retry и restart. Каждая группа имеет desktop 1280×900 и mobile viewport 390×844. [Матрица и команды](CROSS_BROWSER_ACCEPTANCE.md).

Browser выбирается собственным Pytest option `--qil-browser` с allowlist и Chromium по умолчанию, без нового плагина или dependencies. Одинаковые fixtures запускают реальный frontend/backend и случайную PostgreSQL, закрывают contexts/browser/driver и собственные серверы/БД. Успешные API-ответы не подменяются. Только negative retry управляемо прерывает запрос; повтор идёт в настоящий backend с прежним payload. Процент/mastery и контракт Practice не меняются.

Локально проверяются Windows и три установленных движка Playwright 1.65.0; CI выполняет browser matrix на Ubuntu. Все три executions обязательны с `fail-fast: false`, без подавления ошибок. Результаты фиксируются по движку и SHA после реального запуска. WebKit не является приёмкой Safari, а viewport не подтверждает физический телефон; полный WCAG-аудит и pixel-perfect сравнение не заявляются.

### 4.14. Утверждённый прогресс, reset и test flow — QIL-033

Контракт: [PROGRESS_SPEC](PROGRESS_SPEC.md). Серверная часть PGR-01–PGR-07/PGR-09 покрыта unit/PostgreSQL/HTTPX-тестами QIL-034. PGR-08/PGR-10 расширены в QIL-035 реальным dialog/reset UI, подтверждённым GET, frozen display при ошибке, single-flight/квитанцией, двумя вкладками и сменой session. Пользователь подтвердил ручную приёмку этого UI. QIL-038 реализует TFL-01–TFL-05; только TFL-06/login остаётся отложенным. Оракулы не вычисляются тем же кодом, что проверяется; DB/API/E2E используют только собственную временную PostgreSQL и синтетические данные.

| ID | Критерии и независимые оракулы | Уровень |
| --- | --- | --- |
| PGR-01 | FR-14: 30/70, 30/35/35; все комбинации Read/pass/fail/unattempted; M=0 даёт article_progress; QIL-042 добавляет 30*r/N и N=0 без деления; пустой каталог 0; 65 и 100 дают среднее 82.5 до округления | Unit |
| PGR-02 | Точный лучший тест/80%, включая долю ниже 80 при отображении 80.00; success→failure сохраняет passed; Practice any saved correct; язык/число попыток не меняют веса | Unit, PostgreSQL |
| PGR-03 | Все Published, включая не начатые; Draft скрыта, practice=null при отсутствии публикации; точные DTO без ответов/keys/snapshots, generation не credential; B и staff не видят прогресс A | HTTPX |
| PGR-04 | Delete последнего correct меняет только новый completion; edit/unpublish не пересчитывают сохранённый результат; текущие section Read/mastery и веса зависят от набора Published-разделов; без Practice 100 при Read+тесте | PostgreSQL, HTTPX |
| PGR-05 | FR-15: reset A удаляет все его Read/Attempt/PracticeSubmission, включая Draft/in_progress/history; B, account/session/content сохранены; старые ID дают 404; нет session/CSRF/confirmation → отказ без удаления | PostgreSQL, HTTPX |
| PGR-06 | Rollback на сбое/overflow; повтор последнего reset с тем же UUID/header не удаляет новую работу; другой header того же UUID → reset_request_conflict; старый generation → progress_reset | PostgreSQL, HTTPX |
| PGR-07 | Reset конкурентен с каждым read/Test start/submit/Practice start/submit/delete и другим reset: общий User-lock+generation; stale write не создаёт/не восстанавливает строк; lookup удалённого ID →404 прежде тела/header | PostgreSQL, HTTPX |
| PGR-08 | Две вкладки, активный end-marker и удержанный POST: reset не вызывает автопрочтение; stale GET игнорируется, 409 не повторяет POST с новым generation; cache/drafts очищены, после явного нового чтения новая первая дата | Frontend unit, Playwright |
| PGR-09 | Новые header/query/errors и empty catalog; старые GET Progress/Article/Result shapes сохранены; reset GET не удаляет; timeout использует тот же request_id и GET без автоматического нового reset | HTTPX, Frontend unit |
| PGR-10 | Sidebar и /progress согласованы, mastery отдельно от двух разных случаев 65%; failed завершён и открывает Practice при Read, но даёт 0; errors не рисуют ноль; новые функции реально проверены до PASS | Playwright, regression |
| TFL-01 | Answer локальный, без HTTP/вердикта; one radio/минимум один checkbox; без выбора ошибка и нет перехода; после подтверждения ровно следующий вопрос; изменение/clear снимает только одно подтверждение; RU/EN и навигация сохраняют ID/подтверждения | Frontend unit |
| TFL-02 | Фокус нового заголовка; Back → изменение → Answer снова вперёд; native double click не пропускает заранее заполненный следующий вопрос (три вопроса), desktop/mobile; последний Answer не отправляет и не вызывает Finish вторым кликом; Finish виден только после всех подтверждений, один явный Finish → один POST; после reload ввод и подтверждения не выдумываются | Playwright, три движка |
| TFL-03 | Первый in_progress: отсутствующие answers/вопрос/choice_ids, пустые наборы →400 incomplete_answers без результата; типы/чужие ID/дубли/несколько radio →validation_error; структурная ошибка имеет приоритет | HTTPX |
| TFL-04 | Старый submitted с пропусками: нормализованный повтор 200 с прежней датой/результатом; изменённый допустимый payload 409; scoring exact-set/ROUND_HALF_UP и неизменность snapshot сохранены | PostgreSQL, HTTPX |
| TFL-05 | Finish CSRF/ownership, frozen network/timeout/409+GET, generation/reset, keyboard/focus и desktop/mobile на трёх движках; результат только три агрегата, PracticeTask не входит в Attempt | Playwright, regression |
| TFL-06 | Отложено, вне QIL-038: убрать «На главную» на /login; сохранить registration/login/session redirect и learner navigation, русский UI и no next/returnTo | Frontend unit, Playwright |

### 4.15. Многочастная статья — QIL-033

Исторический контракт QIL-041 реализует SEC-01–SEC-08; его единый reader и неизменный Read после добавления section не являются целевой приёмкой QIL-042. Новые правила и SRP ниже имеют приоритет; [контракт](TOPIC_SECTIONS_SPEC.md). Миграция проверяется на исторических PostgreSQL-моделях, API/Admin — через реальный HTTPX/TCP, reader — Playwright desktop/mobile во всех трёх движках. Новая сквозная приёмка QIL-037 остаётся отдельной задачей. Итоги QIL-041 фиксируются в [отчёте](TOPIC_SECTIONS_SPEC.md#7-реализация-и-проверки-qil-041).

| ID | Проверка | Уровень |
| --- | --- | --- |
| SEC-01 | FK/CHECK/UNIQUE, общий порядок RU/EN, отложенная уникальность перестановки, Draft может быть неполным; ID не меняется при reorder | PostgreSQL |
| SEC-02 | Полный Published, запрет неполной правки/последнего раздела, 400 incomplete_content с rollback; две ревизии → одна запись и 409 edit_conflict; Content Admin 13 моделей без пользовательских данных | Admin HTTP, PostgreSQL |
| SEC-03 | Точные SectionsArticle/legacy Article, оба языка, один раздел дословно, несколько по указанным separator; Draft Topic/sections не раскрываются, нет fallback/revision/keys | HTTPX |
| SEC-04 | Миграция: одна section на прежнюю Topic, тексты/языки/статусы сохранены; Topic IDs, Read-даты, Attempts/Practice snapshots/user data неизменны, демо не перезаписано | PostgreSQL |
| SEC-05 | Только актуальный конец последнего раздела полностью загруженной статьи; hidden/0x0/stale/частичная загрузка без POST; pending/RU/EN/повторы не дублируют Read | Frontend unit, Playwright |
| SEC-06 | Редактура/добавление/reorder/unpublish не сбрасывают исторический Read/mastery; первый новый читатель использует текущие Published; reset блокирует старый marker | PostgreSQL, Playwright |
| SEC-07 | Единый reader/оглавление/якоря, прямой URL/reload/Back/Forward, независимый язык теста, keyboard/focus/длинные RU/EN без overflow на desktop/mobile во всех движках | Playwright |
| SEC-08 | Snapshot/test/Practice регрессия, старый Article клиент и новый reader; нет контентной записи из GET и нет частичных/секретных DTO; cleanup своей БД/процессов | HTTPX, regression |

### 4.16. Section-level reading progress — QIL-042

Контракт утверждён; backend, migration/HTTPX и совместимость длинного reader реализованы в QIL-043. Отдельные reader-страницы/их приёмка QIL-044/QIL-045 пока NOT_IMPLEMENTED/NOT_RUN. Зависимости и DAG — [backlog](BACKLOG.md#qil-042--контракт-section-level-reading-progress). Исторические SEC/PGR не заменяют новые SRP-оракулы. Для QIL-043/QIL-044/QIL-045:

| ID | Сценарий и точный ожидаемый результат | Уровень |
| --- | --- | --- |
| SRP-01 | TopicSectionProgress UNIQUE(user, section), User CASCADE/section PROTECT, неизменная первая UTC-дата, общий RU/EN. Два одновременных POST →одна строка/одна дата; B не читает/не меняет A | PostgreSQL, HTTPX |
| SRP-02 | N/r: 0/0 без Read/mastery; 2/1 даёт 15; 3/1 даёт 10; 7/1 ROUND_HALF_UP=4.29. Activity 70/M, M=0 без начисления; среднее 4.285714… и 0 →2.14, не 2.15; best submitted и точный порог 80 не меняются | Unit |
| SRP-03 | Legacy Read переносится только на доказанный существующий section из learning 0003 с исходной датой, не на поздние разделы; при двух Published r=1. Нет исходного раздела →нет выдуманной отметки; неизвестное происхождение →rollback/блокер. IDs/legacy даты/generation/receipt/attempts/snapshots неизменны | Migration, PostgreSQL |
| SRP-04 | Published без разделов/полного RU/EN →400 incomplete_content, atomic rollback; expected_revision stale →409 edit_conflict. Edit/reorder сохраняют read_at; новый Published ID снимает aggregate Read/mastery, сохраняет marks/results; unpublish/republish меняют N без удаления | Admin HTTP, PostgreSQL |
| SRP-05 | TopicReading без article_body; SectionArticle только выбранный раздел и Published previous/next по position/id; SectionRead exact DTO. RU/default/EN, query validation, нет fallback; generation/reading принадлежат текущей session; GET не пишет | HTTPX/TCP |
| SRP-06 | Auth/CSRF missing/mismatch →403 без записи; invalid/Draft/mismatched topic-section →404 до body/generation; bad query/body/header →400; stale generation →409 progress_reset; 405/415/500 safe envelope. Нет revision/user_id/progress row ID/snapshot/keys/answers в JSON | HTTPX/TCP |
| SRP-07 | Legacy read N=1 делегирует section и возвращает прежний Progress/дату; N>1 всегда 403 section_read_required, даже при r=N; новый и старый POST не дают массовую отметку. Article GET дословный single/ordered multi и прежний SectionsArticle DTO сохранены | HTTPX/TCP |
| SRP-08 | Test/Practice start до всех section marks →403 section_read_required без work row, включая legacy TopicProgress/чужие marks. Practice при r=N без submitted-теста →practice_locked; любой свой submitted подходит. Старые owned GET/submit по snapshot после нового section/unpublish разрешены; 200/409 идемпотентность сохранена | PostgreSQL, HTTPX/TCP |
| SRP-09 | Reset удаляет собственные TopicSectionProgress + TopicProgress + Attempt + PracticeSubmission транзакционно, B/account/content остаются. Section IDs не удаляются; late read →409, old work IDs →404. Оба порядка гонки read/reset; повтор reset не удаляет новую отметку | PostgreSQL, HTTPX/TCP |
| SRP-10 | Оглавление/словарь не вызывают read; текущий end-marker отмечает только этот section. Active/полное пересечение/ненулевая геометрия/CSS; hidden/0x0/stale/частичный render →0 POST; visible return измеряет свежий DOM | Frontend unit, Playwright |
| SRP-11 | Held POST + RU/EN + ошибка перевода + A→B→A →один in-flight POST, результат остаётся у A, общая первая дата. Stale GET не затирает успех; ошибка POST требует явного GET без автоповтора. Reset/session loss не оживляют marker/старый ответ | Frontend unit, Playwright |
| SRP-12 | Прямой section URL, безопасный legacy hash, language/reload/Back/Forward, previous/next, aria-current, heading/LanguageSelector focus, keyboard/mobile toggle; Chromium full + Firefox/WebKit critical, 1280×900/390×844, реальные frontend/backend/временная PostgreSQL без mocks critical path, cleanup и regression Auth/Test/Practice/Progress | Playwright |

Content Admin не видит/не открывает TopicSectionProgress и не получает пользователей через PROTECT-страницу или массовый delete. Проверки выполняются прямыми Admin/learner HTTP-запросами второй роли, не только наличием permissions. Не создаются новые учебные темы в dev-БД.

Документационная приёмка QIL-042: Markdown/внутренние anchors, все fenced JSON примеры, независимые дробные формулы, DAG/уникальные номера задач, diff/secret scan и ровно согласованные документы. После разрешённого одного commit/push — все шесть CI executions completed/success для нового SHA. Старый продуктовый suite подтверждает regression текущего кода, не реализацию SRP.

## 5. Тестовые данные и изоляция

- Пользователи A и B, отдельный Content Admin в одноимённой Django-группе без superuser и отдельный технический superuser; только синтетические email/пароли. Последний не используется вместо Content Admin в проверках permissions.
- Полная Published-тема с русской и английской статьёй, словарём и пятью вопросами: три Single-choice, два Multiple-choice. Это тестовая фикстура, а не требование к размеру каждого учебного теста.
- Отдельная Draft-тема, у которой по одному удаляются обязательные переводы и поля.
- Независимые выборки для 79/80/81% в unit/API-проверках; не нужно раздувать каждый браузерный тест сотней вопросов.
- Предсказуемые ID и тексты внутри фикстур; переводы соответствуют одним логическим вопросам/вариантам.
- Раздельные cookies и browser contexts для A, B, Content Admin и технического superuser.

Для DB-тестов используется отдельная PostgreSQL/test DB. Для HTTPX нужен отдельный серверный процесс, использующий именно эту тестовую базу: транзакция тестового процесса сама по себе не изолирует записи другого процесса. Согласовать подготовку и очистку фикстур, завершение сервера и защиту от подключения к базе разработки.

API/E2E не очищают пользовательский Docker volume и не используют производственные учётные данные. Параллельный запуск допускается только после изоляции данных каждого worker; на старте последовательный запуск достаточен.

## 6. Особенности API-проверок

HTTPX работает с реально поднятым Django по HTTP. Проверка через mock transport не считается проверкой реального HTTP-контракта. Клиент сохраняет session/CSRF cookies и после login обновляет CSRF-токен.

Нужно проверять статус, тело и отсутствие нежелательных изменений БД: QIL-042 добавляет 403 section_read_required для нового Test/Practice start без всех section marks и legacy read при N>1; 400 validation_error для структуры и incomplete_answers для неполного первого submit; 403 для session/CSRF; 404 для чужого/Draft/удалённого ID; 409 attempt_already_submitted для изменённого завершённого payload, progress_reset для stale generation и reset_request_conflict для несовместимого повтора UUID. Lookup/порядок отказов и rollback проверяются по новым спецификациям.

Проверки отсутствия утечки до и после submit опираются на формы данных раздела 9 архитектуры и смысл данных. Одного поиска `is_correct` недостаточно: ключ может попасть в JSON под другим именем, вложенным списком или ошибкой. Тестовый Result имеет ровно `correct_count`, `total_count`, `percentage`; метаданные истории проверяются отдельно. Поля тестовых вопросов допустимы только до submit; внутренний snapshot и сохранённые ответы пользователя не возвращаются никогда. Новый PracticeResult содержит только verdict, но expected_answer/его производные/snapshot/submitted_answer запрещены на всех этапах по PQA-16. Bootstrap CSRF и Set-Cookie используются только по назначению и не считаются утечкой.

Для идемпотентности сравниваются ID, payload, результат, `submitted_at` и количество записей до/после повтора. Идентичный нормализованный payload даёт 200, изменённый набор ответов или язык — 409 с кодом `attempt_already_submitted`; проверки порядка ID и пустых ответов соответствуют нормализации в разделе 8.1 архитектуры. При конкуренции одинаковых отправок обе возвращают один результат; при разных payload только одна фиксируется, вторая получает 409. Невалидный payload даёт 400; проверка владельца всегда выполняется раньше выдачи сохранённого результата.

## 7. E2E и ручная приёмка

Основной целевой E2E QIL-042: регистрация → вход → оглавление → отдельные section reader/Read всех Published-разделов → выбор языка теста → Answer/Finish → результат → Practice → completion → выход/вход → сохранённые отметки. Backend-история остаётся owner-only, UI её не возвращает.

Четыре комбинации языков проверяются параметризованно; смена языка внутри попытки проверяется отдельно. Дополнительные обязательные сценарии: неуспешный тест, успешная повторная попытка, просмотр словаря без изменения прогресса и отсутствие доступа B к данным A. Для снятой с публикации темы проверяются запрет чтения/новых попыток, сохранение истории/освоения и завершение ранее начатой попытки по snapshot.

Chromium остаётся полным обязательным baseline. QIL-031 согласует дополнительно Firefox/WebKit для критического набора по разделу 4.13; они не считаются PASS без фактического запуска. Проверить основной интерфейс на desktop и узком viewport, клавиатурную навигацию, подписи полей, состояния загрузки и ошибки.

В критических E2E не подменять ответы backend заготовками. Для узкого сценария сетевого сбоя допустимо управляемое прерывание запроса, но оно не заменяет тесты реальной серверной идемпотентности.

Content Admin без superuser вручную оценивает смысл и полноту русских/английских материалов и управляет публикацией. Автоматическая проверка непустого поля не доказывает корректный перевод или учебную точность. Отдельно проверяются запреты административного доступа к User, Attempt и TopicProgress.

## 8. GitHub Actions и диагностические артефакты

Для приёмки MVP обязательны четыре именованных job из [workflow CI](../.github/workflows/ci.yml).

QIL-036 разделяет установку pip, системных зависимостей и browser binary. Matrix include задаёт job budgets: Chromium/Firefox 30 минут, WebKit 45 минут; fail-fast=false и прежние имена executions сохранены. Отдельный startup preflight выполняет setup/teardown существующих fixtures без тела теста и очищает свою БД/процессы; затем настоящие E2E используют свежую временную PostgreSQL. Coverage/full/critical и критерий шести completed/success не меняются. При timeout виден конкретный активный шаг; preflight не считается запуском E2E. [Подробности и доказательства](CROSS_BROWSER_ACCEPTANCE.md#qil-036--раздельная-установка-и-бюджет-webkit).

| Job | Минимальные обязательные проверки | Критерий успеха |
| --- | --- | --- |
| `backend_api` | Django checks и согласованность миграций; unit/integration и Pytest + HTTPX API на отдельной PostgreSQL с реальным backend. Покрываются ownership, разрешённые схемы до/после submit, 409/idempotency, Draft и Content Admin | Все проверки выполнены и успешны; API и DB-поведение не подменены mocks/SQLite |
| `frontend_unit` | Node.js согласованной версии, `npm ci` и `npm test` из `frontend`; unit-тесты API-клиента, Auth-валидации, маршрутов и состояния сессии | Все unit-тесты успешны; ненулевой exit code делает job и workflow неуспешными |
| `frontend_check_build` | TypeScript type-check и production build Vite | И проверка типов, и сборка успешны; один build без проверки типов недостаточен |
| `playwright_e2e` | Browser matrix: Chromium full, Firefox/WebKit critical; Playwright + Python + Pytest, реальный frontend/backend/PostgreSQL; оба viewport по матрице QIL-031 | Все три executions completed/success; критический путь не использует mock API |

QIL-009 подготовил три исходных job, QIL-017 добавил `frontend_unit`, QIL-018 — Auth E2E с PostgreSQL 17.11. QIL-019–QIL-022 добавили Learning/Assessment/Progress и сквозную приёмку в общий сбор `tests/e2e`. QIL-022 подтверждён [run #43428542799](https://github.com/rkcz00/qa-interview-lab/actions/runs/43428542799) для SHA `19bb5eea74ac6870f5a3f32811cdd24280f8de05`. QIL-023 добавляет безопасные JUnit для трёх тестовых jobs без изменения их состава. Все четыре job обязательны на push и pull request в `main`; отсутствующий, skipped, BLOCKED или NOT_RUN job не считается PASS. `continue-on-error` нет; локальный PASS не заменяет CI.

Workflow также поддерживает ручной запуск. Jobs выполняются на GitHub-hosted Ubuntu с правом `contents: read`. Backend и Auth E2E используют раздельные PostgreSQL service containers с временными настройками. Успешный локальный прогон подтверждает проверки в локальной среде. Результат GitHub Actions подтверждается фактическим запуском на GitHub.

GitHub Actions хранит пять компактных JUnit artifacts семь дней: backend, frontend unit и по одному на browser matrix execution Playwright. Четыре job ID дают шесть executions. После реальных тестов общий formatter строит XML только из фиксированного job ID, порядковых case IDs, counts, длительности и статусов. Движок указан в уникальном имени artifact по allowlist matrix. Имена/параметры тестов, exception/SQL/assertion diff, properties и stdout/stderr не переносятся. Raw XML/logs остаются только в `RUNNER_TEMP`; upload ограничен одним новым разрешённым XML-файлом каждого runner с ready-gate, `include-hidden-files: false` и `if-no-files-found: error`. Missing/invalid report не маскируется под PASS.

Formatter/upload выполняются после успеха или ошибки тестов, кроме cancelled; исходный ненулевой exit code сохраняет failure job. Успешный run создаёт пять необходимых XML с учётом browser matrix; build не создаёт artifact. Startup raw log также не публикуется. Screenshot/trace/HAR/video/HTML и auth state сейчас не публикуются: безопасная универсальная очистка не реализована. Допустимый fallback на сбое — обезличенный JUnit. Будущий media-upload допускается только после отдельной проверки очистки и с `if: failure()`; сырой trace с session/CSRF запрещён. Подробная политика, результаты аудита и ограничения — в [CI_REPORTS.md](CI_REPORTS.md).

Ошибка обязательного теста должна давать ненулевой exit code и неуспешный job. Публикация JUnit сама по себе не меняет статус job. Автоматические повторы не должны скрывать первоначальное падение; flaky-тест разбирается, а не отключается без объяснения.

QIL-039 дополняет обезличенный JUnit [failure-only summary](CI_REPORTS.md#qil-039--безопасный-playwright-failure-summary): browser, существующий стабильный nodeid без параметров, allowlisted exception class, repo-relative tests file:line и failed/errors. Synthetic-тесты обязаны доказать отсутствие message/traceback/locals/URL/cookies/headers/CSRF/password/token/env/absolute paths, сохранение exit code, корректность timeout/multiple/setup/collection и ограниченного cleanup. Summary выводится через отдельный sanitizer в Step Summary/job log, не в artifact; при success шаг skipped. Общий JUnit policy/retention=7, fixtures и browser matrix сохраняются. Реальная browser failure допустима как доказательство работы диагностики, но итог самого CI остаётся FAIL.

## 9. Definition of Done задачи

- Выполнены критерии приёмки конкретной задачи и относящиеся требования PRD.
- Добавлены или обновлены необходимые положительные, негативные и регрессионные проверки по риску.
- Релевантные доступные проверки фактически выполнены; причины `NOT_RUN`/`BLOCKED` указаны.
- Нет известных дефектов, нарушающих безопасность, оценивание или сохранность пользовательских данных.
- Документация отражает фактическое состояние; невыполненные проверки не названы успешными.
- Отчёт содержит результат и ограничения; перехода к следующей задаче без указания пользователя нет.

## 10. Приёмка MVP

Покрыты FR-01–FR-13 и NFR-01–NFR-03, критические сценарии и все четыре языковые комбинации успешны. Подтверждены ownership, permissions Content Admin и отсутствие выдачи ключей/snapshot до и после submit. История, прогресс и освоение переживают повторный вход и снятие публикации; изменённый повтор submit отклоняется с 409, а начатая до Draft попытка завершается по своему snapshot.

Пройдены обязательные jobs GitHub Actions, выполнена ручная проверка учебного контента и Admin. Неразрешённые дефекты и ограничения перечислены в отчёте. Публичное размещение требует отдельной задачи и проверки настроек публичного окружения.

Нагрузочные SLO и автоматический deploy не объявляются критериями, пока они не согласованы. Согласованная дополнительная браузерная матрица QIL-031 описана в разделе 4.13; более широкая OS/device-матрица отдельно не утверждена. Это не препятствует выполнению описанных функциональных и security-проверок.

## 11. Проверка документации QIL-001

- Существуют ровно шесть согласованных документов; исходный код, зависимости и Git-метаданные не созданы.
- В Markdown проверены заголовки, блоки кода, таблицы и внутренние ссылки.
- Правила Single-choice/Multiple-choice, порог 80%, отметка чтения и языки совпадают в PRD, архитектуре и QA-стратегии.
- Каждое требование имеет запланированные QA-проверки и задачи backlog.
- Backlog не включает реализацию возможностей вне MVP и не помечает приложение готовым.

Это структурная и содержательная проверка документации. Она не заменяет запуск приложения, браузерный рендер Markdown или автоматические тесты продукта. Фактические результаты проверки QIL-001 отражаются в итоговом отчёте Codex.

## 12. Источники по инструментам

- [Playwright Python: Pytest и параметры диагностических артефактов](https://playwright.dev/python/docs/test-runners).
- [GitHub Actions — хранение артефактов workflow](https://docs.github.com/en/actions/tutorials/store-and-share-data).
- [DRF: особенности SessionAuthentication и CSRF](https://www.django-rest-framework.org/api-guide/authentication/#sessionauthentication).
