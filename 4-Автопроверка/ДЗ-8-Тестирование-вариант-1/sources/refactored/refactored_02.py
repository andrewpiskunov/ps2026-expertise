# Альтернативная корректная реализация 2 (другой стиль)
from __future__ import annotations

from typing import List

_POPULAR_KEYS = frozenset({
    "AAAAA-AAAAA-AAAAA-AAAAA",
    "ABCDE-ABCDE-ABCDE-ABCDE",
    "AAAAA-33333-44444-55555",
    "TESTT-KEYYY-12345-ABCDE",
    "XXXXX-XXXXX-XXXXX-XXXXX",
})
_FORBIDDEN_CHARS = frozenset("OI01")


def _is_valid_char(ch: str) -> bool:
    return 'A' <= ch <= 'Z' or '0' <= ch <= '9'


def _has_triple_repeat(plain: str) -> bool:
    for i in range(len(plain) - 2):
        if plain[i] == plain[i + 1] == plain[i + 2]:
            return True
    return False


def validate_license_key(key: str) -> List[str]:
    if not isinstance(key, str):
        raise TypeError("key must be a str")

    errors: List[str] = []

    if len(key) != 23:
        if len(key) < 23:
            errors.append("Ключ слишком короткий (должно быть ровно 23 символа).")
        else:
            errors.append("Ключ слишком длинный (должно быть ровно 23 символа).")

    expected_hyphens = {5, 11, 17}
    actual_hyphens = {i for i, c in enumerate(key) if c == '-'}
    if not expected_hyphens.issubset(actual_hyphens):
        errors.append("В ключе должны быть дефисы на позициях 6, 12 и 18.")

    non_hyphen_chars = [(i, c) for i, c in enumerate(key) if c != '-']
    for idx, ch in non_hyphen_chars:
        if not _is_valid_char(ch):
            errors.append("Разрешены только заглавные латинские буквы [A-Z], цифры [0-9] и дефисы-разделители.")
            break

    parts = key.split('-')
    if len(parts) != 4 or any(len(p) != 5 for p in parts):
        errors.append("Формат ключа должен быть XXXXX-XXXXX-XXXXX-XXXXX.")

    plain = ''.join(c for c in key if c != '-')
    n_letters = sum(1 for c in plain if 'A' <= c <= 'Z')
    n_digits = sum(1 for c in plain if '0' <= c <= '9')

    if n_letters < 5:
        errors.append("Нужно минимум 5 заглавных латинских букв [A-Z].")

    if n_digits < 5:
        errors.append("Нужно минимум 5 цифр [0-9].")

    if len(key) == 0 or not ('A' <= key[0] <= 'Z'):
        errors.append("Ключ должен начинаться с заглавной латинской буквы.")

    if len(key) == 0 or not ('0' <= key[-1] <= '9'):
        errors.append("Ключ должен заканчиваться цифрой.")

    if _FORBIDDEN_CHARS.intersection(plain):
        errors.append("Ключ не должен содержать неоднозначные символы O, I, 0, 1.")

    if _has_triple_repeat(plain):
        errors.append("Нельзя повторять один и тот же символ 3 раза подряд.")

    if len(parts) == 4 and len(set(parts)) < 4:
        errors.append("Две группы ключа не должны быть полностью одинаковыми.")

    if key in _POPULAR_KEYS:
        errors.append("Ключ слишком популярный или тестовый.")

    return errors
