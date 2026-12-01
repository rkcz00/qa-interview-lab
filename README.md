# QA Interview Lab

QIL-049 добавляет необязательные [вопросы для интервьюера](docs/INTERVIEWER_QUESTIONS.md): отдельный контент темы RU/EN для устного обсуждения с репетитором, без ответов и оценивания. Сворачиваемый блок после Practice имеет независимый язык, копирование обычного нумерованного текста и доступный ручной fallback. Content Admin сохраняет полную пару переводов атомарно по revision; демо-тема автоматически не дополняется.

QIL-048 переносит утверждённый Soft Neutral / Editorial Study Room в рабочий UI: фон `#f5f7fa`, текст `#2d353d`, accent `#356b78`, статья Segoe UI, подчёркнутый keyboard focus заголовков и видимый контур контролов. Общие Auth/learner-экраны, desktop-rail и мобильное меню описаны в [Soft Neutral UI](docs/SOFT_NEUTRAL_UI.md). Внутренние коллекции Practice адаптируют один текущий ресурс без изменения API и правила «одна задача на тему»; настоящий multi-task backend остаётся отдельным milestone.

QIL-043 реализует [backend section progress и provenance](docs/SECTION_PROGRESS_BACKEND.md): TopicSectionProgress, 30*r/N за чтение, динамические Read/mastery, 403 section_read_required для нового Test/Practice start до полного Read и reset по generation. Legacy multi-section POST не даёт массовую отметку. Миграция старой даты требует подтверждённого исходного раздела learning 0003 и останавливается без доказательства; dev-БД автоматически не меняется. QIL-044 заменяет длинный reader отдельными страницами: `/topics/{id}` — оглавление, `/topics/{id}/sections/{sid}` — один раздел. Общий реестр чтения сохраняет pending при RU/EN и переходах между страницами; после ошибки POST нужны явный GET и отдельный повтор. Сквозная приёмка остаётся QIL-045; [утверждённый контракт](docs/TOPIC_SECTIONS_SPEC.md).

QIL-041 добавляет многочастные темы: TopicSection/Translation, безопасный перенос прежней статьи в первый раздел, sections GET и совместимую сборку legacy Article. Исторический reader QIL-041 показывал все Published-разделы вместе; QIL-044 заменяет его отдельными страницами, сохраняя legacy Article API. Content Admin получает 13 контентных моделей; learner data остаётся закрытой. Новые темы/демо JSON не добавляются и dev-БД автоматически не меняется. [Контракт и фактические проверки](docs/TOPIC_SECTIONS_SPEC.md#7-реализация-и-проверки-qil-041).

QA Interview Lab — учебное веб-приложение для подготовки Middle/Senior QA Engineers к техническим собеседованиям на русском и английском языках.

Вторая цель проекта — портфолио с проверяемыми примерами работы с Codex, Python, React, PostgreSQL, Pytest, Playwright, Docker и GitHub Actions.

## Текущий статус

QIL-039 добавляет безопасную Playwright failure-диагностику: только browser, стабильное имя теста без параметров, exception class, относительный tests source:line и counts. Полные сообщения, traceback, значения и окружение не публикуются. Локально прошли 25 synthetic unit/integration tests; YAML/Bash/Markdown/diff/secret scan — PASS. Прежние JUnit/matrix/exit codes сохранены, продуктовый код не меняется. CI точного SHA проверяется после единственного push; это не исправление assertions QIL-038. [Формат и границы](docs/CI_REPORTS.md#qil-039--безопасный-playwright-failure-summary).

QIL-038 — Answer/Finish: локальное подтверждение каждого вопроса, Finish только после всех подтверждений на последнем вопросе и серверный `400 incomplete_answers` для неполного первого submit. Базовая версия `c77ff7f` принята: [все шесть CI executions](https://github.com/rkcz00/qa-interview-lab/actions/runs/45400397751). Уточнение ручного сценария: Answer сразу открывает следующий вопрос и переводит focus на его заголовок; без выбора показывает ошибку, последний Answer не отправляет HTTP, double click не пропускает вопрос. Локально PASS: 258 frontend unit, 435 backend-тестов и 22 подтеста, полный suite по 135 E2E в каждом из Chromium/Firefox/WebKit, checks/миграции/pip/type-check/build и cleanup. Два общих E2E helpers с отдельного согласия пользователя учитывают HTTP 304, сохраняя отдельную строгую проверку 200 и DOM. Backend/API, scoring, Practice и progress/reset в уточнении не меняются. [Объём и фактические проверки](docs/ANSWER_FINISH.md); CI нового SHA проверяется после единственного push.

QIL-035 — Progress/reset UI: /progress и общий sidebar используют серверный completion, показывают статусы статьи/теста/практики и отдельное mastery. Добавлен доступный confirmation dialog, reset 200 + последующий GET, сохранение прежних цифр при ошибках и безопасный повтор по исходной квитанции. Локально PASS: 251 frontend unit, 404 backend/HTTPX и 22 подтеста, 127 Chromium и по 42 Firefox/WebKit, checks/миграции/pip, type-check/build и cleanup. [Подробный отчёт UI](docs/COMPLETION_UI.md); CI точного SHA — в итоговом отчёте публикации. Backend/API, миграции и зависимости сохранены. Answer/Finish и incomplete_answers исключены из QIL-035 и реализуются отдельно в QIL-038.

QIL-034 реализует backend completion progress/reset и необходимую совместимость API-клиента. Новый GET вычисляет 30/70 или 30/35/35 независимо от mastery; семь записывающих POST защищены generation и общей блокировкой пользователя. Reset удаляет только собственные учебные записи атомарно. Локально PASS: 404 backend/HTTPX и 22 подтеста, 231 frontend unit, 105 Chromium и по 20 Firefox/WebKit, Django/миграции/pip, type-check/build и cleanup. В серверном этапе QIL-034 визуальный UI не менялся; последующая реализация описана в QIL-035 выше. CI точного SHA фиксируется в отчёте публикации; [границы и проверки backend](docs/COMPLETION_BACKEND.md). Answer/Finish вынесен в QIL-038; базовые sections позднее реализованы в QIL-041, отдельный reader/section progress планируются в QIL-043/QIL-044.

QIL-031: для Playwright Python 1.65.0 добавлен выбор движка через `--qil-browser`, по умолчанию Chromium. Локальная приёмка окончательной версии — PASS: Chromium full 103, Firefox critical 18, WebKit critical 18; backend 332 и 22 подтеста, frontend unit 211, type-check/build, Django/миграции/pip и cleanup. В CI четыре job ID сохранены, `playwright_e2e` раскрывается в три matrix executions с отдельными безопасными JUnit. Firefox 159.0 и WebKit 27.2 установлены только в проектный кэш, Chromium повторно не устанавливался. CI точного SHA фиксируется в отчёте публикации. [Объём, команды и границы](docs/CROSS_BROWSER_ACCEPTANCE.md).

QIL-030 / замечания ручного просмотра: добавлены красное выделение неверного результата и «Пройти заново» с новым submission ID, пустым ответом и сохранением прежнего результата. Отдельное удаление результата требует подтверждения. Пользователь одобрил правки. Проверки Codex — PASS: 211 frontend unit, type-check/build и 16 Practice/smoke E2E на временной PostgreSQL. Backend/API и зависимости сохранены. На этапе локальной проверки commit/push не выполнялись; итог CI точного SHA фиксируется в отчёте публикации. [Поведение и проверки](docs/PRACTICE_UI.md).

QIL-030: реализован Practice UI по [спецификации](docs/PRACTICE_SPEC.md): preview/start, RU/EN, текстовый ответ, submit/verdict, просмотр/удаление собственной работы, безопасные повторы и ошибки. Полная локальная приёмка подтверждена ручным прогоном: npm ci, 332 backend/HTTPX-теста и 22 подтеста, 198 frontend unit, 96 Playwright, Django/миграции/pip, type-check/build и cleanup — PASS. Сохранение несохранённого ответа при отмене Back защищено регрессией. Проверенные файлы совпадают с текущей версией; backend, миграции, зависимости, .env и пользовательские untracked-скрипты сохранены. Результат CI точного SHA проверяется после публикации и фиксируется в отчёте задачи. [Описание и файл полной проверки](docs/PRACTICE_UI.md).

QIL-029: серверная часть объективной практики реализована по [PRACTICE_SPEC](docs/PRACTICE_SPEC.md): четыре модели, additive-миграция, пять API-операций, нормализация, immutable snapshot и Content Admin для 11 моделей. Полный ручной прогон пользователя — PASS: 332 backend/HTTPX-теста и 22 подтеста, 171 frontend unit, type-check/build, 87 Playwright, Django/миграции/pip check и cleanup. Совпадение проверенной версии файлов подтверждено; результат CI точного SHA фиксируется после публикации в отчёте задачи. Ограничение Docker/PostgreSQL API из Codex сохраняется и не подменяется ручным доказательством. Runner и разделение Codex/manual evidence — в [PRACTICE_BACKEND](docs/PRACTICE_BACKEND.md). Practice UI в этот этап не входит.

QIL-027 / уточнения ручной приёмки от 18 ноября 2026 года: вход перед главной, каталог и сквозное левое меню тем, автоматическое чтение при появлении конца статьи и общий прогресс по освоенным Published-темам реализованы локально. История скрыта из UI, серверные результаты и API сохранены. Локальная регрессия — PASS: 151 frontend unit, 227 backend/HTTPX и 22 подтеста, 79 уникальных E2E-сценариев в отдельных прогонах, type-check/build, Django/миграции/pip. Компоновка проверена на 1280×900 и 390×844; процент обновляется без reload и потери фокуса. Повторная пользовательская приёмка ожидается. Commit/push не выполнялись; CI рабочих изменений — NOT_RUN. Текущие правила — в [frontend/README.md](frontend/README.md#общий-прогресс-и-меню--qil-027--ручная-приёмка).

QIL-027: локальная приёмка общих стилей и состояний — PASS: 152 frontend unit, 227 backend/HTTPX-тестов и 22 подтеста, 73 Playwright, type-check/build, Django/миграции/pip и cleanup. Общие design tokens и Button/Notice/LoadingState/EmptyState объединяют Auth, Learning, Assessment и Progress. Длинная статья сохраняет текст API, читаемую ширину и переносы без горизонтального переполнения. Проверены основные маршруты и состояния на 1280×900 и 390×844; фокус, `aria-current`, Back/Forward и независимые языки QIL-026 сохранены. Backend/API, зависимости и демо-контент не менялись. Правила — в [frontend/README.md](frontend/README.md#общие-стили-и-состояния--qil-027). CI точного SHA фиксируется в отчёте после разрешённой публикации.

QIL-026: локальная приёмка полировки фокуса и learner-навигации — PASS: 137 frontend unit, 227 backend/HTTPX-тестов и 22 подтеста, 65 Playwright, type-check/build, Django/миграции/pip и cleanup. Переключатель языка сохраняет фокус, текущий вопрос и ответы; новая страница фокусирует h1 один раз, промежуточный loading не сбрасывает это правило. AppShell объединяет темы, прогресс, аккаунт и logout; результат показывает разрешённое название темы и переходы к статье/прогрессу отдельно от трёх агрегатов. Backend/API, палитра и типографическая шкала сохранены. Правила — в [frontend/README.md](frontend/README.md#фокус-и-навигация--qil-026). Результат CI относится к точному SHA и фиксируется в отчёте после разрешённой публикации.

QIL-024: техническая локальная приёмка — PASS: 227 backend/HTTPX-тестов, 130 frontend unit, 60 Playwright, Django/миграции/pip, type-check/build и cleanup. Подготовлены [демонстрационная тема RU/EN и явный загрузчик](docs/DEMO_CONTENT.md), добавлен сквозной [редакторский сценарий](docs/CONTENT_ADMIN_ACCEPTANCE.md). Он создаёт контент через настоящий Content Admin и проверяет его в learner UI на отдельной PostgreSQL. 16 ноября 2026 года пользователь согласовал вводную RU/EN демо-тему и пять парных редакционных уточнений. Приведённые результаты регрессии относятся к версии до текстовых правок; DB/E2E/CI для этой редакции повторно не запускались. Dev-БД не заполняется автоматически.

QIL-023 опубликован: [run #43434926130](https://github.com/rkcz00/qa-interview-lab/actions/runs/43434926130), SHA `b9ae51c2e66f36a548f02e2abe946bcafe5ce65d`, все четыре jobs — PASS. Через REST API проверены три ZIP, каждый только с `junit.xml`, срок хранения семь дней; лишних файлов и обнаруженных секретов нет.

QIL-023: локальная приёмка безопасных CI-отчётов — PASS. Для backend, frontend unit и Playwright добавлен общий formatter JUnit: публикуются только ограниченные метаданные, без сырых ошибок/логов и browser recordings. Пройдены 130 frontend unit, 221 backend-тест и 22 подтеста, 59 Playwright, type-check/build и проверки formatter. Приложение, API, тесты и зависимости сохранены. Публикация подтверждена выше; политика — в [CI_REPORTS.md](docs/CI_REPORTS.md).

QIL-022: сквозная приёмка Auth/Learning/Assessment/Progress и все четыре CI jobs — PASS в [run #43428542799](https://github.com/rkcz00/qa-interview-lab/actions/runs/43428542799), SHA `19bb5eea74ac6870f5a3f32811cdd24280f8de05`. Локально пройдены 59 Playwright, 130 frontend unit, 221 backend-тест и 22 подтеста. Матрица — в [отчёте приёмки](docs/MVP_ACCEPTANCE.md).

QIL-021 опубликован; все четыре jobs подтверждены через GitHub REST API в [run #43205889191, attempt 2](https://github.com/rkcz00/qa-interview-lab/actions/runs/43205889191) для SHA `a36e705816a7ef355abca9752a97fcc26af59fb7`. Повтор был отдельно разрешён после отказа отмены завершённой первой попытки.

QIL-020 опубликован и подтверждён [GitHub Actions run #43198463146](https://github.com/rkcz00/qa-interview-lab/actions/runs/43198463146) для SHA `b3fa54c672eb3e8438ef137c364c3cdda239d11a`: все четыре job успешны.

QIL-019/B опубликован и подтверждён [GitHub Actions run #43181500158](https://github.com/rkcz00/qa-interview-lab/actions/runs/43181500158): все четыре job успешны для SHA `e7faf6fa57cb30fe4e618bbecd9a9f6178feb1bd`.

Далее приведены исторические результаты подготовки QIL-003.

QIL-003 / Этап A: создан минимальный каркас Django/DRF и React/TypeScript/Vite, custom User и начальная миграция, Compose-конфигурация PostgreSQL и локальные настройки. Git-репозитория и CI pipeline пока нет.

В этапе A проверены Django checks, пять Unit-тестов User без DB, согласованность файлов моделей/миграций, HTTP-ответ backend через WSGI без базы, HTTP-ответ Vite, TypeScript и production build. Каркас не является готовым MVP.

QIL-003 / Этап B: ручной прогон пользователем в обычном PowerShell подтверждён переданным выводом: Compose, миграции, полный Pytest (7 тестов и 5 подтестов), HTTP 200 и `pip check` успешны; PostgreSQL оставлен healthy. Docker CLI 29.9.2 и Compose 5.6.1 найдены по стандартному пути пользовательской установки, context — `desktop-linux`. В Codex Docker API ранее вернул `permission denied` для `dockerDesktopLinuxEngine`: `DOCKER_API_BLOCKED`. Ограничение не обходилось.

QIL-003 / Этап C: пользователь сохранил действующие секреты через `save-local-env.py` в локальный `.env`, без ротации пароля PostgreSQL. Проверены обязательные ключи, несекретные значения шаблона, загрузка настроек Django из файла, Django checks и `pip check`. В этом этапе Docker не вызывался.

Описанные ниже функции являются требованиями к будущему приложению. Наличие документации не означает, что функции уже реализованы или протестированы.

## Возможности MVP

- Регистрация и вход по уникальному email и паролю; Django sessions и CSRF-защита.
- Каталог опубликованных тем, статья и словарь терминов для каждой темы.
- Независимый выбор русского или английского языка статьи и тестирования.
- Вопросы Single-choice и Multiple-choice с проверкой на backend.
- Результат теста, повторные попытки и сохранённые сервером результаты; история скрыта в UI.
- Автоматическая отметка статьи при появлении её конца на экране и сохранение прогресса между входами.
- Управление контентом и публикацией через Django Admin.

## Ключевые правила

- Multiple-choice засчитывается только при выборе полного и точного набора правильных вариантов; частичных баллов нет.
- До отправки попытки пользовательский API не раскрывает правильные ответы. После отправки результат доступен только владельцу попытки.
- Тема освоена, если статья отмечена прочитанной и есть хотя бы одна завершённая попытка с результатом не ниже 80%.
- Порог проверяется по точному отношению числа верных ответов к числу вопросов, до округления процента для отображения.
- Прогресс общий для обоих языков. Переключение языка не меняет идентификаторы вопросов и вариантов, результаты или отметку «Прочитано».
- Изучение словаря не влияет на освоение темы.
- Для публикации обязательны полноценные русская и английская версии статьи, вопросов, вариантов ответа и словаря. Неполная тема остаётся в Draft.
- Пароли хешируются штатными средствами Django. Пользовательский API не предоставляет доступ к чужому прогрессу и попыткам.

## Технологический стек

| Область | Решение |
| --- | --- |
| Frontend | React + TypeScript + Vite |
| Backend | Python + Django + Django REST Framework |
| База данных | PostgreSQL |
| Управление контентом | Django Admin |
| API-тесты | Python + Pytest + HTTPX |
| E2E-тесты | Playwright + Python + Pytest |
| Локальная инфраструктура | Docker + Docker Compose |
| CI/CD | GitHub Actions |

Архитектура — модульный монолит в одном репозитории: один Django backend с внутренними модулями, один React frontend и одна PostgreSQL.

Каркас использует Python 3.14.2, Django 5.2.19 LTS, DRF 3.18.3, psycopg 3.3.8; Node.js 24.22.2, npm.cmd 11.19.1, React 19.3.1, TypeScript 7.0.2, Vite 8.3.6. В Compose выбран официальный образ `postgres:17.11`; запуск подтверждён ручным прогоном этапа B. Выбор Django LTS и поддержки Python проверен по [документации Django](https://docs.djangoproject.com/en/5.2/releases/5.2/) и [требованиям DRF](https://www.django-rest-framework.org/). Frontend основан на [официальном React/TypeScript-шаблоне Vite](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts).

Прямые зависимости backend перечислены в `backend/requirements.txt`, разрешённые версии — в `backend/requirements.lock`. Зависимости frontend фиксируются в `frontend/package.json` и `frontend/package-lock.json`. Python-пакеты находятся только в `.venv`, Node-пакеты — только во `frontend/node_modules`. `psycopg[binary]` позволяет подключаться к PostgreSQL без установки компилятора и системного клиента PostgreSQL.

QA-зависимости: Pytest 9.1.1, pytest-django 4.14.0 и HTTPX 0.28.1. `backend/requirements-dev.txt` добавляет их поверх locked runtime, а `backend/requirements-dev.lock` фиксирует полное окружение разработки.

## Документация

| Документ | Что в нём искать |
| --- | --- |
| [PRD](docs/PRD.md) | Сценарии, границы MVP, требования и критерии приёмки |
| [Архитектура](docs/ARCHITECTURE.md) | Решения, модель данных и первоначальный контракт API |
| [QA-стратегия](docs/QA_STRATEGY.md) | Уровни тестирования, риски, тестовые данные и критерии выпуска |
| [Backlog](docs/BACKLOG.md) | Небольшие задачи, зависимости и ожидаемые проверки |
| [Правила Codex](AGENTS.md) | Порядок работы, объяснения и необходимые разрешения |

PRD определяет поведение продукта; архитектура объясняет его реализацию; QA-стратегия определяет доказательства корректности; backlog задаёт последовательность работ. Если документы расходятся, противоречие нужно устранить, а не выбирать удобную версию молча.

## Структура проекта

```text
QA Interview Lab/
├── README.md
├── AGENTS.md
├── docs/                         # PRD, архитектура, QA-стратегия, backlog
├── backend/
│   ├── manage.py                 # Команды Django
│   ├── config/                   # Настройки, URL, WSGI/ASGI
│   ├── apps/accounts/            # Custom User, manager, миграция и проверки
│   ├── requirements.txt
│   ├── requirements.lock
│   ├── requirements-dev.txt
│   └── requirements-dev.lock
├── frontend/
│   ├── src/                      # Стартовая страница, Auth/Learning/Assessment/Progress и API-клиент
│   ├── package.json
│   └── package-lock.json
├── compose.yaml                  # Только PostgreSQL
├── check-integration.ps1          # Ручной интеграционный прогон
├── save-local-env.py              # Сохранение действующих секретов без вывода
├── .env.example                  # Шаблон без секретов
└── .gitignore
```

Статусы в документах QIL-001 описывают этап проектирования. Текущий пользовательский этап QIL-003 отличается по объёму от одноимённой задачи backlog: частично подготовлены результаты QIL-004, QIL-005 и QIL-016, но эти задачи целиком не приняты и их статусы не изменены.

## Как начать работу с Codex

1. Прочитайте PRD и открытые вопросы в конце документа.
2. Выберите одну задачу из backlog и явно задайте её границы. Для последующих интеграционных прогонов PostgreSQL нужен доступный Docker API; ручной прогон этапа B уже подтверждён.
3. Попросите Codex показать план, границы задачи и проверки результата.
4. Отдельно согласуйте необходимые установки и изменения окружения. Разрешение на документацию их не включает.
5. После выполнения изучите отчёт и результаты проверок. Следующая задача начинается только по вашему указанию.

Пример запроса: «Начни только анализ QIL-002. Проверь доступные инструменты, предложи версии и объясни зависимости. Ничего не устанавливай».

## Локальное окружение и команды

Все команды ниже выполняются из корня проекта, кроме блоков с явным `Set-Location`. В Windows используйте `npm.cmd`, чтобы не менять ExecutionPolicy из-за `npm.ps1`. Активация `.venv` не нужна: Python вызывается по пути к проектному окружению.

### Зависимости

В текущей рабочей папке `.venv` и `frontend/node_modules` уже созданы. При повторной подготовке окружения сначала убедитесь, что `python --version` показывает выбранную ветку Python 3.14. Если команда ведёт на WindowsApps alias, используйте полный путь к уже установленному Python; PATH и aliases автоматически не меняйте.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.lock
Set-Location frontend
npm.cmd ci
Set-Location ..
```

Стандартная команда `python -m venv` через alias в среде Codex не проверена: при создании окружения использован фактический путь к Python 3.14.2. На первом запуске `ensurepip` получил отказ в доступе к TEMP sandbox; подготовка завершена с временным каталогом внутри `.cache`, без изменения системных переменных. Команды повторной установки приведены для воспроизведения, а не как отдельный выполненный clean-install тест.

### Локальные секреты

В текущей рабочей папке `.env` уже создан пользователем в этапе C. Он содержит настройки из `.env.example` и секреты, перенесённые из PowerShell успешного интеграционного прогона. Повторно генерировать пароль существующей PostgreSQL не нужно: новое значение в файле не меняет пароль уже инициализированной базы.

Для сохранения действующих переменных из прежнего PowerShell используется файл ниже. Если `.env` существует, он только проверяет обязательные ключи и не перезаписывает файл. Если пароль отсутствует в процессе, создание останавливается; новый пароль PostgreSQL автоматически не генерируется.

```powershell
.\.venv\Scripts\python.exe .\save-local-env.py
```

Установленный Python 3.14.2 не поддерживает ранее ошибочно указанный `--env-file`. Django получает настройки из переменных процесса; `.env` автоматически читает Compose, но не текущие настройки Django. Дополнительный dotenv-пакет не устанавливался. Vite не получает секреты backend. Не публикуйте заполненный `.env` или раскрытую Compose-конфигурацию.

### Загрузка настроек в новый PowerShell

Один раз в каждом новом окне, из корня проекта, загрузите простой формат `KEY=value`, создаваемый `save-local-env.py`. Этот блок не печатает значения и устанавливает только переменные проекта в текущем процессе, без изменения PATH или системных настроек:

```powershell
Get-Content -LiteralPath '.env' -Encoding UTF8 | ForEach-Object {
    if ($_ -match '^(DJANGO_[A-Z0-9_]+|POSTGRES_[A-Z0-9_]+)=(.*)$') {
        [System.Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
    }
}
```

### Доступные проверки

После загрузки `.env` в текущий PowerShell:

```powershell
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py test apps.accounts.tests.test_user
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
Set-Location frontend
npm.cmd run build
npm.cmd run dev
```

Первые проверки и сборка выполнены в этапе A с временными значениями секретов в памяти. В ручном этапе B проверены PostgreSQL, миграции и полный набор тестов; в этапе C Django checks проверены с загрузкой сохранённого `.env`. Пять Unit-тестов не обращаются к DB; сохранение User в них подменено. Они прошли и через runner Django, и через Pytest с плагином Django. Frontend открывается на `http://127.0.0.1:5173`; `Ctrl+C` останавливает dev server. HTTP-проверка подтвердила выдачу страницы и преобразованного React-модуля, браузерный рендер не проверялся.

После загрузки локального `.env` Unit-тесты запускаются из корня проекта:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/apps/accounts/tests/test_user.py -q
```

Для полного прогона дождитесь готовности PostgreSQL и выполните `.\.venv\Scripts\python.exe -m pytest -q` из корня проекта. Pytest создаёт отдельную базу `test_qil006_<uuid>` на каждый прогон и проверяет её удаление. Фикстура `api_client` запускает Django в отдельном процессе на свободном loopback-порту. HTTPX проверяет существующий маршрут `/` через TCP. После теста фикстура закрывает клиент и процесс до очистки данных.

### Запуск с PostgreSQL — в среде с доступом к Docker API

Docker Desktop уже подтверждён пользователем; его переустановка не требуется. Следующие команды выполняются из среды с доступом к Docker API после загрузки `.env`; в Codex запуск контейнера заблокирован. Обычный `docker compose config` раскрывает подставленные значения: для валидации используйте `--quiet`, не публикуйте секреты.

```powershell
docker compose config --quiet
docker compose up -d --wait postgres
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

Корень backend возвращает статическую строку `QA Interview Lab backend`, без DB и пользовательских данных. Обычный `runserver` сначала проверяет миграции и требует доступной PostgreSQL. Успешный HTTP smoke через WSGI без DB не означает успешного запуска полной связки.

После готовности PostgreSQL выполните в другом терминале интеграционные проверки, предварительно загрузив в нём `.env`:

```powershell
.\.venv\Scripts\python.exe backend\manage.py test apps.accounts.tests.test_user_database
```

Они создают отдельную тестовую базу `POSTGRES_TEST_DB`, проверяют login и DB-уникальность при обходе `save()`. Имя тестовой базы не должно совпадать с базой разработки. Эти проверки и применение миграции подтверждены ручным прогоном этапа B. SQLite не используется. Volume PostgreSQL сохраняется; его удаление в инструкции не включено.

### Что уже заложено в backend

- `AUTH_USER_MODEL = accounts.User` задан до начальной миграции; `USERNAME_FIELD = email`, поля username нет.
- Email обрезается по краям и приводится к нижнему регистру; точки и `+suffix` сохраняются. В миграции есть обычная уникальность email и функциональное ограничение `Lower(Trim(email))`.
- Пароли обрабатываются штатными средствами Django. DRF использует только SessionAuthentication и требует входа по умолчанию; middleware CSRF подключён.
- Session cookie — HttpOnly/SameSite=Lax, срок 14 дней. Secure для session/CSRF включён при `DJANGO_DEBUG=false`; локальный HTTP использует `DJANGO_DEBUG=true`. Это локальные настройки, не принятая конфигурация публичного deploy.
- Технический Django Admin доступен по `/admin/` после применения миграций. Штатная команда `createsuperuser` создаёт администратора с email для входа.
- Vite проксирует `/api` на backend с сохранением Host/Origin. `GET /api/v1/auth/csrf/` выдаёт CSRF cookie и токен. Гостевой `POST /api/v1/auth/register/` принимает email и пароль с CSRF cookie и `X-CSRFToken`, создаёт аккаунт и возвращает его публичные поля.
- `POST /api/v1/auth/login/` создаёт Django-сессию по email и паролю. После входа получите актуальный CSRF-токен через bootstrap. `GET /api/v1/auth/me/` возвращает публичные поля текущего пользователя. `POST /api/v1/auth/logout/` принимает `{}` с CSRF и инвалидирует сессию.

## Проверки в GitHub Actions

[Workflow CI](.github/workflows/ci.yml) настроен на push в `main`, pull request в `main` и ручной запуск. `backend_api` применяет миграции в отдельной PostgreSQL 17.11 и запускает backend/API-тесты. `frontend_unit` использует Node.js 24.22.2, `npm ci` и тот же Node test/glob, что в `npm test`, с JUnit reporter; `frontend_check_build` — `npm run build`. `playwright_e2e` использует production-сборку, реальный Django и свою PostgreSQL в каждой browser matrix cell: Chromium собирает всю папку E2E, Firefox/WebKit — набор `cross_browser`; дополнительно сверяется политика пароля с Django. Четыре job ID дают шесть обязательных executions; каждый должен завершиться успешно, ошибки не подавляются. Публикуются пять обезличенных JUnit с хранением семь дней: backend, frontend unit и по одному на движок; build artifact не создаёт. Raw XML/logs, screenshots/trace/video/HTML и окружение не публикуются. Политика и компромисс диагностики — в [CI_REPORTS.md](docs/CI_REPORTS.md). CI проверяется для точного SHA после разрешённой публикации. Команды локального выбора движка — в [приёмке QIL-031](docs/CROSS_BROWSER_ACCEPTANCE.md).

Для полного локального браузерного прогона нужны пакеты из `backend/requirements-dev.lock`, собранный frontend, работающая PostgreSQL и согласованный браузер Playwright в `.venv/ms-playwright` из QIL-016. Предварительно загрузите существующий `.env` в процесс PowerShell по инструкции выше; новые секреты не требуются. Установка браузеров согласуется отдельно. Из корня проекта:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path '.venv\ms-playwright').Path
.\.venv\Scripts\python.exe -B frontend/tools/check_password_policy.py
.\.venv\Scripts\python.exe -m pytest -c tests/e2e/pytest.ini tests/e2e -q
```

Auth/Learning/Assessment/Progress E2E создаёт собственную случайную базу, применяет миграции, запускает Django и Vite preview на свободных loopback-портах. После прогона закрываются browser contexts, оба процесса и только созданная тестовая база. Fixture удаляет лишь свой контент, попытки и отметки; dev-данные не используются. Отдельный smoke без Django/PostgreSQL: укажите `tests/e2e/test_frontend_smoke.py` вместо папки.

## Как проверить Auth UI вручную

После запуска PostgreSQL и backend на `127.0.0.1:8000` откройте `http://127.0.0.1:5173/`: без сессии появится вход. При необходимости зарегистрируйтесь; регистрация не выполняет auto-login. После входа откроется каталог на `/`. Через меню откройте аккаунт `/session`, проверьте reload и «Выйти». Поля поддерживают Tab/Enter и блокируются на время отправки; `next`/`returnTo` не используются.

Интерфейс MVP русский, без переключателя языка UI; RU/EN учебных материалов и тестирования остаются независимыми. Пароль регистрации проверяется по текущей политике Django, при входе — только заполненность. Клиент использует общий CSRF bootstrap и Django sessions, без хранения пароля/токенов в Web Storage. Подробности слоёв, обработки ошибок и тестов — в [frontend/README.md](frontend/README.md).

## Как проверить Learning UI вручную

Текущий QIL-044 использует отдельные страницы по [контракту reader/Read](docs/TOPIC_SECTIONS_SPEC.md#4-reader-и-read). Для ручного просмотра нужна отдельно подготовленная БД с применёнными миграциями и подтверждённой [provenance](docs/SECTION_PROGRESS_BACKEND.md). В QIL-044 проверяется только временная PostgreSQL; dev-БД не запрашивается и не мигрируется, migration guard не обходится. Новая ручная сквозная приёмка остаётся QIL-045.

После запуска backend/frontend в подготовленном окружении откройте `http://127.0.0.1:5173/topics`. Если вы гость, войдите — приложение откроет главную `/` с каталогом. При отсутствии опубликованных тем показано пустое состояние. Published-тема открывает оглавление `/topics/{id}` без тел статьи. Выберите раздел: reader `/topics/{id}/sections/{section_id}` показывает только его текст и previous/next. Переключите «Язык материала» на English, проверьте reload и Back/Forward. Общий словарь доступен под оглавлением и reader и следует языку материала; интерфейс остаётся русским.

Дочитайте текущий раздел: когда его конец полностью виден в активной вкладке, общая RU/EN-отметка раздела сохранится автоматически. Короткий полностью видимый раздел может сохраниться без scroll; оглавление не создаёт отметок. После всех Published-разделов появляется Topic Read и открывается допуск нового теста/Practice; до этого backend возвращает `403 section_read_required`. Проверьте первую дату после reload и смены языка. При ошибке сети/CSRF нужны явная проверка через GET и, если отметка отсутствует, отдельный повтор сохранения; автоматического повтора POST нет. После login всегда открывается главная, без `next`/`returnTo`.

## Как проверить Assessment UI вручную

Прочитайте все Published-разделы темы и нажмите «Пройти тест». Выберите язык теста отдельно от статьи и нажмите «Начать тест». Выбирайте варианты, переходите между вопросами, смените язык — выбор и номер вопроса сохранятся. После отправки будут показаны только число верных ответов, число вопросов и серверный процент. Обновление завершённой попытки возвращает тот же результат.

Прямой `/attempts/{id}` загружает существующую собственную попытку. Reload незавершённой попытки сбрасывает неотправленный выбор: API его не хранит. При потере ответа submit UI сначала проверяет результат через GET; явный повтор отправляет тот же payload. При потере ответа start UI предупреждает: новый явный запуск может создать ещё одну незавершённую попытку. Локальные действия пользователя сохраняются в dev-БД; автоматические E2E работают в отдельной очищаемой базе. Подробности — в [frontend README](frontend/README.md).

## Как проверить Progress UI вручную

Откройте `http://127.0.0.1:5173/progress` после входа. Общий процент берётся из серверного completion-progress: среднее completion Published-тем, mastery показывается отдельно. У нового пользователя — 0%; без Published-тем — 0% и пустое состояние. Статья даёт 30*r/N за прочитанные Published-разделы, успешный тест —70% без Practice либо 35% с ней, correct Practice —ещё 35%. Полный Read/mastery требуют всех текущих Published-разделов; новый раздел сохраняет прежние отметки и меняет агрегат. [Формулы](docs/PROGRESS_SPEC.md#2-формулы-и-изменяемый-набор-activity).

Проверьте reload, Back/Forward и новый вход. История и подробная статистика попыток скрыты из UI. Сервер сохраняет прежние результаты, snapshot и отметки; снятая с публикации тема исключается из общего процента. В целевом QIL-042 mastery зависит от всех текущих Published-разделов и может временно сниматься при добавлении раздела без удаления данных. Сохранённый результат остаётся доступен по собственному прямому URL `/attempts/{id}`.

## Демонстрационная тема и Content Admin

[DEMO_CONTENT.md](docs/DEMO_CONTENT.md) содержит описание учебной темы, безопасную явную команду загрузки и порядок публикации через Content Admin. Загрузчик создаёт только новую полную Draft-тему без аккаунтов и секретов, отклоняет повтор с тем же названием и ничего не публикует автоматически. [Матрица QIL-024](docs/CONTENT_ADMIN_ACCEPTANCE.md) описывает реальные Admin/learner-проверки, временную PostgreSQL и ограничения. Не используйте технического superuser вместо Content Admin при приёмке прав.

## Что находится за пределами MVP

Практические задания, открытые вопросы, повторение сложных тем, подтверждение email и восстановление пароля. Для них нет задач реализации в текущем MVP backlog.

Публичный хостинг и автоматический deploy пока не выбраны. GitHub Actions в MVP обеспечивает сборку и проверки; стратегия развёртывания согласуется отдельно.

## Ограничения и решения перед разработкой

Версии инструментов и русский UI MVP согласованы. Английский UI отложен; материалы и тестирование двуязычны. Сквозная приёмка QIL-022 описана в [отчёте](docs/MVP_ACCEPTANCE.md), редакторская — в [матрице QIL-024](docs/CONTENT_ADMIN_ACCEPTANCE.md), политика CI-артефактов — в [CI_REPORTS.md](docs/CI_REPORTS.md). Демо-набор подготовлен, но автоматический успех не заменяет человеческую оценку смысла и качества переводов перед публичным использованием. Полный перечень продуктовых вопросов находится в PRD.
