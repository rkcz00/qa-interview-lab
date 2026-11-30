# Soft Neutral UI — QIL-048

Основание — утверждённые пользователем Editorial Study Room A (QIL-046) и финальный Soft Neutral preview (QIL-047). Это перенос согласованного оформления в рабочий React UI. Временный макет и его синтетические API-ответы не входят в production-код.

## Палитра и типографика

Единый источник — [tokens.css](../frontend/src/tokens.css); применение — [styles.css](../frontend/src/styles.css).

| Назначение | Значение |
| --- | --- |
| Фон / поверхность | `#f5f7fa` / `#fcfdfe` |
| Основной / вторичный текст | `#2d353d` / `#56636f` |
| Accent / hover / мягкая заливка | `#356b78` / `#2d5d69` / `#e7eff2` |
| Focus / граница контрола | `#3b698b` / `#788b98` |
| Error: текст / фон | `#983d4a` / `#faedf0` |
| Success: текст / фон | `#30664f` / `#eaf3ee` |
| Warning: текст / фон | `#704e83` / `#f1edf7` |

Шрифты локальные: интерфейс и статья `Segoe UI, Arial, sans-serif`; editorial-заголовки `Georgia, Times New Roman, serif`. Внешние шрифты и зависимости не добавляются. Статья сохраняет согласованные 20 px / 1.85 / 57ch, на mobile — 18 px / 1.8. Текст API и переносы строк не преобразуются. Spacing — 4/8/12/16/20/24/32/40/48 px; rail 252 px, основная колонка до 970 px. Это размеры согласованного preview, а не прежней синей темы QIL-027.

## Экраны и доступность

Login/register используют editorial-вступление и форму без ссылки «На главную». Learner AppShell содержит боковую навигацию, Published-темы, текущие разделы reader, серверный прогресс и logout. На mobile основное меню открывается кнопкой «Меню», оглавление reader — отдельной кнопкой. Оглавление существует в одном экземпляре DOM; `aria-expanded`, `aria-controls` и `aria-current` связывают состояние и ссылки.

Оглавление темы и отдельные `/topics/{id}/sections/{sid}` сохранены. Previous/next находятся перед текстом: переход не требует прокрутки к end-marker и не создаёт лишнюю Read-отметку. Test/Answer/Finish, три агрегата результата, Practice, Progress/reset используют общие кнопки, поверхности и сообщения. Keyboard focus заголовков подчёркнут, без прямоугольной рамки. Поля, ссылки и кнопки сохраняют контур 3 px с отступом 4 px. Reduced motion отключает вращение loading-индикатора. Error обозначается текстом и `alert`, success/info — текстом и `status`; цвет не является единственным сигналом. Disabled и busy различаются семантикой и курсором.

## Practice: совместимость с будущими коллекциями

[collection.ts](../frontend/src/practice/collection.ts) задаёт внутренние `PracticeTask[]` и `PracticeSubmission[]`. Существующий GET preview / GET submission адаптируется в пустой массив или массив из одного реального объекта. Карточки получают исходный `task_id`, detail выбирает точный `submission_id` маршрута. Один ответ API не дублируется для имитации нескольких задач.

Первый релиз по-прежнему разрешает одну задачу на тему; start адресует Topic. UI запрещает неоднозначный start коллекции. Настоящий список задач, выбор task при start, новая cardinality БД, права, snapshots и согласованные маршруты требуют отдельного backend milestone **PMLT**, до его утверждения NOT_IMPLEMENTED. Новые API здесь не выдумываются. SubmissionStore, ownership, CSRF, повторы, 409, restart и delete остаются прежними. Published Practice участвует в completion по [PROGRESS_SPEC](PROGRESS_SPEC.md), но не в mastery.

## Проверки

- Unit: точные tokens, контраст текста ≥4.5:1, focus/границ ≥3:1, отсутствие внешних шрифтов; пустые/одиночные коллекции, исходные ID, запрет неоднозначного start/detail.
- [test_soft_neutral.py](../tests/e2e/test_soft_neutral.py): реальные frontend/Django/временная PostgreSQL; Auth/session, каталог, reader RU/EN, keyboard underline, focus после Answer, три агрегата, одна реальная Practice, оба verdict, Progress/reset dialog. Размеры 1280×900 / 390×844; `cross_browser` включает Chromium/Firefox/WebKit.
- Прежние visual/focus/section/reset/Practice сценарии сохранены. Mobile-навигация открывается реальным контролом, без force-click скрытых ссылок.
- Опциональные локальные снимки публичного синтетического контента разрешены только `QIL_SOFT_NEUTRAL_VISUAL_DIR` внутри `.cache/qil048-*`. Формы с паролями, cookies и auth state не снимаются. CI эти снимки не создаёт и не загружает; [CI_REPORTS](CI_REPORTS.md) не изменён.

Локальная проверка 30 ноября 2026 года — PASS: 312 frontend unit; 545 backend/HTTPX и 46 подтестов; миграции, Django checks, pip check, type-check/build и проверка публичной password policy. Полный Chromium — 169 PASS, Firefox/WebKit critical suite — по 87 PASS, без пропусков и ошибок teardown. Изолированные БД и процессы очищены штатными fixtures. До полных прогонов исправлены навигация рядом с end-marker, mobile menu visibility и Firefox focus underline; проверки Read/фокуса сохранены. WebKit округляет line-height до 1/64 px, поэтому DOM-проверка допускает менее 0.02 px при точных CSS tokens.

Markdown/локальные ссылки, diff и secret scan проходят; неизменённый YAML blob подтверждён успешным GitHub Actions baseline. Результат CI нового точного SHA фиксируется в отчёте после публикации и не подменяется baseline. Проверка контраста и клавиатуры не является полной сертификацией WCAG. Backend/API, миграции, формулы, mastery/reset, Answer/Finish и RU/EN-логика не изменяются. Dev-БД не используется тестами; migration guard и verified provenance временной БД сохранены.
