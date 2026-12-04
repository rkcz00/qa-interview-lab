# Вопросы для интервьюера — QIL-049

## Назначение и границы

Отдельный необязательный контент темы для устного обсуждения с репетитором английского. Интервьюер может зачитать вопрос без технической подготовки. Нет эталонов, подсказок для оценивания, ответов Learner, submission, проверки или результатов. Вопросы не являются Assessment Question или PracticeTask и не входят в completion/mastery, Read или reset.

У темы допустимо 0, 1 или несколько вопросов, в том числе без Practice. Модели относятся к learning:

| Модель | Поля и ограничения |
| --- | --- |
| InterviewerQuestion | id, FK topic CASCADE, position >= 1; стабильный порядок position, затем id; родитель неизменяем |
| InterviewerQuestionTranslation | id, FK question CASCADE, language ru/en, text; UNIQUE(question, language), отложенная до конца транзакции; родитель неизменяем |

У вопроса нет собственного статуса: доступ определяется Topic. Draft может содержать незавершённые переводы; Published требует для каждого существующего вопроса обе непустые RU/EN-локализации. Ноль вопросов допустим и не мешает публикации. Backend проверяет структуру, редактор — смысловое соответствие и формулировку для неспециалиста.

## Контентная запись и миграция

Публичные ORM save/delete требуют expected_revision Topic; bulk/update/delete QuerySet запрещены. Используется существующая операция edit_topics с блокировкой корня, проверкой ревизии и общей проверкой публикации. Устаревшая ревизия → 409 edit_conflict, неполный итог Published → 400 incomplete_content с откатом всех строк, ревизии и Admin log. Полная правка Published разрешена. Порядок меняется полем position; совпадения разрешены, порядок при них задаёт id.

Admin-форма вопроса сохраняет родителя и RU/EN inline-переводы в одной операции; ревизия увеличивается один раз. Вход в операцию выполняется только после валидации всех форм, выход — после сохранения переводов, внутри транзакции Django Admin. Невалидная форма не увеличивает revision. Отдельная форма перевода тоже использует expected_revision. Полностью удалить вопрос можно; удаление единственного перевода Published откатывается. Parent IDs и inline ID не могут обойти блокировку нужного Topic.

Content Admin получает стандартные view/add/change/delete для двух новых моделей: всего 15 контентных моделей. Права User, Group, Attempt, TopicProgress, TopicSectionProgress, PracticeSubmission и UserProgressState не добавляются. Superuser не заменяет проверку роли.

Миграция learning.0004_interviewer_questions только создаёт новые таблицы/ограничения. Существующие темы, RU/EN, snapshots, попытки, даты и прогресс сохраняются; начальный список вопросов пуст. Демо JSON и production loader не меняются, автоматического заполнения dev-БД нет.

## Learner API

Единственный новый endpoint: `GET /api/v1/topics/{topic_id}/interviewer-questions/?language=ru|en`.

- Сессия обязательна, как для каталога. Read, submitted-тест и Practice не требуются.
- Только Published Topic; Draft/unpublish, отсутствующий или некорректный ID → тот же 404 not_found.
- По умолчанию language=ru; fallback нет. Другие параметры, повтор language, пустой или неподдерживаемый язык → 400 validation_error. Проверка сессии и существования Published предшествует проверке query.
- Ответ 200: обычный envelope data; отсутствие вопросов — questions=[], а не 404.
- Поля data: topic_id (строка ID), title (название темы на запрошенном языке), language, questions (массив).
- Поля элемента questions: question_id (строка ID), position (целое >=1), text (полный текст выбранного языка). ID вопроса общий для RU/EN; порядок position/id задаёт сервер.
- В ответе нет revision, статуса, владельца, правильности, ключей, snapshot и данных попыток. Нет пагинации и нового записывающего learner endpoint.

Пример пустого результата:

```json
{"data":{"topic_id":"12","title":"Название темы","language":"ru","questions":[]}}
```

Точные существующие ошибки:

| Условие | Статус / error.code / error.message |
| --- | --- |
| Нет сессии | 403 / authentication_required / Authentication is required. |
| Draft, unpublish, missing, неверный ID | 404 / not_found / Topic not found. |
| Неверные query | 400 / validation_error / Invalid query parameters. |
| Метод кроме GET при прошедшем CSRF | 405 / method_not_allowed / Method not allowed.; Allow: GET |

GET использует credentials: include, не требует CSRF и ничего не записывает. Unsafe-запрос без CSRF по-прежнему может быть отклонён middleware до 405. Ошибки имеют общий envelope error. Параметр user_id не поддерживается: этот API выдаёт общий контент и не выбирает пользовательские записи. После edit следующий GET возвращает актуальные тексты; после unpublish новый GET — 404. Истории и snapshot устных вопросов не существует.

## UI и копирование

Блок «Вопросы для интервьюера» расположен после Practice в оглавлении темы и section reader; если Practice отсутствует — после теста. Список из нуля вопросов скрыт. Первичная загрузка не создаёт пустую карточку; ошибка загрузки имеет безопасный текст и явную кнопку повтора.

По умолчанию native details свёрнут; summary открывается/закрывается Enter/Space и сохраняет видимый focus. Внутри — собственный переключатель ru/en, по умолчанию ru, без связи с языками материала, теста или Practice. Выбор языка и раскрытие хранятся в памяти текущего Learning UI с привязкой к Topic/owner и сохраняются при смене языка материала; reload/новое открытие приложения возвращают значения по умолчанию. Новых URL query и Web Storage нет. Быстрая смена языка отбрасывает запоздалый GET; язык/Topic ответа проверяются до показа и копирования.

Тексты выводятся обычным React text, без HTML/Markdown исполнения. Soft Neutral, heading/control focus, reduced motion и responsive layout сохранены. Смена перевода сохраняет DOM/focus LanguageSelector; загрузка не показывает старой локализации под новым языком.

Кнопка «Скопировать вопросы» — единственный путь к navigator.clipboard.writeText. Формат plain text: название темы на выбранном языке, пустая строка, нумерованные от 1 вопросы в серверном порядке, пустая строка между вопросами. Тексты сохраняются, ID/position и русский UI в экспорт не добавляются. Раскрытие, загрузка, смена языка и навигация не копируют автоматически. Во время операции кнопка busy/disabled; второй вызов не создаёт второй write.

Успех объявляется текстом «Вопросы скопированы.» через status. При отказе или отсутствии clipboard API показаны безопасное сообщение, read-only textarea с полным текстом и кнопка «Выделить текст». Поле фокусируется и выделяется для ручного копирования; обход разрешений через execCommand не используется. Повтор write возможен только новым нажатием. Исключения, тексты clipboard, пароли и токены не логируются; старая операция не восстанавливает экран после invalidate/session loss.

Действия блока не создают отметок и попыток. В reader обычное достижение конца статьи по-прежнему может вызвать section Read; это существующее автопрочтение, а не вес или результат устных вопросов.

## Тестовые данные и приёмка

Примеры автоматической UI/Admin-приёмки находятся в [тестовом JSON](../tests/fixtures/interviewer_questions.json). Test-only seed вызывается явно только для принадлежащих fixture тем во временной PostgreSQL. После отдельной редакторской вычитки утверждены [восемь демо-вопросов](DEMO_INTERVIEWER_QUESTIONS.json); их [явный импорт QIL-052](INTERVIEWER_IMPORT.md) отделён от test seed и исходного demo loader. 4 декабря эти восемь вопросов добавлены к локальной Published демо-теме только ручным CLI после проверенного backup/restore. Автоматического дополнения dev-темы нет; её статья, тест и Practice не изменяются.

| Проверка | Доказательство |
| --- | --- |
| 0/1/3, стабильный tie-порядок, одинаковые ID RU/EN | DB и реальные HTTPX/TCP; E2E |
| Полнота Published, атомарное добавление/правка, rollback, stale/concurrent 409 | Модели и реальные Admin HTTPX формы, два редактора |
| Уникальность, язык/position, immutable parent и сохранность старых данных | PostgreSQL constraints и migration test |
| Только 15 контентных моделей, отсутствие прав на learner data | Точный allowlist и прямые Admin-запросы |
| Auth, Draft/missing/unpublish, точные схемы/ошибки, отсутствие прогресса | HTTPX и frontend runtime decoders |
| Скрытый пустой блок, disclosure, независимый язык, keyboard/focus | Playwright на 1280×900/390×844, Chromium/Firefox/WebKit |
| Копирование только по кнопке, нумерация, double copy, отказ/fallback | Frontend unit и E2E; clipboard boundary подменяется в тесте, HTTP остаётся реальным |
| Regression и cleanup | Полный backend/frontend, полный Chromium + critical Firefox/WebKit по действующей CI-стратегии; временные БД/процессы очищаются |

Локальный regression 1 декабря 2026 года: 570 backend-тестов и 46 subtests, 340 frontend unit, type-check/build, миграции/Django/pip — PASS. Полный Chromium: 189 E2E; critical Firefox/WebKit: по 107. В каждом движке прошли все 16 новых сценариев, без ошибок и пропусков. CI точного SHA проверяется после публикации, а не выводится из локальных результатов.

Нативные разрешения clipboard и человеческая оценка вопросов остаются частью ручной приёмки. Автоматические тесты не перезаписывают системный буфер пользователя. В CI сохраняются прежние safe JUnit/failure summaries; trace/video/HTML и новые media artifacts не добавляются.
