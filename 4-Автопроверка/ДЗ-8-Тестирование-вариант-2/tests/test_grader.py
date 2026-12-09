from conftest import *
import subprocess
import shutil
import glob
from pathlib import Path
from graders import rules


SOLUTION = "/grade/solution.py"
ORIGINAL = "/grade/solution_original.py"
BROKEN_DIR = "/grade/broken"
REFACTORED_DIR = "/grade/refactored"
STUDENT_TESTS = "/grade/test_solution.py"

# Во вложенном pytest отключаем pytest-graders: иначе тот же плагин дергает API в
# pytest_collection_finish (start_attempt) и падает без webhook/попытки.
PYTEST_STUDENT = f"pytest -p no:graders {STUDENT_TESTS}"

TIMEOUT = 15

BROKEN_DESCRIPTIONS = {
    "broken_01.py": "Минимальная длина 7 вместо 8",
    "broken_02.py": "Повтор символа 4+ вместо 3+ (run > 3)",
    "broken_03.py": "Популярные пароли case-sensitive (нет .lower())",
    "broken_04.py": "Нет проверки whitespace",
    "broken_05.py": "Нет проверки максимальной длины",
    "broken_06.py": "Нет проверки строчных букв [a-z]",
    "broken_07.py": "Нет проверки заглавных букв [A-Z]",
    "broken_08.py": "Нет проверки цифр [0-9]",
    "broken_09.py": "Нет проверки спецсимволов",
    "broken_10.py": "islower/isupper вместо [a-z]/[A-Z] (кириллица проходит)",
    "broken_11.py": "Только пробел ' ' вместо isspace()",
    "broken_12.py": "Нет '-' в спецсимволах",
    "broken_13.py": "Максимальная длина 63 вместо 64",
    "broken_14.py": "Нет 'letmein' в популярных паролях",
    "broken_15.py": "Нет '+' в спецсимволах",
    "broken_16.py": "Минимальная длина: <=8 вместо <8",
    "broken_17.py": "Максимальная длина: >=64 вместо >64",
    "broken_18.py": "Популярные пароли в upper case (password.lower() не найдётся)",
    "broken_19.py": "Лишние спецсимволы в наборе",
    "broken_20.py": "Нет '!' в спецсимволах",
    "broken_21.py": "Нет '@' в спецсимволах",
    "broken_22.py": "Нет '#' в спецсимволах",
    "broken_23.py": "Нет '$' в спецсимволах",
    "broken_24.py": "Нет '%' в спецсимволах",
    "broken_25.py": "Нет '^' в спецсимволах",
    "broken_26.py": "Нет '&' в спецсимволах",
    "broken_27.py": "Нет '*' в спецсимволах",
    "broken_28.py": "Нет '(' в спецсимволах",
    "broken_29.py": "Нет ')' в спецсимволах",
    "broken_30.py": "Нет '_' в спецсимволах",
    "broken_31.py": "Нет '=' в спецсимволах",
    "broken_32.py": "Нет \\t в whitespace",
    "broken_33.py": "Нет \\n в whitespace",
    "broken_34.py": "Нет \\r в whitespace",
    "broken_35.py": "Нет \\f в whitespace",
    "broken_36.py": "Нет \\v в whitespace",
}

MUTATION_WEIGHT = 1.25


def run(cmd):
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
    )
    return result.returncode, (result.stdout + result.stderr).strip()


def clear_cache():
    subprocess.run(
        "find /grade -name '*.pyc' -delete && "
        "find /grade -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null; true",
        shell=True
    )


@rules.weight(5)
def test_linting():
    code, out = run(f"flake8 {STUDENT_TESTS} --max-line-length=120")
    assert code == 0, (
        "Твои тесты не прошли проверку стиля (flake8).\n"
        "Убедись, что код соответствует PEP8: нет лишних пробелов, "
        "длина строк не превышает 120 символов, правильные отступы.\n"
        f"Детали:\n{out or 'Нет вывода'}"
    )


@rules.weight(10)
def test_unit_tests_pass():
    shutil.copy(ORIGINAL, SOLUTION)
    code, out = run(f"{PYTEST_STUDENT} -q --tb=short")
    assert code != 5, (
        "Не найдено ни одного теста в test_solution.py.\n"
        "Убедись, что файл не пустой и функции называются test_*"
    )
    assert code == 0, (
        "Твои тесты падают на правильном решении — так не должно быть.\n"
        "Проверь логику тестов: возможно, ты тестируешь неверное поведение "
        "или тесты зависят от деталей реализации.\n"
        f"Детали:\n{out}"
    )


@rules.weight(10)
def test_required_checks():
    """Проверяет, что тесты студента реально вызывают validate_password
    с необходимыми тестовыми случаями (runtime-проверка).
    """
    import sys

    shutil.copy(ORIGINAL, SOLUTION)

    if '/grade' not in sys.path:
        sys.path.insert(0, '/grade')

    for mod in list(sys.modules.keys()):
        if mod in ('main', 'test_solution') or mod.startswith('solution'):
            del sys.modules[mod]

    import solution
    original_validate = solution.validate_password

    call_log = []

    def logging_wrapper(password):
        call_log.append(password)
        return original_validate(password)

    solution.validate_password = logging_wrapper

    try:
        import pytest
        pytest.main(
            ["-p", "no:graders", "-p", "no:warnings", STUDENT_TESTS, "-q", "--tb=short"]
        )
    finally:
        solution.validate_password = original_validate

    missing_checks = []

    whitespace_chars = [
        (" ", "пробел"),
        ("\t", "табуляция (\\t)"),
        ("\n", "перевод строки (\\n)"),
        ("\r", "возврат каретки (\\r)"),
        ("\f", "перевод формы (\\f)"),
        ("\v", "вертикальная табуляция (\\v)"),
    ]
    for char, desc in whitespace_chars:
        if not any(isinstance(pwd, str) and char in pwd for pwd in call_log):
            missing_checks.append(f"whitespace: {desc}")

    common_passwords = ["password", "qwerty", "12345678", "admin", "letmein"]
    call_log_lower = [pwd.lower() for pwd in call_log if isinstance(pwd, str)]
    for pwd in common_passwords:
        if pwd.lower() not in call_log_lower:
            missing_checks.append(f"common password: {pwd}")

    if missing_checks:
        assert False, (
            "Твои тесты не проверяют следующие случаи:\n\n"
            + "\n".join(f"  - {check}" for check in missing_checks)
            + "\n\nДобавь тесты, которые реально вызывают validate_password "
            "с этими аргументами."
        )


@rules.weight(20)
def test_coverage():
    shutil.copy(ORIGINAL, SOLUTION)
    code, out = run(
        f"cd /grade && pytest -p no:graders --cov=solution --cov-branch "
        f"--cov-report=term-missing --cov-fail-under=99 {STUDENT_TESTS} -q"
    )
    assert code != 5, (
        "Не найдено ни одного теста в test_solution.py.\n"
        "Убедись, что файл не пустой и функции называются test_*"
    )
    assert code == 0, (
        "Покрытие кода твоими тестами меньше 99%.\n"
        "Посмотри в вывод — там указаны строки, которые не покрыты (столбец 'Missing').\n"
        "Добавь тесты для непокрытых случаев: граничные значения, исключения, ветки if/else.\n"
        f"Детали:\n{out}"
    )


for broken_name, description in BROKEN_DESCRIPTIONS.items():
    def make_test(b_name, b_desc):
        @rules.weight(MUTATION_WEIGHT)
        def test_mutation():
            broken_path = f"{BROKEN_DIR}/{b_name}"
            shutil.copy(broken_path, SOLUTION)
            clear_cache()
            try:
                code, _ = run(f"{PYTEST_STUDENT} -q --tb=no")
                assert code != 0, (
                    f"Твои тесты не обнаружили ошибку: {b_desc}\n"
                    "Твой тест-файл не проверяет поведение, которое ломается в этом файле.\n"
                    "Добавь тесты, которые проверяют конкретные возвращаемые значения, "
                    "граничные случаи и исключения."
                )
            finally:
                shutil.copy(ORIGINAL, SOLUTION)
        return test_mutation

    test_name = f"test_mutation_{broken_name.replace('.py', '')}"
    # Не называть переменную test_*: pytest соберёт её как отдельный тест и сумма весов
    # не сойдётся с 100 (дубликат последней mutation с лишним весом).
    mutation_fn = make_test(broken_name, description)
    mutation_fn.__name__ = test_name
    globals()[test_name] = mutation_fn


@rules.weight(10)
def test_stability():
    """Проверяет, что тесты работают на альтернативных корректных реализациях."""
    ref_files = sorted(glob.glob(f"{REFACTORED_DIR}/*.py"))
    assert ref_files, "Внутренняя ошибка грейдера: папка refactored/ пустая. Обратись к преподавателю."

    for ref in ref_files:
        shutil.copy(ref, SOLUTION)
        clear_cache()
        try:
            code, out = run(f"{PYTEST_STUDENT} -q --tb=short")
            assert code == 0, (
                f"Твои тесты упали на корректном, но иначе написанном решении.\n"
                "Скорее всего, тесты завязаны на детали реализации, а не на поведение.\n"
                "Тестируй что функция ДЕЛАЕТ, а не КАК она это делает внутри.\n"
                f"Детали:\n{out}"
            )
        finally:
            shutil.copy(ORIGINAL, SOLUTION)
