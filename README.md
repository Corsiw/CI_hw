# CI_hw — статический анализ и CI

Учебный проект: Python-клиент банковского сервера с unit- и
интеграционными тестами. В репозитории настроена полная цепочка
статического анализа в GitHub Actions; она запускается на каждый push и
pull request ([последние запуски](https://github.com/Corsiw/CI_hw/actions)).

## Локальный запуск

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python scripts/run_static_analysis.py
```

Скрипт последовательно запускает:

1. `black --check --diff src`
2. `flake8 src --extend-ignore=CCR001`
3. `flake8 src --select=CCR001 --max-cognitive-complexity=7`
4. `pyrefly check`
5. `vulture src vulture_whitelist.py`
6. `bandit -r src -f txt`
7. `pytest -q`

Результат сохраняется в `reports/static-analysis.md`; в CI этот файл
публикуется в summary, комментарии pull request и загружается artifact-ом
`static-analysis-report`.

## Документация

- [`REPORT.md`](REPORT.md) — аналитическая часть: разбор ошибок «до/после»
  и обоснование всех изменений кода и конфигураций.
- `reports/static-analysis.md` — фактическая часть, генерируется
  автоматически.
- [`vulture_whitelist.py`](vulture_whitelist.py) — только публичный API,
  который vulture не видит при анализе одного `src/`.

## Требования

- Python 3.10+ (в CI — 3.12)
- Java 21 для интеграционного теста с `server/HomeTask04Java.jar`
