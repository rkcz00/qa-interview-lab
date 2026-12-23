# Темы и подтемы подготовки QA Engineer

Структура подтверждена пользователем 22 декабря 2026 года. Формулировки вопросов остаются исследовательским черновиком. [Обзор](README.md) · [Все вопросы](QUESTIONS.md) · [Источники](SOURCES.md)

Направление — контейнер будущего учебного материала, а не одна статья. Разбиение на конкретные Topic/Section и объём статей утверждаются отдельно. Подтемы здесь — исследовательская группировка.

| ID | Направление | Вопросов | Старый план |
|---|---|---:|---|
| [CORE-T01](#core-t01) | Основы тестирования и жизненный цикл | 10 | C01 |
| [CORE-T02](#core-t02) | Требования, тест-дизайн и покрытие рисков | 14 | C02 |
| [CORE-T03](#core-t03) | Тестовые документы, дефекты и метрики | 10 | C02 |
| [CORE-T04](#core-t04) | Web, HTTP, сеть и браузер | 12 | C03 |
| [CORE-T05](#core-t05) | API, контракты и права доступа | 16 | C03 |
| [CORE-T06](#core-t06) | SQL, PostgreSQL и проверка данных | 16 | C04 |
| [CORE-T07](#core-t07) | Архитектура и асинхронные интеграции | 8 | C03 |
| [CORE-T08](#core-t08) | Git и совместная работа с кодом | 10 | C09 |
| [CORE-T09](#core-t09) | Linux, Docker и тестовое окружение | 8 | C09 |
| [CORE-T10](#core-t10) | CI/CD, диагностика и надёжность проверок | 10 | C09 |
| [CORE-T11](#core-t11) | Производительность, безопасность и доступность | 10 | C01, C03, C09 |
| [CORE-T12](#core-t12) | Стратегия, рабочие ситуации и разговор на интервью | 8 | C01, C02, C09 |
| [AUT-T01](#aut-t01) | Python Core: основы языка, коллекции, функции и файлы | 19 | C05 |
| [AUT-T02](#aut-t02) | ООП и инженерные приёмы Python | 17 | C06 |
| [AUT-T03](#aut-t03) | Организация тестов в pytest | 19 | C07 |
| [AUT-T04](#aut-t04) | Playwright для Python | 22 | C08 |

## Последовательность

Сначала основы/тест-дизайн и Web/API; SQL и Git можно изучать параллельно. В автоматизации: принятые Python 1/2 → ООП и инженерные приёмы → pytest → Playwright Python. Linux/Docker, диагностика и CI связывают эти знания в рабочий процесс.
Архитектура сообщений, конкурентность, расширенная диагностика и часть нефункциональных проверок отмечены как deeper. Зависимости ниже — предложение порядка изучения, не ограничения интерфейса приложения.

## Сопоставление со старым планом

Сравнение относится к [архиву v4](../CURRICULUM_PLAN_v4_ARCHIVE.md). [Действующий план v5](../CURRICULUM_PLAN.md) использует структуру ниже.

Сохранены все девять направлений C01–C09: базовые C01/C02 уточнены; Web/API C03 разделён с асинхронными интеграциями; SQL C04 сохранён; C05–C08 раскрыты через Python/ООП/pytest/Playwright; широкий C09 разделён на Git, окружение, CI, характеристики качества и интервью-сценарии.
Материалы прежних Python 1 и Python 2 составляют одну тему Python Core. ООП и pytest остаются отдельными будущими направлениями.
Нативный mobile остаётся возможной будущей веткой. В текущую автоматизацию другие языки и инструменты не включены.

## CORE-T01

**Основы тестирования и жизненный цикл** / Testing foundations and the development lifecycle

Вопросы: **10**; core: **10**; deeper: **0**.
Предпосылки: нет обязательных зависимостей в этом каталоге.

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Цели и принципы | Goals and principles | [CORE-Q001](QUESTIONS.md#core-q001), [CORE-Q002](QUESTIONS.md#core-q002), [CORE-Q003](QUESTIONS.md#core-q003) |
| SDLC и работа команды | SDLC and teamwork | [CORE-Q004](QUESTIONS.md#core-q004), [CORE-Q005](QUESTIONS.md#core-q005), [CORE-Q006](QUESTIONS.md#core-q006), [CORE-Q010](QUESTIONS.md#core-q010) |
| Уровни и виды проверок | Test levels and types | [CORE-Q007](QUESTIONS.md#core-q007), [CORE-Q008](QUESTIONS.md#core-q008), [CORE-Q009](QUESTIONS.md#core-q009) |

## CORE-T02

**Требования, тест-дизайн и покрытие рисков** / Requirements, test design and risk coverage

Вопросы: **14**; core: **13**; deeper: **1**.
Предпосылки: [CORE-T01](#core-t01).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Требования и ожидаемый результат | Requirements and expected results | [CORE-Q011](QUESTIONS.md#core-q011), [CORE-Q012](QUESTIONS.md#core-q012), [CORE-Q013](QUESTIONS.md#core-q013), [CORE-Q014](QUESTIONS.md#core-q014) |
| Техники тест-дизайна | Test-design techniques | [CORE-Q015](QUESTIONS.md#core-q015), [CORE-Q016](QUESTIONS.md#core-q016), [CORE-Q017](QUESTIONS.md#core-q017), [CORE-Q018](QUESTIONS.md#core-q018), [CORE-Q019](QUESTIONS.md#core-q019), [CORE-Q020](QUESTIONS.md#core-q020), [CORE-Q021](QUESTIONS.md#core-q021), [CORE-Q022](QUESTIONS.md#core-q022) |
| Приоритеты и покрытие | Priorities and coverage | [CORE-Q023](QUESTIONS.md#core-q023), [CORE-Q024](QUESTIONS.md#core-q024) |

## CORE-T03

**Тестовые документы, дефекты и метрики** / Test documentation, defects and metrics

Вопросы: **10**; core: **9**; deeper: **1**.
Предпосылки: [CORE-T01](#core-t01), [CORE-T02](#core-t02).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Артефакты | Artifacts | [CORE-Q025](QUESTIONS.md#core-q025), [CORE-Q026](QUESTIONS.md#core-q026), [CORE-Q027](QUESTIONS.md#core-q027) |
| Работа с дефектами | Defect management | [CORE-Q028](QUESTIONS.md#core-q028), [CORE-Q029](QUESTIONS.md#core-q029), [CORE-Q030](QUESTIONS.md#core-q030), [CORE-Q031](QUESTIONS.md#core-q031) |
| Метрики и отчётность | Metrics and reporting | [CORE-Q032](QUESTIONS.md#core-q032), [CORE-Q033](QUESTIONS.md#core-q033), [CORE-Q034](QUESTIONS.md#core-q034) |

## CORE-T04

**Web, HTTP, сеть и браузер** / Web, HTTP, networking and the browser

Вопросы: **12**; core: **10**; deeper: **2**.
Предпосылки: [CORE-T01](#core-t01).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Сеть и клиент-сервер | Networking and client-server systems | [CORE-Q035](QUESTIONS.md#core-q035), [CORE-Q036](QUESTIONS.md#core-q036), [CORE-Q037](QUESTIONS.md#core-q037) |
| HTTP | HTTP | [CORE-Q038](QUESTIONS.md#core-q038), [CORE-Q039](QUESTIONS.md#core-q039), [CORE-Q040](QUESTIONS.md#core-q040), [CORE-Q041](QUESTIONS.md#core-q041) |
| Браузер и диагностика | Browser behaviour and diagnosis | [CORE-Q042](QUESTIONS.md#core-q042), [CORE-Q043](QUESTIONS.md#core-q043), [CORE-Q044](QUESTIONS.md#core-q044), [CORE-Q045](QUESTIONS.md#core-q045), [CORE-Q046](QUESTIONS.md#core-q046) |

## CORE-T05

**API, контракты и права доступа** / APIs, contracts and access control

Вопросы: **16**; core: **13**; deeper: **3**.
Предпосылки: [CORE-T02](#core-t02), [CORE-T04](#core-t04).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Контракт и архитектура API | API contracts and architecture | [CORE-Q047](QUESTIONS.md#core-q047), [CORE-Q048](QUESTIONS.md#core-q048), [CORE-Q049](QUESTIONS.md#core-q049), [CORE-Q050](QUESTIONS.md#core-q050) |
| Данные и валидация | Data and validation | [CORE-Q051](QUESTIONS.md#core-q051), [CORE-Q052](QUESTIONS.md#core-q052), [CORE-Q053](QUESTIONS.md#core-q053) |
| Сессии и права | Sessions and permissions | [CORE-Q054](QUESTIONS.md#core-q054), [CORE-Q055](QUESTIONS.md#core-q055), [CORE-Q056](QUESTIONS.md#core-q056), [CORE-Q057](QUESTIONS.md#core-q057) |
| Устойчивость | Resilience | [CORE-Q058](QUESTIONS.md#core-q058), [CORE-Q059](QUESTIONS.md#core-q059), [CORE-Q060](QUESTIONS.md#core-q060), [CORE-Q061](QUESTIONS.md#core-q061), [CORE-Q062](QUESTIONS.md#core-q062) |

## CORE-T06

**SQL, PostgreSQL и проверка данных** / SQL, PostgreSQL and data validation

Вопросы: **16**; core: **12**; deeper: **4**.
Предпосылки: [CORE-T02](#core-t02).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Выборка | Queries | [CORE-Q063](QUESTIONS.md#core-q063), [CORE-Q064](QUESTIONS.md#core-q064), [CORE-Q065](QUESTIONS.md#core-q065), [CORE-Q066](QUESTIONS.md#core-q066) |
| JOIN | Joins | [CORE-Q067](QUESTIONS.md#core-q067), [CORE-Q068](QUESTIONS.md#core-q068), [CORE-Q069](QUESTIONS.md#core-q069) |
| Агрегация | Aggregation | [CORE-Q070](QUESTIONS.md#core-q070), [CORE-Q071](QUESTIONS.md#core-q071) |
| Изменение данных | Data modification | [CORE-Q072](QUESTIONS.md#core-q072), [CORE-Q073](QUESTIONS.md#core-q073) |
| Схема | Schema | [CORE-Q074](QUESTIONS.md#core-q074), [CORE-Q075](QUESTIONS.md#core-q075) |
| Транзакции | Transactions | [CORE-Q076](QUESTIONS.md#core-q076), [CORE-Q077](QUESTIONS.md#core-q077) |
| Производительность | Performance | [CORE-Q078](QUESTIONS.md#core-q078) |

## CORE-T07

**Архитектура и асинхронные интеграции** / Architecture and asynchronous integrations

Вопросы: **8**; core: **2**; deeper: **6**.
Предпосылки: [CORE-T05](#core-t05), [CORE-T06](#core-t06).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Границы системы | System boundaries | [CORE-Q079](QUESTIONS.md#core-q079), [CORE-Q080](QUESTIONS.md#core-q080) |
| Доставка сообщений | Message delivery | [CORE-Q081](QUESTIONS.md#core-q081), [CORE-Q082](QUESTIONS.md#core-q082), [CORE-Q083](QUESTIONS.md#core-q083) |
| Согласованность | Consistency | [CORE-Q084](QUESTIONS.md#core-q084), [CORE-Q085](QUESTIONS.md#core-q085), [CORE-Q086](QUESTIONS.md#core-q086) |

## CORE-T08

**Git и совместная работа с кодом** / Git and collaborative development

Вопросы: **10**; core: **9**; deeper: **1**.
Предпосылки: нет обязательных зависимостей в этом каталоге.

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Рабочее дерево и индекс | Working tree and index | [CORE-Q087](QUESTIONS.md#core-q087), [CORE-Q088](QUESTIONS.md#core-q088), [CORE-Q089](QUESTIONS.md#core-q089) |
| Ветки и интеграция | Branches and integration | [CORE-Q090](QUESTIONS.md#core-q090), [CORE-Q091](QUESTIONS.md#core-q091), [CORE-Q092](QUESTIONS.md#core-q092) |
| Восстановление | Recovery | [CORE-Q093](QUESTIONS.md#core-q093), [CORE-Q094](QUESTIONS.md#core-q094) |
| Командная работа | Collaboration | [CORE-Q095](QUESTIONS.md#core-q095), [CORE-Q096](QUESTIONS.md#core-q096) |

## CORE-T09

**Linux, Docker и тестовое окружение** / Linux, Docker and test environments

Вопросы: **8**; core: **7**; deeper: **1**.
Предпосылки: [CORE-T04](#core-t04).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Linux и процессы | Linux and processes | [CORE-Q097](QUESTIONS.md#core-q097), [CORE-Q098](QUESTIONS.md#core-q098), [CORE-Q099](QUESTIONS.md#core-q099) |
| Контейнеры | Containers | [CORE-Q100](QUESTIONS.md#core-q100), [CORE-Q101](QUESTIONS.md#core-q101), [CORE-Q102](QUESTIONS.md#core-q102) |
| Готовность окружения | Environment readiness | [CORE-Q103](QUESTIONS.md#core-q103), [CORE-Q104](QUESTIONS.md#core-q104) |

## CORE-T10

**CI/CD, диагностика и надёжность проверок** / CI/CD, diagnosis and trustworthy checks

Вопросы: **10**; core: **8**; deeper: **2**.
Предпосылки: [CORE-T08](#core-t08), [CORE-T09](#core-t09).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Pipeline | Pipeline | [CORE-Q105](QUESTIONS.md#core-q105), [CORE-Q106](QUESTIONS.md#core-q106), [CORE-Q107](QUESTIONS.md#core-q107) |
| Диагностика | Diagnosis | [CORE-Q108](QUESTIONS.md#core-q108), [CORE-Q109](QUESTIONS.md#core-q109), [CORE-Q110](QUESTIONS.md#core-q110), [CORE-Q111](QUESTIONS.md#core-q111) |
| Доверие к проверкам | Trustworthy checks | [CORE-Q112](QUESTIONS.md#core-q112), [CORE-Q113](QUESTIONS.md#core-q113), [CORE-Q114](QUESTIONS.md#core-q114) |

## CORE-T11

**Производительность, безопасность и доступность** / Performance, security and accessibility

Вопросы: **10**; core: **6**; deeper: **4**.
Предпосылки: [CORE-T04](#core-t04), [CORE-T05](#core-t05).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Производительность | Performance | [CORE-Q115](QUESTIONS.md#core-q115), [CORE-Q116](QUESTIONS.md#core-q116), [CORE-Q117](QUESTIONS.md#core-q117), [CORE-Q118](QUESTIONS.md#core-q118) |
| Защитные проверки | Defensive checks | [CORE-Q119](QUESTIONS.md#core-q119), [CORE-Q120](QUESTIONS.md#core-q120) |
| Доступность | Accessibility | [CORE-Q121](QUESTIONS.md#core-q121), [CORE-Q122](QUESTIONS.md#core-q122) |
| Совместимость и локализация | Compatibility and localisation | [CORE-Q123](QUESTIONS.md#core-q123), [CORE-Q124](QUESTIONS.md#core-q124) |

## CORE-T12

**Стратегия, рабочие ситуации и разговор на интервью** / Strategy, workplace scenarios and interview discussion

Вопросы: **8**; core: **7**; deeper: **1**.
Предпосылки: [CORE-T01](#core-t01), [CORE-T02](#core-t02), [CORE-T03](#core-t03), [CORE-T05](#core-t05), [CORE-T10](#core-t10).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Решения по риску | Risk-based decisions | [CORE-Q125](QUESTIONS.md#core-q125), [CORE-Q126](QUESTIONS.md#core-q126), [CORE-Q127](QUESTIONS.md#core-q127), [CORE-Q128](QUESTIONS.md#core-q128) |
| Взаимодействие и опыт | Collaboration and experience | [CORE-Q129](QUESTIONS.md#core-q129), [CORE-Q130](QUESTIONS.md#core-q130), [CORE-Q131](QUESTIONS.md#core-q131), [CORE-Q132](QUESTIONS.md#core-q132) |

## AUT-T01

**Python Core: основы языка, коллекции, функции и файлы** / Python Core: language foundations, collections, functions and files

Вопросы: **19**; core: **12**; deeper: **7**.
Предпосылки: нет обязательных зависимостей в этом каталоге.

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Значения и управление потоком | Values and control flow | [AUT-Q001](QUESTIONS.md#aut-q001), [AUT-Q002](QUESTIONS.md#aut-q002), [AUT-Q003](QUESTIONS.md#aut-q003), [AUT-Q004](QUESTIONS.md#aut-q004) |
| Коллекции и общие ссылки | Collections and shared references | [AUT-Q005](QUESTIONS.md#aut-q005), [AUT-Q006](QUESTIONS.md#aut-q006), [AUT-Q007](QUESTIONS.md#aut-q007), [AUT-Q008](QUESTIONS.md#aut-q008), [AUT-Q009](QUESTIONS.md#aut-q009), [AUT-Q010](QUESTIONS.md#aut-q010) |
| Вызовы и обработка последовательностей | Calls and sequence processing | [AUT-Q011](QUESTIONS.md#aut-q011), [AUT-Q012](QUESTIONS.md#aut-q012), [AUT-Q013](QUESTIONS.md#aut-q013), [AUT-Q014](QUESTIONS.md#aut-q014), [AUT-Q015](QUESTIONS.md#aut-q015), [AUT-Q016](QUESTIONS.md#aut-q016) |
| Текст, байты и файлы | Text, bytes and files | [AUT-Q017](QUESTIONS.md#aut-q017), [AUT-Q018](QUESTIONS.md#aut-q018), [AUT-Q019](QUESTIONS.md#aut-q019) |

Прежние Python 1 и Python 2 объединены в Python Core с шестью отдельными разделами. Историческая сверка 19 вопросов сохранена в [карте покрытия](PYTHON_COVERAGE.md). Актуальная редакция дополнительно проверена по [41 пункту основ](../../content/courses/python_core/editorial/READINESS.md); в приложении 103 вопроса, 35 задач и 22 термина.

## AUT-T02

**ООП и инженерные приёмы Python** / Object-oriented design and Python engineering

Вопросы: **17**; core: **9**; deeper: **8**.
Предпосылки: [AUT-T01](#aut-t01).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Объекты, состояние и методы | Objects, state and methods | [AUT-Q020](QUESTIONS.md#aut-q020), [AUT-Q021](QUESTIONS.md#aut-q021), [AUT-Q022](QUESTIONS.md#aut-q022), [AUT-Q023](QUESTIONS.md#aut-q023), [AUT-Q024](QUESTIONS.md#aut-q024) |
| Наследование и композиция | Inheritance and composition | [AUT-Q025](QUESTIONS.md#aut-q025), [AUT-Q026](QUESTIONS.md#aut-q026), [AUT-Q027](QUESTIONS.md#aut-q027) |
| Типы и модели данных | Types and data models | [AUT-Q028](QUESTIONS.md#aut-q028), [AUT-Q029](QUESTIONS.md#aut-q029) |
| Ошибки и управление ресурсами | Errors and resource management | [AUT-Q030](QUESTIONS.md#aut-q030), [AUT-Q031](QUESTIONS.md#aut-q031), [AUT-Q032](QUESTIONS.md#aut-q032) |
| Импорт, итераторы и обёртки | Imports, iterators and wrappers | [AUT-Q033](QUESTIONS.md#aut-q033), [AUT-Q034](QUESTIONS.md#aut-q034), [AUT-Q035](QUESTIONS.md#aut-q035), [AUT-Q036](QUESTIONS.md#aut-q036) |

## AUT-T03

**Организация тестов в pytest** / Structuring tests with pytest

Вопросы: **19**; core: **12**; deeper: **7**.
Предпосылки: [AUT-T01](#aut-t01).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Сбор и результаты проверок | Collection and assertions | [AUT-Q037](QUESTIONS.md#aut-q037), [AUT-Q038](QUESTIONS.md#aut-q038), [AUT-Q039](QUESTIONS.md#aut-q039) |
| Фикстуры, зависимости и очистка | Fixtures, dependencies and cleanup | [AUT-Q040](QUESTIONS.md#aut-q040), [AUT-Q041](QUESTIONS.md#aut-q041), [AUT-Q042](QUESTIONS.md#aut-q042), [AUT-Q043](QUESTIONS.md#aut-q043), [AUT-Q044](QUESTIONS.md#aut-q044), [AUT-Q045](QUESTIONS.md#aut-q045), [AUT-Q046](QUESTIONS.md#aut-q046), [AUT-Q047](QUESTIONS.md#aut-q047) |
| Наборы данных и метки | Data sets and marks | [AUT-Q048](QUESTIONS.md#aut-q048), [AUT-Q049](QUESTIONS.md#aut-q049), [AUT-Q050](QUESTIONS.md#aut-q050), [AUT-Q051](QUESTIONS.md#aut-q051), [AUT-Q052](QUESTIONS.md#aut-q052) |
| Изоляция и диагностика | Isolation and debugging | [AUT-Q053](QUESTIONS.md#aut-q053), [AUT-Q054](QUESTIONS.md#aut-q054), [AUT-Q055](QUESTIONS.md#aut-q055) |

## AUT-T04

**Playwright для Python** / Playwright for Python

Вопросы: **22**; core: **13**; deeper: **9**.
Предпосылки: [AUT-T03](#aut-t03), [CORE-T04](#core-t04), [CORE-T05](#core-t05).

| Подтема RU | Subtopic EN | Вопросы |
|---|---|---|
| Локаторы и область поиска | Locators and search scope | [AUT-Q056](QUESTIONS.md#aut-q056), [AUT-Q057](QUESTIONS.md#aut-q057), [AUT-Q058](QUESTIONS.md#aut-q058), [AUT-Q059](QUESTIONS.md#aut-q059) |
| Действия, проверки и навигация | Actions, assertions and navigation | [AUT-Q060](QUESTIONS.md#aut-q060), [AUT-Q061](QUESTIONS.md#aut-q061), [AUT-Q062](QUESTIONS.md#aut-q062), [AUT-Q063](QUESTIONS.md#aut-q063), [AUT-Q064](QUESTIONS.md#aut-q064) |
| Сессии и интеграция с pytest | Sessions and pytest integration | [AUT-Q065](QUESTIONS.md#aut-q065), [AUT-Q066](QUESTIONS.md#aut-q066), [AUT-Q067](QUESTIONS.md#aut-q067), [AUT-Q068](QUESTIONS.md#aut-q068) |
| Сетевые события, подмены и API | Network events, mocks and API checks | [AUT-Q069](QUESTIONS.md#aut-q069), [AUT-Q070](QUESTIONS.md#aut-q070), [AUT-Q071](QUESTIONS.md#aut-q071), [AUT-Q072](QUESTIONS.md#aut-q072), [AUT-Q073](QUESTIONS.md#aut-q073) |
| Архитектура и воспроизводимость прогона | Test design and reproducibility | [AUT-Q074](QUESTIONS.md#aut-q074), [AUT-Q075](QUESTIONS.md#aut-q075), [AUT-Q076](QUESTIONS.md#aut-q076), [AUT-Q077](QUESTIONS.md#aut-q077) |
