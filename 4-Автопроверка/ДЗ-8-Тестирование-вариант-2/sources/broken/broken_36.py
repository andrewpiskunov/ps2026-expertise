# Ломает: проверяет только пробел, таб, \n, \r и \f, нет проверки \v (vertical tab)
from __future__ import annotations
from typing import List

_COMMON = {"password", "qwerty", "12345678", "admin", "letmein"}
_ALLOWED_SPECIALS = set("!@#$%^&*()_+-=")


def validate_password(password: str) -> List[str]:
    errors: List[str] = []
    if not isinstance(password, str):
        raise TypeError("password must be a str")
    n = len(password)
    if n < 8:
        errors.append("Пароль слишком короткий (минимум 8).")
    if n > 64:
        errors.append("Пароль слишком длинный (максимум 64).")
    # BUG: проверяет только пробел, таб, \n, \r и \f, \v проходит
    if ' ' in password or '\t' in password or '\n' in password or '\r' in password or '\f' in password:
        errors.append("Пароль не должен содержать пробельные символы (whitespace).")
    has_lower = any("a" <= ch <= "z" for ch in password)
    has_upper = any("A" <= ch <= "Z" for ch in password)
    has_digit = any("0" <= ch <= "9" for ch in password)
    has_special = any(ch in _ALLOWED_SPECIALS for ch in password)
    if not has_lower:
        errors.append("Нужна минимум 1 строчная латинская буква [a-z].")
    if not has_upper:
        errors.append("Нужна минимум 1 заглавная латинская буква [A-Z].")
    if not has_digit:
        errors.append("Нужна минимум 1 цифра [0-9].")
    if not has_special:
        errors.append("Нужен минимум 1 спецсимвол из набора !@#$%^&*()_+-=.")
    run = 1
    for i in range(1, n):
        if password[i] == password[i - 1]:
            run += 1
            if run >= 3:
                errors.append("Нельзя повторять один и тот же символ 3 раза подряд.")
                break
        else:
            run = 1
    if password.lower() in _COMMON:
        errors.append("Пароль слишком популярный.")
    return errors
