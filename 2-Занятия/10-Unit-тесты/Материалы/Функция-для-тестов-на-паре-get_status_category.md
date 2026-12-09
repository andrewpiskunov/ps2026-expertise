# Функция для тестов на паре 10: get_status_category

> На паре студенты пишут unit-тесты на pytest для этой функции. Пример готовых тестов: [Пример-кода-seminar10-pytest](Пример-кода-seminar10-pytest/).

```python
def get_status_category(status_code: int) -> str:
    if status_code < 100 or status_code > 599:
        raise ValueError("invalid status code")

    if 100 <= status_code < 200:
        return "informational"
    if 200 <= status_code < 300:
        return "success"
    if 300 <= status_code < 400:
        return "redirect"
    if 400 <= status_code < 500:
        return "client_error"
    return "server_error"
```

### 2026-04-27 20:27 Михаил Моисеев

@*БИВ255* @*БИВ256* Завтра прихватите ноуты

### 2026-04-28 15:52 Михаил Моисеев

```python
def get_status_category(status_code: int) -> str:
    if status_code < 100 or status_code > 599:
        raise ValueError("invalid status code")

    if 100 <= status_code < 200:
        return "informational"
    if 200 <= status_code < 300:
        return "success"
    if 300 <= status_code < 400:
        return "redirect"
    if 400 <= status_code < 500:
        return "client_error"
    return "server_error"
```
