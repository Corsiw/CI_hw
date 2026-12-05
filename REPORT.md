# Домашнее задание 6. Статический анализ и CI

- Репозиторий: <https://github.com/Corsiw/CI_hw>
- Проект: Python-клиент банковского сервера (`src/ru/hse`), тесты `pytest`,
  Java-сервер `server/HomeTask04Java.jar` для интеграционного теста.
- Итог: все 6 обязательных проверок и `pytest` завершаются с кодом `0`;
  отчёт автоматически формируется в GitHub Actions и загружается artifact-ом.

## 1. Как устроен CI

Workflow: `.github/workflows/static-analysis.yml`.

Триггеры: `push` и `pull_request`. Окружение: Ubuntu, Python 3.12,
Temurin Java 21 (нужна для интеграционного теста с Java-сервером).

Шаги выполняются строго последовательно:

1. `black --check --diff src`
2. `flake8 src --extend-ignore=CCR001`
3. `flake8 src --select=CCR001 --max-cognitive-complexity=7`
4. `pyrefly check` (конфигурация `pyrefly.toml` из архива)
5. `vulture src vulture_whitelist.py`
6. `bandit -r src -f txt`
7. `pytest -q`

Оркестратор `scripts/run_static_analysis.py` запускает шаги по очереди,
сохраняет полный консольный вывод каждого шага, формирует
`reports/static-analysis.md`, добавляет отчёт в `GITHUB_STEP_SUMMARY` и
возвращает ненулевой код, если хотя бы одна обязательная проверка упала.
Нигде не используются `|| true`, `continue-on-error: true`, `# noqa`,
`# type: ignore` или `# nosec`.

Workflow загружает каталог `reports/` как artifact
`static-analysis-report`. На pull request тот же markdown публикуется
комментарием через `actions/github-script` (только для PR из этого же
репозитория, чтобы не падать на fork-PR с read-only токеном).

## 2. Фактическая часть

Фактический отчёт генерируется автоматически:
`reports/static-analysis.md`. В нём есть окружение, команды, коды возврата,
полный вывод каждого шага и сводная таблица.

Итоговая сводка последнего локального запуска:

| # | Проверка | Код | Статус |
|---|----------|-----|--------|
| 1 | black | 0 | PASS |
| 2 | flake8 | 0 | PASS |
| 3 | flake8-cognitive-complexity | 0 | PASS |
| 4 | pyrefly | 0 | PASS |
| 5 | vulture (src) | 0 | PASS |
| 6 | bandit (src) | 0 | PASS |
| 7 | pytest | 0 | PASS |

`pytest`: **71 passed**. В том числе проходят два интеграционных теста,
которые поднимают настоящий Java-сервер на `localhost:7000`.

## 3. Аналитическая часть: что было и что исправлено

### 3.1. black

До исправлений:

```text
7 files would be reformatted, 4 files would be left unchanged,
1 file would fail to reformat.
```

Причина падения — синтаксическая ошибка в `AccountManager.py`: методы
`call_register`, `call_login` и последующие были случайно вложены в
`login` с нарушением отступов (`IndentationError`). После исправления
структуры класса и форматирования:

```text
12 files would be left unchanged.
```

Black не меняет логику, поэтому отдельного обоснования, кроме приведения
к единому стилю, не требуется. Форматирование зафиксировано в репозитории,
`--check --diff` в CI ничего не переписывает.

### 3.2. flake8

До исправлений — 56 замечаний, в основном:

- `E501` (35) — строки длиннее 79 символов;
- `W292` (7) — нет перевода строки в конце файла;
- `F401` (7) — неиспользуемые импорты (`string`, `typing.Optional`,
  `typing.Union`, `javaobj`, `JavaInt`, `closing`, `urlencode`);
- `F821` (2) — неопределённое имя `random` в `Account.py`;
- `E303`, `W293`, `E203`, `E305` — форматирование и пустые строки.

Что исправлено в коде:

- удалены неиспользуемые импорты и мёртвые импорты `javaobj`;
- удалён неиспользуемый импорт `string` и восстановлен необходимый импорт
  `random` (позже заменён вместе с мёртвым генератором ключей, см. bandit);
- устранены длинные строки и нарушения пустых строк.

Конфигурация `.flake8`:

```ini
max-line-length = 88
extend-ignore = E203,W503
```

Обоснование: black по умолчанию форматирует под 88 колонок, а `E203` и
`W503` конфликтуют с его переносами и срезами. Это стандартная связка
black + flake8, а не отключение содержательных правил. `CCR001` в этом
шаге действительно исключён, потому что он проверяется отдельным шагом 3
с собственным порогом.

После исправлений: `0` замечаний.

### 3.3. Когнитивная сложность

До исправлений:

```text
Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)   # withdraw
Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)    # deposit
Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)    # get_balance
OperationResponse.py:56:5: CCR001 Cognitive complexity is too high (8 > 7)  # from_string
```

Рефакторинг:

- В `Account` добавлены `_map_response` и `_with_float_body`. Вместо
  длинной цепочки `if/elif` для каждого кода ответа используется словарь
  `error_map`, множество кодов с телом и один общий преобразователь.
  Поведение сохранено: `CONNECTION_ERROR`, `NOT_LOGGED`,
  `INCORRECT_SESSION`, `UNDEFINED_ERROR`, `NO_MONEY`, `SUCCEED` и
  `INCORRECT_RESPONSE` обрабатываются так же, как раньше.
- В `OperationResponse.from_string` разбор вынесен в
  `_from_plain_code` и `_from_serialized_body`; основная функция теперь
  только разбирает `code|mode|payload`.
- В `AccountManager` общая обработка ответов вынесена в
  `_record_auth_exception` и `_map_call_response`, что также снизило
  сложность `register`, `login`, `call_register`, `call_login`, `logout`.

После рефакторинга: `0` нарушений при `--max-cognitive-complexity=7`.

### 3.4. pyrefly

До исправлений: **39 ошибок**. Типичные примеры:

```text
ERROR Could not find name `random` [unknown-name]
ERROR Cannot set item in `list[None]` [unsupported-operation]
ERROR Expected a callable, got `str` [not-callable]
ERROR Instance method `helper_function` must accept the instance ...
ERROR Object of class `AccountManager` has no attribute `register_exception`
ERROR Expected 1 positional argument, got 2 ... OperationException.__init__
```

Причины и исправления:

- синтаксически сломанный `AccountManager` приводил к каскаду
  `missing-attribute`; после восстановления структуры класса ошибки ушли;
- добавлены аннотации аргументов и возвращаемых значений во всех
  публичных и вспомогательных методах (`Account`, `AccountManager`,
  `ApiClient`, `Client`, интерфейсы, `OperationResponse`);
- `OperationResponse.body` типизирован как `Any`, потому что протокол
  допускает число, строку, `None` и вложенный `OperationResponse`;
- предопределённые ответы объявлены как `ClassVar[OperationResponse]`,
  а не как `None` с последующей подменой;
- `Optional` используется там, где значение действительно может быть
  `None` (`storage`, `active_session`, `server_auth_data`);
- `OperationException.__init__` теперь принимает `OperationResponse` и
  вызывает `super().__init__`, устранена ошибка несовместимого вызова;
- `# type: ignore` не использовался.

После исправлений: `0 errors`.

### 3.5. vulture (src)

До исправлений: 38 находок. Реальный мёртвый код:

- `helper_function` и недостижимый `print` после `return`;
- недостижимый `return 42` в `Account.deposit`;
- неиспользуемые импорты и методы `ping_server`;
- вложенные из-за ошибки отступов методы `AccountManager`;
- мёртвый генератор `_private_key`, который нигде не читался;
- неиспользуемый `get_account_manager` (тестовый доступ, тестами не
  использовался).

Удалено или переписано. Остались только публичные имена, которые vulture
не видит при анализе одного `src/`: класс `Client` (точка входа для
приложений/тестов) и предопределённые `OperationResponse.*_RESPONSE`.
Для них создан `vulture_whitelist.py`; в файле нет ссылок на бизнес-логику
или на реально неиспользуемый код.

После: `0` находок.

### 3.6. bandit (src)

До исправлений: 12 проблем (3 High, 6 Medium, 3 Low):

| Правило | Где | Что сделано |
|---|---|---|
| `B311` | `Account.py`, `random.Random(hash(login))` | мёртвый генератор `_private_key` удалён; крипто-подобное значение нигде не использовалось |
| `B403` | `OperationResponse.py`, `pickle` | `pickle` удалён; для Python-сериализации используется JSON + base64, для ответов Java сохранён `javaobj.load` |
| `B404` | `ApiClient.py`, `subprocess` | мёртвый `ping_server`/`ping` удалён; subprocess больше не нужен |
| `B113` (6) | все `requests.post` | добавлен обязательный `timeout` (`ApiClient.DEFAULT_TIMEOUT`) |
| `B501` | `ApiClient.deposit`, `verify=False` | `verify=False` удалён, проверка TLS-сертификата не отключается |
| `B602` (2) | `ApiClient`, `shell=True` | `shell=True` удалён вместе с мёртвым ping-кодом |

Дополнительно при финальном проходе устранён `B107`
(`password: str = ""` в `get_encoded_password`): пустой пароль и так
отсекается в `register`/`login`, поэтому значение по умолчанию не нужно.

После: `No issues identified`, фильтрация по severity/confidence не
применяется, `# nosec` отсутствует.

### 3.7. pytest

До исправлений сбор тестов падал:

```text
ERROR collecting tests/.../TestServerClientSystem.py
E   File "src/ru/hse/client/AccountManager.py", line 117
E   IndentationError: unindent does not match any outer indentation level
4 errors during collection
```

Это следствие той же синтаксической ошибки в `AccountManager`. После
исправления кода и восстановления методов: **71 passed**. Отдельно
проверены интеграционные тесты с Java-сервером: регистрация, логин,
логаут, баланс, депозит и снятие работают через реальный HTTP-протокол.

### 3.8. Исправления тестового окружения

Интеграционный тест был хрупким на чистом окружении, поэтому исправлены
две проблемы именно в тесте, а не в бизнес-логике:

1. **Порт 7000 был захардкожен.** На общих CI-раннерах этот порт может
   быть занят другим процессом. Тест теперь выбирает свободный порт через
   `socket.bind(("127.0.0.1", 0))` и передаёт его Java-серверу
   аргументом (`java -jar HomeTask04Java.jar <port>`). Это также
   проверено на чистой базе HSQLDB.
2. **Проверка `assert account.active_session` была неверной.** На пустой
   базе Java-сервер может выдать корректную сессию `0`; `0` — валидный
   номер, но ложный в булевом контексте. Заменено на
   `assert account.active_session is not None`. Это соответствует
   контракту `Optional[int]` и не маскирует отсутствие сессии.
3. **Ожидание готовности сервера проверяло только TCP-порт.** В CI
   (Ubuntu, Temurin 21) тест падал с
   `404 Client Error: Not Found for url: http://127.0.0.1:<port>/register`,
   хотя локально на Windows/Java 26 проходил. Причина найдена
   воспроизведением на Temurin 21: конструктор `ApiServer` сначала
   вызывает `Javalin.start(port)` (порт начинает принимать соединения),
   и только потом регистрирует маршруты. Первый HTTP-запрос успевает
   попасть в живой Javalin без зарегистрированных маршрутов и получает
   `404 Endpoint POST /register not found`; следующий запрос уже
   возвращает `200`. На Java 26 гонка разрешалась в другую сторону,
   поэтому дефект не проявлялся. Теперь фикстура опрашивает
   `POST /login` (маршрут регистрируется после `/register`) до первого
   ответа, отличного от `404`, с таймаутом 30 секунд. Это доказывает,
   что `/register` уже доступен, и устраняет гонку, а не маскирует её
   повтором операции.

После этих правок тест проходит и на пустой БД, и на непустой, и на
занятом по умолчанию порту, и на Java 21 (проверено тремя запусками).

## 4. Анализ `tests/` инструментами vulture и bandit

### 4.1. vulture по tests

После удаления реальных неиспользуемых переменных и импортов (41
исправление: `encoded_password`, `encodedIncorrect`, `manager`,
`data_source`, лишние `init_balance`/`start_balance`, неиспользуемый
`Account`) остаются только находки с уверенностью 60%:

- `return_value`, `side_effect` — динамические атрибуты
  `unittest.mock`, vulture не видит, что mock читает их во время вызова;
- `activeSession` — намеренно «белый ящик» в тесте
  `test_client_logout_not_logged_local`, проверяющий именно отсутствие
  локальной сессии;
- `server_for_tests` — fixture с `autouse=True`, вызывается pytest,
  а не кодом теста.

Это ложные срабатывания на динамике pytest/mock. Для дополнительного
шага они исключены через `--ignore-names`, при этом реальные мёртвые
переменные были именно удалены, а не спрятаны. Команда в отчёте:

```bash
vulture tests --ignore-names \
  return_value,side_effect,activeSession,server_for_tests
```

Результат: `0` находок.

### 4.2. bandit по tests

Полный запуск bandit по tests даёт только ожидаемые для тестового кода
предупреждения:

- `B101` — `assert` в pytest (это штатный механизм проверок);
- `B105` — тестовые пароли `somePassword`/`wrongPassword` (фикстуры, не
  секреты);
- `B110` — `try/except/pass` при best-effort остановке тестового
  Java-сервера;
- `B311` — `random.randint` для уникальных имён тестовых логинов;
- `B404`/`B603`/`B607` — запуск локального доверенного
  `server/HomeTask04Java.jar` через `Popen` с фиксированными аргументами
  и без `shell=True`.

Команда дополнительного анализа:

```bash
bandit -r tests -f txt \
  -s B101,B105,B110,B311,B404,B603,B607
```

Результат: `No issues identified`. Основной обязательный шаг `bandit -r
src` при этом запускается без исключений и фильтров.

## 5. Изменения конфигураций и почему они допустимы

| Файл | Изменение | Обоснование |
|---|---|---|
| `.flake8` | `max-line-length=88`, `extend-ignore=E203,W503` | совместимость с black; не отключает содержательные правила |
| `requirements-dev.txt` | точные версии анализаторов | воспроизводимость CI |
| `vulture_whitelist.py` | публичный `Client` и предопределённые ответы | vulture не видит межмодульное использование атрибутов |
| `pyrefly.toml` | не изменялся | требование задания использовать конфигурацию из архива |
| `.github/workflows/static-analysis.yml` | новый workflow | автоматизация цепочки, artifact, публикация отчёта |
| `scripts/run_static_analysis.py` | новый оркестратор | последовательный запуск, коды возврата, markdown-отчёт |

Никакие ошибки не «глушились» массово: все содержательные замечания
исправлены в коде, а исключения касаются только динамики тестовых
фреймворков, публичного API и конфликтов форматтеров.

## 6. Проверка повторного запуска

Финальный прогон выполнялся после всех правок, включая изменения,
сделанные ради поздних шагов (типизация, vulture, bandit). Ранние шаги
после этого повторно проверены и дают код `0`:

```text
black: 0
flake8: 0
cognitive: 0
pyrefly: 0
vulture: 0
bandit: 0
pytest: 0
```

Это подтверждает требование: правки поздних шагов не ломают ранние
проверки.

Дополнительно вся цепочка воспроизведена в GitHub Actions на Ubuntu с
Python 3.12.16 и Temurin Java 21:

- workflow: `Static analysis and tests`;
- запуск: https://github.com/Corsiw/CI_hw/actions/runs/47563661165;
- результат: `success`, `71 passed in 7.59s`, все шесть анализаторов
  завершились с кодом `0`;
- artifact `static-analysis-report` (16 файлов) содержит
  сгенерированный `static-analysis.md` со статусом **PASSED**,
  каталог `logs/` с фактическим выводом шагов и каталог `before/` с
  исходными выводами «до исправлений».
