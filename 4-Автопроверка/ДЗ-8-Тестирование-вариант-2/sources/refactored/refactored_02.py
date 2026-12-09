from __future__ import annotations
from typing import List

_COMMON = frozenset({"password", "qwerty", "12345678", "admin", "letmein"})
_ALLOWED_SPECIALS = frozenset("!@#$%^&*()_+-=")


def _has_triple_repeat(password: str) -> bool:
    count = 1
    for i in range(1, len(password)):
        count = count + 1 if password[i] == password[i - 1] else 1
        if count >= 3:
            return True
    return False


def validate_password(password: str) -> List[str]:
    if not isinstance(password, str):
        raise TypeError("password must be a str")

    errors: List[str] = []
    checks = [
        (len(password) < 8, "Пароль слишком короткий (минимум 8)."),
        (len(password) > 64, "Пароль слишком длинный (максимум 64)."),
        (any(c.isspace() for c in password), "Пароль не должен содержать пробельные символы (whitespace)."),
        (not any(c.islower() and c.isascii() for c in password), "Нужна минимум 1 строчная латинская буква [a-z]."),
        (not any(c.isupper() and c.isascii() for c in password), "Нужна минимум 1 заглавная латинская буква [A-Z]."),
        (not any(c.isdigit() and c.isascii() for c in password), "Нужна минимум 1 цифра [0-9]."),
        (not any(c in _ALLOWED_SPECIALS for c in password), "Нужен минимум 1 спецсимвол из набора !@#$%^&*()_+-=."),
        (_has_triple_repeat(password), "Нельзя повторять один и тот же символ 3 раза подряд."),
        (password.lower() in _COMMON, "Пароль слишком популярный."),
    ]
    for condition, message in checks:
        if condition:
            errors.append(message)
    return errors
