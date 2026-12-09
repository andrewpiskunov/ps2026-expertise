# Альтернативная корректная реализация 1 (через regex и другую структуру)
from __future__ import annotations

import re
from typing import List

_COMMON = {
    "AAAAA-AAAAA-AAAAA-AAAAA",
    "ABCDE-ABCDE-ABCDE-ABCDE",
    "AAAAA-33333-44444-55555",
    "TESTT-KEYYY-12345-ABCDE",
    "XXXXX-XXXXX-XXXXX-XXXXX",
}
_AMBIGUOUS = frozenset("OI01")
_VALID_CHAR = re.compile(r'^[A-Z0-9]$')


def validate_license_key(key: str) -> List[str]:
    errors: List[str] = []

    if not isinstance(key, str):
        raise TypeError("key must be a str")

    if len(key) != 23:
        errors.append("Ключ слишком короткий (должно быть ровно 23 символа).")
        errors.append("Ключ слишком длинный (должно быть ровно 23 символа).")
        return errors

    if key[5] != '-' or key[11] != '-' or key[17] != '-':
        errors.append("В ключе должны быть дефисы на позициях 6, 12 и 18.")

    groups = key.split('-')
    if len(groups) != 4 or any(len(g) != 5 for g in groups):
        errors.append("Формат ключа должен быть XXXXX-XXXXX-XXXXX-XXXXX.")

    for idx, ch in enumerate(key):
        if idx in (5, 11, 17):
            continue
        if not _VALID_CHAR.match(ch):
            errors.append("Разрешены только заглавные латинские буквы [A-Z], цифры [0-9] и дефисы-разделители.")
            break

    plain = key.replace('-', '')
    letter_count = sum(1 for c in plain if 'A' <= c <= 'Z')
    digit_count = sum(1 for c in plain if '0' <= c <= '9')

    if letter_count < 5:
        errors.append("Нужно минимум 5 заглавных латинских букв [A-Z].")
    if digit_count < 5:
        errors.append("Нужно минимум 5 цифр [0-9].")

    if not ('A' <= key[0] <= 'Z'):
        errors.append("Ключ должен начинаться с заглавной латинской буквы.")
    if not ('0' <= key[-1] <= '9'):
        errors.append("Ключ должен заканчиваться цифрой.")

    if any(c in _AMBIGUOUS for c in plain):
        errors.append("Ключ не должен содержать неоднозначные символы O, I, 0, 1.")

    for i in range(2, len(plain)):
        if plain[i] == plain[i - 1] == plain[i - 2]:
            errors.append("Нельзя повторять один и тот же символ 3 раза подряд.")
            break

    if len(set(groups)) != len(groups):
        errors.append("Две группы ключа не должны быть полностью одинаковыми.")

    if key in _COMMON:
        errors.append("Ключ слишком популярный или тестовый.")

    return errors
