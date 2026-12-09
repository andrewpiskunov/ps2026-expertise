import json
import os
from dotenv import load_dotenv
import subprocess

from graders import rules

load_dotenv()


def deep_equal(user_val, expected_val, path="Корень"):
    # Проверка на соответствие типов
    if type(user_val) != type(expected_val):
        return False, (
            f"Ошибка в {path}: Неверный тип данных. "
            f"Ожидался {type(expected_val).__name__}, но получен {type(user_val).__name__}."
        )

    # Сравнение словарей
    if isinstance(user_val, dict):
        user_keys = set(user_val.keys())
        expected_keys = set(expected_val.keys())

        # Проверка отсутствующих ключей
        missing_in_user = expected_keys - user_keys
        if missing_in_user:
            keys_str = ", ".join(f"'{k}'" for k in missing_in_user)
            return False, f"Ошибка в {path}: В вашем словаре не хватает ключей: {keys_str}"

        # Проверка лишних ключей
        extra_in_user = user_keys - expected_keys
        if extra_in_user:
            keys_str = ", ".join(f"'{k}'" for k in extra_in_user)
            return False, f"Ошибка в {path}: Обнаружены лишние ключи, которых нет в задании: {keys_str}"

        # Рекурсивный уход вглубь
        for key in expected_keys:
            current_path = f"{path} -> {key}"
            is_equal, error_msg = deep_equal(user_val[key], expected_val[key], current_path)
            if not is_equal:
                return False, error_msg

        return True, None

    # Сравнение списков
    elif isinstance(user_val, list):
        if len(user_val) != len(expected_val):
            return False, (
                f"Ошибка в {path}: Неверное количество элементов. "
                f"Должно быть {len(expected_val)}, а у вас {len(user_val)}."
            )

        for i in range(len(expected_val)):
            current_path = f"{path}[элемент {i}]"
            is_equal, error_msg = deep_equal(user_val[i], expected_val[i], current_path)
            if not is_equal:
                return False, error_msg

        return True, None

    # Сравнение конечных значений
    else:
        if user_val != expected_val:
            return False, (
                f"Ошибка в {path}: Значения не совпадают. "
                f"Ожидалось {repr(expected_val)}, а получено {repr(user_val)}."
            )
        return True, None


def make_flake8_report(response):
    report = ("Ваш код не прошёл проверку на соответствие стилю pep8.\n\n"
              "Ваши ошибки:\n")
    for i in range(0, len(response) - 1):
        msg = response[i].split(":")
        report += (f"Ошибка {i + 1}\nLine: {msg[0]}\n"
                   f"Col: {msg[1]}\nError Code: {msg[2]}\n"
                   f"Error Description: {msg[3]}\n\n")
    return report


@rules.weight(40)
def test_api_correct_token(user_process):
    VARIANT = os.getenv("VARIANT")
    with open(f"../answers/{VARIANT}_correct.json", "r", encoding="utf-8") as f:
        answer_correct = json.load(f)
    test_result = deep_equal(user_process[0], answer_correct)
    assert test_result[0] is True, test_result[1]


@rules.weight(40)
def test_api_wrong_token(user_process):
    VARIANT = os.getenv("VARIANT")
    with open(f"../answers/{VARIANT}_wrong.json", "r", encoding="utf-8") as f:
        answer_wrong = json.load(f)
    test_result = deep_equal(user_process[1], answer_wrong)
    assert test_result[0] is True, test_result[1]


@rules.weight(20)
def test_linter():
    result = subprocess.run(['flake8',
                             '--format', '%(row)d:%(col)d:%(code)s:%(text)s',
                             "../grade/main.py"], capture_output=True,
                            text=True,
                            encoding='utf-8',
                            check=False)

    flake8_result = result.stdout.split("\n")
    assert len(flake8_result) == 1, make_flake8_report(flake8_result)