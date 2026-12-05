# Отчёт статического анализа и unit-тестов

- Дата запуска: 2026-12-05 20:09:22 UTC
- Итоговый статус: **PASSED**
- Commit: `d8b5d91a1ff885a66de8b145584bf0952be73d79`
- Run: `47563661165`

## Окружение

- Python: `3.12.16`
- Платформа: `Linux-7.0.0-1020-azure-x86_64-with-glibc2.43`
- black: `python -m black, 26.10.1 (compiled: yes)`
- flake8: `7.5.0 (flake8_cognitive_complexity: 0.1.0, mccabe: 0.7.0, pycodestyle: 2.15.0,`
- pyrefly: `pyrefly 1.5.2`
- vulture: `vulture 2.16`
- bandit: `__main__.py 1.9.4`
- pytest: `pytest 8.1.1`

## Сводка

| # | Проверка | Код | Статус |
|---|----------|-----|--------|
| 1 | black (форматирование) | 0 | PASS |
| 2 | flake8 (стиль и базовые ошибки) | 0 | PASS |
| 3 | flake8-cognitive-complexity | 0 | PASS |
| 4 | pyrefly (статическая типизация) | 0 | PASS |
| 5 | vulture (мёртвый код, src) | 0 | PASS |
| 6 | bandit (уязвимости, src) | 0 | PASS |
| 7 | pytest (unit-тесты) | 0 | PASS |

## 1. black (форматирование)

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m black --check --diff src`
- Код возврата: `0` (PASS)
- Примечание: Проверяется форматирование исходников без изменения файлов.

````text
All done! ✨ 🍰 ✨
11 files would be left unchanged.
````

## 2. flake8 (стиль и базовые ошибки)

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m flake8 src --extend-ignore=CCR001`
- Код возврата: `0` (PASS)
- Примечание: CCR001 исключён здесь и проверяется отдельным шагом 3.

_Вывод пуст: замечаний нет._

## 3. flake8-cognitive-complexity

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m flake8 src --select=CCR001 --max-cognitive-complexity=7`
- Код возврата: `0` (PASS)
- Примечание: Порог когнитивной сложности: 7.

_Вывод пуст: замечаний нет._

## 4. pyrefly (статическая типизация)

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m pyrefly check`
- Код возврата: `0` (PASS)
- Примечание: Используется pyrefly.toml из архива.

````text
 WARN Cannot find type stubs for module `requests` [untyped-import]
 --> src/ru/hse/client/ApiClient.py:3:8
  |
3 | import requests
  |        ^^^^^^^^
  Hint: install the `types-requests` package
 INFO Checking project configured at `/home/runner/work/CI_hw/CI_hw/pyrefly.toml`
 INFO 0 errors (1 warning)
````

## 5. vulture (мёртвый код, src)

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m vulture src vulture_whitelist.py`
- Код возврата: `0` (PASS)
- Примечание: Белый список содержит только публичный API и константы.

_Вывод пуст: замечаний нет._

## 6. bandit (уязвимости, src)

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m bandit -r src -f txt`
- Код возврата: `0` (PASS)
- Примечание: Фильтрация по severity/confidence не применяется.

````text
Run started:2026-12-05 20:09:14.453153+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 655
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.16
````

## 7. pytest (unit-тесты)

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m pytest -q`
- Код возврата: `0` (PASS)
- Примечание: Все тесты, включая интеграционный тест с Java-сервером.

````text
.......................................................................  [100%]
71 passed in 7.59s
````

## Дополнительный анализ tests/

Эти проверки не входят в обязательную цепочку из шести шагов и служат для анализа ложных срабатываний на тестовом коде.

## A1. vulture (tests, анализ ложных срабатываний)

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m vulture tests --ignore-names return_value,side_effect,activeSession,server_for_tests`
- Код возврата: `0` (PASS)
- Примечание: Игнорируются только динамические имена pytest/mock: return_value, side_effect, activeSession и fixture server_for_tests. Реальные неиспользуемые переменные удалены.

_Вывод пуст: замечаний нет._

## A2. bandit (tests, анализ ложных срабатываний)

- Команда: `/opt/hostedtoolcache/Python/3.12.16/x64/bin/python -m bandit -r tests -f txt -s B101,B105,B110,B311,B404,B603,B607`
- Код возврата: `0` (PASS)
- Примечание: B101 — assert в pytest; B105 — тестовые пароли-фикстуры; B110 — best-effort завершение тестового сервера; B311 — случайные имена тестовых логинов; B404/B603/B607 — запуск локального доверенного Java-сервера без shell.

````text
Run started:2026-12-05 20:09:22.734354+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 1386
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: B101,B105,B110,B311,B404,B603,B607
[main]	INFO	running on Python 3.12.16
````
