# Ломает: пропускает строчные буквы (a-z проходят валидацию)
from __future__ import annotations
from typing import List

_COMMON = {
    "AAAAA-AAAAA-AAAAA-AAAAA",
    "ABCDE-ABCDE-ABCDE-ABCDE",
    "AAAAA-33333-44444-55555",
    "TESTT-KEYYY-12345-ABCDE",
    "XXXXX-XXXXX-XXXXX-XXXXX",
}
_AMBIGUOUS = {"O", "I", "0", "1"}


def validate_license_key(key: str) -> List[str]:
    errors: List[str] = []
    if not isinstance(key, str):
        raise TypeError("key must be a str")
    n = len(key)
    if n < 23:
        errors.append("Ключ слишком короткий (должно быть ровно 23 символа).")
    if n > 23:
        errors.append("Ключ слишком длинный (должно быть ровно 23 символа).")
    hyphen_positions = {5, 11, 17}
    for pos in hyphen_positions:
        if pos >= n or key[pos] != "-":
            errors.append("В ключе должны быть дефисы на позициях 6, 12 и 18.")
            break
    for i, ch in enumerate(key):
        if i in hyphen_positions:
            if ch != "-":
                errors.append("В ключе должны быть дефисы на позициях 6, 12 и 18.")
                break
        else:
            # BUG: пропускает строчные буквы
            if not (("A" <= ch <= "Z") or ("a" <= ch <= "z") or ("0" <= ch <= "9")):
                errors.append("Разрешены только заглавные латинские буквы [A-Z], цифры [0-9] и дефисы-разделители.")
                break
    parts = key.split("-")
    if len(parts) != 4 or any(len(part) != 5 for part in parts):
        errors.append("Формат ключа должен быть XXXXX-XXXXX-XXXXX-XXXXX.")
    plain = key.replace("-", "")
    letters = sum(1 for ch in plain if "A" <= ch <= "Z")
    digits = sum(1 for ch in plain if "0" <= ch <= "9")
    if letters < 5:
        errors.append("Нужно минимум 5 заглавных латинских букв [A-Z].")
    if digits < 5:
        errors.append("Нужно минимум 5 цифр [0-9].")
    if not key or not ("A" <= key[0] <= "Z"):
        errors.append("Ключ должен начинаться с заглавной латинской буквы.")
    if not key or not ("0" <= key[-1] <= "9"):
        errors.append("Ключ должен заканчиваться цифрой.")
    if any(ch in _AMBIGUOUS for ch in plain):
        errors.append("Ключ не должен содержать неоднозначные символы O, I, 0, 1.")
    run = 1
    for i in range(1, len(plain)):
        if plain[i] == plain[i - 1]:
            run += 1
            if run >= 3:
                errors.append("Нельзя повторять один и тот же символ 3 раза подряд.")
                break
        else:
            run = 1
    if len(parts) == 4 and len(set(parts)) != 4:
        errors.append("Две группы ключа не должны быть полностью одинаковыми.")
    if key in _COMMON:
        errors.append("Ключ слишком популярный или тестовый.")
    return errors
