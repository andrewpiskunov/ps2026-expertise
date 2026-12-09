import json
import os
from dotenv import load_dotenv
import subprocess
from datetime import datetime
from graders import rules

load_dotenv()

VARIANT = os.getenv("VARIANT")


def deep_equal(user_val, expected_val, path="Корень", exclude_keys=None):
    # Если ключи для исключения не переданы, по умолчанию игнорируем 'metadata'
    if exclude_keys is None:
        exclude_keys = ["metadata"]

    # 1. Проверка на соответствие типов
    if type(user_val) != type(expected_val):
        return False, (
            f"Ошибка в {path}: Неверный тип данных. "
            f"Ожидался {type(expected_val).__name__}, но получен {type(user_val).__name__}."
        )

    # 2. Сравнение словарей
    if isinstance(user_val, dict):
        # Оставляем только те ключи, которых нет в списке исключений
        user_keys = {k for k in user_val.keys() if k not in exclude_keys}
        expected_keys = {k for k in expected_val.keys() if k not in exclude_keys}

        # Проверка отсутствующих ключей
        missing_in_user = expected_keys - user_keys
        if missing_in_user:
            keys_str = ", ".join(f"'{k}'" for k in missing_in_user)
            return False, f"Ошибка в {path}: В вашем словаре не хватает ключей: {keys_str}"

        # Проверка лишних ключей
        extra_in_user = user_keys - expected_keys
        if extra_in_user:
            keys_str = ", ".join(f"'{k}'" for k in extra_in_user)
            return False, f"Ошибка в {path}: Обнаружены лишние ключи: {keys_str}"

        # Рекурсивный уход вглубь по отфильтрованным ключам
        for key in expected_keys:
            current_path = f"{path} -> {key}"
            is_equal, error_msg = deep_equal(
                user_val[key],
                expected_val[key],
                current_path,
                exclude_keys
            )
            if not is_equal:
                return False, error_msg

        return True, None

    # 3. Сравнение списков
    elif isinstance(user_val, list):
        if len(user_val) != len(expected_val):
            return False, (
                f"Ошибка в {path}: Неверное количество элементов. "
                f"Должно быть {len(expected_val)}, а у вас {len(user_val)}."
            )

        for i in range(len(expected_val)):
            current_path = f"{path}[элемент {i}]"
            is_equal, error_msg = deep_equal(
                user_val[i],
                expected_val[i],
                current_path,
                exclude_keys
            )
            if not is_equal:
                return False, error_msg

        return True, None

    # 4. Сравнение конечных значений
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


# Новая фунцкция для проверки того, что время
# полученное в last_updated соответствует нужному шаблону
def check_time_template(time):
    try:
        datetime.strptime(time, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True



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


@rules.weight(40)
def test_api_correct_token(user_process):
    # Проверка полученных данным при правильном токене и запросе.
    # Проверяем, что база делается правильно и не изменяется, и изменяется только время в metadata
    correct_dict = user_process["full_account"]

    assert "metadata" in correct_dict["get1"], "В возвращаемом JSON файле отсутствует подсловарь metadata"
    assert "metadata" in correct_dict["get2"], "В возвращаемом JSON файле отсутствует подсловарь metadata"
    assert "metadata" in correct_dict["get3"], "В возвращаемом JSON файле отсутствует подсловарь metadata"

    # Проверим, что в metadata -> last_updated действительно лежит временная переменная
    assert check_time_template(correct_dict["get1"]['metadata']['last_updated']) is True, \
        f"Полученные данные в metadata->last_updated ({correct_dict['get1']['metadata']['last_updated']}) не соответствуют шаблону %Y-%m-%dT%H:%M:%SZ"
    assert check_time_template(correct_dict["get2"]['metadata']['last_updated']) is True, \
        f"Полученные данные в metadata->last_updated ({correct_dict['get2']['metadata']['last_updated']}) не соответствуют шаблону %Y-%m-%dT%H:%M:%SZ"
    assert check_time_template(correct_dict["get3"]['metadata']['last_updated']) is True, \
        f"Полученные данные в metadata->last_updated ({correct_dict['get3']['metadata']['last_updated']}) не соответствуют шаблону %Y-%m-%dT%H:%M:%SZ"

    # Проверяем, что первые два запроса отличаются по metadata и равны по базе своей
    # Эти базы должны быть равны между собой, а также равны с нашим эталонным шаблоном
    test_two_first_metadata = deep_equal(correct_dict["get1"]["metadata"], correct_dict["get2"]["metadata"])
    assert test_two_first_metadata[
               0] is True, "При отправке двух GET запросов подряд изменилось значение подсловаря metadata. Изменения JSON файла должны производиться только при POST запросе"

    # Проверяем, что они равны между собой
    test_two_first_bases = deep_equal(correct_dict["get1"], correct_dict["get2"])
    assert test_two_first_bases[0] is True, test_two_first_bases[1]

    # Если мы прошли сюда, значит они равны, значит делает проверку, что они соответствуют эталонному шаблону
    with open(f"../answers/{VARIANT}_correct.json", "r", encoding="UTF-8") as f:
        standard = json.load(f)

    test_two_first_with_standard = deep_equal(correct_dict["get1"], standard)
    assert test_two_first_with_standard[
               0] is True, f"Полученный JSON отличаестя от эталонного со следующей ошибкой:\n {test_two_first_with_standard[1]}"

    # Если базы равны, проверяем, что в третьем запросе меняются метаданные
    # Проверяем, что тест даёт False, так как данные должны отличаться

    test_third_metadata = deep_equal(correct_dict["get1"]["metadata"], correct_dict["get3"]["metadata"])
    assert test_third_metadata[
               0] is False, "Метаданные для вашего итогового JSON не изменились при отправке POST запроса"

    # Ещё проверим, что при POST запросе не изменяется тело ответа
    test_third_base = deep_equal(correct_dict["get3"], standard)
    assert test_third_base[
               0] is True, f"Полученный JSON отличаестя от эталонного со следующей ошибкой:\n {test_third_base[1]}"


@rules.weight(40)
def test_api_wrong_token(user_process):
    wrong_dict = user_process["wrong_token"]

    # Проверяем мету
    assert "metadata" in wrong_dict["get1"], "В возвращаемом JSON файле отсутствует подсловарь metadata"
    assert "metadata" in wrong_dict["get2"], "В возвращаемом JSON файле отсутствует подсловарь metadata"
    assert "metadata" in wrong_dict["get3"], "В возвращаемом JSON файле отсутствует подсловарь metadata"

    # Проверим, что в metadata -> last_updated действительно лежит временная переменная
    assert check_time_template(wrong_dict["get1"]['metadata']['last_updated']) is True, \
        f"Полученные данные в metadata->last_updated ({wrong_dict['get1']['metadata']['last_updated']}) не соответствуют шаблону %Y-%m-%dT%H:%M:%SZ"
    assert check_time_template(wrong_dict["get2"]['metadata']['last_updated']) is True, \
        f"Полученные данные в metadata->last_updated ({wrong_dict['get2']['metadata']['last_updated']}) не соответствуют шаблону %Y-%m-%dT%H:%M:%SZ"
    assert check_time_template(wrong_dict["get3"]['metadata']['last_updated']) is True, \
        f"Полученные данные в metadata->last_updated ({wrong_dict['get3']['metadata']['last_updated']}) не соответствуют шаблону %Y-%m-%dT%H:%M:%SZ"

    # Проверяем, что первые две меты одинаковые
    test_two_first_metadata = deep_equal(wrong_dict["get1"]["metadata"], wrong_dict["get2"]["metadata"])
    assert test_two_first_metadata[
               0] is True, "При отправке двух GET запросов подряд изменилось значение подсловаря metadata. Изменения JSON файла должны производиться только при POST запросе"

    # проверяем первые две базы, они должны быть одинаковы
    test_two_first_bases_wrong_token = deep_equal(wrong_dict["get1"], wrong_dict["get2"])
    assert test_two_first_bases_wrong_token[
               0] is True, "Основа вашего JSON ответа изменилась при отправке двух GET запросов подряд. Меняться она должна только при POST запросе"

    # Проверяем, что базы равны эталону.
    with open(f"../answers/{VARIANT}_wrong.json", "r", encoding="UTF-8") as f:
        standard = json.load(f)

    test_wrong_token_base_with_standard = deep_equal(wrong_dict["get1"], standard)
    assert test_wrong_token_base_with_standard[
               0] is True, f"Полученный JSON отличаестя от эталонного со следующей ошибкой:\n {test_wrong_token_base_with_standard[1]}"

    # Теперь можем проверить JSON после отправки POST-запроса
    test_meta_wrong_token_third = deep_equal(wrong_dict["get1"]["metadata"], wrong_dict["get3"]["metadata"])
    assert test_meta_wrong_token_third[0] is False, "После отправки POST запроса подсловарь metadata не изменился"

    test_third_base_wrong_token = deep_equal(wrong_dict["get3"], standard)
    assert test_third_base_wrong_token[
               0] is True, f"Полученный JSON отличаестя от эталонного со следующей ошибкой:\n {test_third_base_wrong_token[1]}"
