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
    "broken_01.py": "Минимальная длина 22 вместо 23",
    "broken_02.py": "Повтор символа 4+ вместо 3+ (run > 3)",
    "broken_03.py": "Нет проверки популярных ключей",
    "broken_04.py": "Пропускает строчные буквы (a-z проходят)",
    "broken_05.py": "Максимальная длина 22 вместо 23",
    "broken_06.py": "Нет проверки на минимум 5 букв",
    "broken_07.py": "Нет проверки на минимум 5 цифр",
    "broken_08.py": "Нет проверки, что ключ начинается с буквы",
    "broken_09.py": "Нет проверки, что ключ заканчивается цифрой",
    "broken_10.py": "Нет проверки на неоднозначные символы (O, I, 0, 1)",
    "broken_11.py": "Нет проверки на одинаковые группы",
    "broken_12.py": "Не проверяет позиции дефисов (6, 12, 18)",
    "broken_13.py": "Нет проверки формата (4 группы по 5 символов)",
    "broken_14.py": "Нет популярного ключа AAAAA-AAAAA-AAAAA-AAAAA",
    "broken_15.py": "Нет популярного ключа ABCDE-ABCDE-ABCDE-ABCDE",
    "broken_16.py": "Нет популярного ключа AAAAA-33333-44444-55555",
    "broken_17.py": "Нет популярного ключа TESTT-KEYYY-12345-ABCDE",
    "broken_18.py": "Нет популярного ключа XXXXX-XXXXX-XXXXX-XXXXX",
    "broken_19.py": "Нет неоднозначного символа O",
    "broken_20.py": "Нет неоднозначного символа I",
    "broken_21.py": "Нет неоднозначного символа 0 (ноль)",
    "broken_22.py": "Нет неоднозначного символа 1",
    "broken_23.py": "Пропускает ключи, начинающиеся с цифры",
    "broken_24.py": "Пропускает ключи, заканчивающиеся на букву",
    "broken_25.py": "Проверяет длину plain (20) вместо key (23)",
}

MUTATION_WEIGHT = 2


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
    """Проверяет, что тесты студента реально вызывают validate_license_key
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
    original_validate = solution.validate_license_key

    call_log = []

    def logging_wrapper(key):
        call_log.append(key)
        return original_validate(key)

    solution.validate_license_key = logging_wrapper

    try:
        import pytest
        pytest.main(
            ["-p", "no:graders", "-p", "no:warnings", STUDENT_TESTS, "-q", "--tb=short"]
        )
    finally:
        solution.validate_license_key = original_validate

    missing_checks = []

    # Проверяем популярные ключи
    common_keys = [
        "AAAAA-AAAAA-AAAAA-AAAAA",
        "ABCDE-ABCDE-ABCDE-ABCDE",
        "AAAAA-33333-44444-55555",
        "TESTT-KEYYY-12345-ABCDE",
        "XXXXX-XXXXX-XXXXX-XXXXX",
    ]
    for key in common_keys:
        if key not in call_log:
            missing_checks.append(f"common key: {key}")

    # Проверяем неоднозначные символы
    ambiguous_chars = [
        ("O", "буква O"),
        ("I", "буква I"),
        ("0", "цифра 0"),
        ("1", "цифра 1"),
    ]
    for char, desc in ambiguous_chars:
        if not any(isinstance(key, str) and char in key for key in call_log):
            missing_checks.append(f"ambiguous char: {desc}")

    # Проверяем повторы
    if not any(isinstance(key, str) and any(c * 3 in key.replace('-', '') for c in set(key.replace('-', ''))) for key in call_log):
        missing_checks.append("triple repeat (3 одинаковых символа подряд)")

    # Проверяем одинаковые группы
    if not any(isinstance(key, str) and len(set(key.split('-'))) < 4 and len(key.split('-')) == 4 for key in call_log):
        missing_checks.append("duplicate groups (одинаковые группы)")

    if missing_checks:
        assert False, (
            "Твои тесты не проверяют следующие случаи:\n\n"
            + "\n".join(f"  - {check}" for check in missing_checks)
            + "\n\nДобавь тесты, которые реально вызывают validate_license_key "
            "с этими аргументами."
        )


@rules.weight(15)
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
    mutation_test = make_test(broken_name, description)
    mutation_test.__name__ = test_name
    globals()[test_name] = mutation_test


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
