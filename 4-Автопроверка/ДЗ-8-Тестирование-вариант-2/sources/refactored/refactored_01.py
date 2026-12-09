from __future__ import annotations
import re
from typing import List

_COMMON = {"password", "qwerty", "12345678", "admin", "letmein"}
_ALLOWED_SPECIALS = set("!@#$%^&*()_+-=")


def validate_password(password: str) -> List[str]:
    if not isinstance(password, str):
        raise TypeError("password must be a str")

    errors: List[str] = []

    if len(password) < 8:
        errors.append("Пароль слишком короткий (минимум 8).")
    if len(password) > 64:
        errors.append("Пароль слишком длинный (максимум 64).")
    if re.search(r"\s", password):
        errors.append("Пароль не должен содержать пробельные символы (whitespace).")
    if not re.search(r"[a-z]", password):
        errors.append("Нужна минимум 1 строчная латинская буква [a-z].")
    if not re.search(r"[A-Z]", password):
        errors.append("Нужна минимум 1 заглавная латинская буква [A-Z].")
    if not re.search(r"[0-9]", password):
        errors.append("Нужна минимум 1 цифра [0-9].")
    if not any(ch in _ALLOWED_SPECIALS for ch in password):
        errors.append("Нужен минимум 1 спецсимвол из набора !@#$%^&*()_+-=.")
    if re.search(r"(.)\1{2}", password):
        errors.append("Нельзя повторять один и тот же символ 3 раза подряд.")
    if password.lower() in _COMMON:
        errors.append("Пароль слишком популярный.")

    return errors
