# Python 2 — журнал программы и технического чтения

Дата доступа: **14 декабря 2026 года**.

## Что является источником состава

[Открытая программа курса Stepik 68343](https://stepik.org/course/68343/promo): «Поколение Python: курс для продвинутых». Координатор лично просмотрел страницу и развёрнутую программу в пользовательском браузере и передал её состав в задании. Web-инструмент редактора открыл URL, но вернул ноль читаемых строк. Поэтому не заявляется независимое извлечение редактором всей программы из этой web-страницы.

Текст уроков после регистрации, закрытые шаги, условия итоговых работ и решения курса в этой задаче не читались и не выполнялись. Число прочитанных учебных шагов: **0**. Нет переноса уникальных условий или примеров Stepik. Редакторские идентификаторы C01.., F01.., S01.. обозначают наши подразделы, а не номера непрочитанных шагов.

## Состав по переданной открытой программе

| Группа программы | Решение и материал |
| --- | --- |
| bool, NoneType | Краткий мост в P1 presence, с отличием отсутствия, нуля и False |
| Вложенные списки и матрицы | P1 nested-lists, independent-rows, copying; таблицы QA-данных вместо математического экзамена |
| tuple | P1 tuple-shape, unpacking, hashability, включая вложенную изменяемость |
| set/frozenset и включения | P1 sets, set-operations, set-methods, comprehensions |
| dict, вложенные dict и включения | P1 dict-keys, missing, defaults-counts, dict-order, nested-dicts, comprehensions |
| Функции: способы передачи, вариативность, объекты, higher-order, lambda, map/filter/reduce, any/all/zip/enumerate | P2; краткое обновление default/LEGB и ограниченный настоящий closure |
| random/string | P3 private Random, seed, границы и ASCII-константы |
| Decimal/Fraction/complex | P3 точность входа и арифметики, рациональные и комплексные значения |
| Текстовые файлы | P3 encoding, open/modes, ресурс, чтение/запись, newline и позиции |
| turtle, Monte Carlo/Bogosort, HTTP-минипроект, итоговые работы | Исключены по согласованному объёму |
| OOP, pytest, Playwright, конкурентность, Python 3.15 | Не добавляются; не подменяют программу второго курса |

## Технические источники

Нормы сверялись по документации **Python 3.14**. Для запуска используется фактически проверенный **CPython 3.14.2**, без установки другой версии. Читаются относящиеся к задаче разделы, а не заявляется чтение всей документации целиком.

- [Data Structures](https://docs.python.org/3.14/tutorial/datastructures.html): вложенные списки, tuple, распаковка, set/dict и включения.
- [Built-in Types](https://docs.python.org/3.14/library/stdtypes.html): истинность, хешируемые элементы, операции set, get/setdefault/update и порядок dict.
- [Functions](https://docs.python.org/3.14/tutorial/controlflow.html#more-on-defining-functions): параметры, defaults, /, *, lambda; позиционные имена и **kwargs.
- [Built-in Functions](https://docs.python.org/3.14/library/functions.html): callable, map/filter, zip strict, enumerate, any/all, open.
- [functools](https://docs.python.org/3.14/library/functools.html): reduce, initial и пустой вход.
- [io](https://docs.python.org/3.14/library/io.html): StringIO/BytesIO, разные defaults newline, EOF и tell/seek.
- [Input/Output](https://docs.python.org/3.14/tutorial/inputoutput.html#reading-and-writing-files): режимы, чтение, запись, позиция текстового потока.
- [random](https://docs.python.org/3.14/library/random.html), [string](https://docs.python.org/3.14/library/string.html): генератор, границы, выборка и фиксированные ASCII-группы.
- [decimal](https://docs.python.org/3.14/library/decimal.html), [fractions](https://docs.python.org/3.14/library/fractions.html): вход str/float, контекст, quantize и рациональные значения.
- [copy](https://docs.python.org/3.14/library/copy.html): поверхностная/глубокая копия и общие внутренние ссылки.
- [Execution model](https://docs.python.org/3.14/reference/executionmodel.html#resolution-of-names), [FAQ](https://docs.python.org/3.14/faq/programming.html): LEGB и позднее чтение enclosing-связи.

Внешние интервью-подборки перечисляются отдельно в [INTERVIEW_SOURCES.md](INTERVIEW_SOURCES.md). Они служат корпусом тем; их ответы не считаются нормой. Выполняются только собственные фрагменты из наших статей и задач, в отдельных процессах с timeout и TemporaryDirectory.

