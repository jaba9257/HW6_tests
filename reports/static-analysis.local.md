# Статический анализ и тесты

Windows, Python 3.12.16.

black 25.12.0, flake8 7.3.0, flake8-cognitive-complexity 0.1.0, cognitive-complexity 1.3.0, pyrefly 1.5.3, types-requests 2.32.4.20260107, vulture 2.14, bandit 1.9.4, pytest 8.1.1.

| Проверка | Код возврата |
| --- | ---: |
| Black | 0 |
| Flake8 | 0 |
| Когнитивная сложность | 0 |
| Pyrefly | 0 |
| Vulture | 0 |
| Bandit | 0 |
| Pytest | 0 |

## Black

`python -m black --check --diff --workers 1 .`

Код возврата `0`.

~~~~text
All done! ✨ 🍰 ✨
19 files would be left unchanged.
~~~~

## Flake8

`python -m flake8 src --extend-ignore=CCR001`

Код возврата `0`.

~~~~text
(нет вывода)
~~~~

## Когнитивная сложность

`python -m flake8 src --max-cognitive-complexity=7 --select=CCR001`

Код возврата `0`.

~~~~text
(нет вывода)
~~~~

## Pyrefly

`python -m pyrefly check --config pyrefly.toml --fallback-python-interpreter-name python.exe`

Код возврата `0`.

~~~~text
 INFO Checking project configured at `pyrefly.toml`
 INFO 0 errors
~~~~

## Vulture

`python -m vulture src vulture_whitelist.py`

Код возврата `0`.

~~~~text
(нет вывода)
~~~~

## Bandit

`python -m bandit -r src`

Код возврата `0`.

~~~~text
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.16
Run started:2026-12-13 14:57:46.360337+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 531
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 3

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
~~~~

## Pytest

`python -m pytest -q`

Код возврата `0`.

~~~~text
........................................................................ [ 90%]
........                                                                 [100%]
80 passed in 6.29s
~~~~
