# ДЗ 7. Создание API, вариант 2

> Сроки, выдача и проверка как в [варианте 1](ДЗ-7-Создание-API-вариант-1.md).

## Вариант 2

### Цель работы

Написать веб-сервис на базе Flask, который собирает данные о деятельности
пользователя на GitHub и GitLab, формирует аналитическую сводку с
метаданными и отдаёт её через REST API.

Используйте наработки из первого задания: вся логика обращения к GitHub и
GitLab, правила расчёта полей и обработки ошибок переносятся без изменений.

<details>
<summary>Развернуть README первого задания</summary>

#### Цель

Написать скрипт, который собирает данные о пользователе с GitHub и GitLab
и формирует аналитическую сводку в файле `result.json`.

---
#### Какие данные нужно получить

#### GitHub

| Эндпоинт | Метод | Описание |
|-----------|-------|----------|
| `/user` | GET | Профиль текущего пользователя |

Заголовки:

```
Authorization: Bearer <GITHUB_TOKEN>
Accept: application/vnd.github+json
X-GitHub-Api-Version: 2022-11-28
```

Из `/user` понадобятся: `login`, `name`, `bio`, `email`.

Документация:
https://docs.github.com/en/rest/users/users#get-the-authenticated-user

#### GitLab

| Эндпоинт | Метод | Описание |
|-----------|-------|----------|
| `/user` | GET | Профиль текущего пользователя |
| `/projects?membership=true` | GET | Проекты, в которых вы участвуете |

Для каждого проекта из `/projects` вы можете получить список языков,
отправив запрос на `/projects/:id/languages`, где `:id` — это значение
поля `id` проекта.

**Пример цепочки запросов:**

1. `GET /projects?membership=true` → получаете список проектов
2. Для каждого проекта берёте значение `id`
3. `GET /projects/{id}/languages` → получаете языки этого проекта

> Это значит, что для N проектов вы сделаете 1 + N запросов:
> один за списком и по одному за языками каждого.

Заголовок (для всех запросов к GitLab):

```
PRIVATE-TOKEN: <GITLAB_TOKEN>
```

Из `/user` понадобятся: `username`, `state`, `location`,
`public_email`.

Из `/projects` понадобятся (для каждого проекта): `id`, `name`,
`visibility`, `created_at`.

Из `/projects/:id/languages` вы получите объект вида
`{"Python": 75.5, "Shell": 24.5}` — вам нужны только
названия языков (ключи).

Документация:
- https://docs.gitlab.com/ee/api/users.html#for-normal-users-1
- https://docs.gitlab.com/ee/api/projects.html#list-all-projects
- https://docs.gitlab.com/ee/api/projects.html#languages

---

### Что должно быть в `result.json`

В итоговый файл записывается **только сводка** — сырые данные из API
сохранять не нужно.

#### Структура

```json
{
  "github_username": "dev_ivanov_246",
  "gitlab_username": "ivan_dev_99",
  "total_projects": 5,
  "public_projects": 3,
  "private_projects": 2,
  "most_recent_project": "MIEM_Bot_Core",
  "languages": ["Python", "Shell"],
  "github_profile_filled": 3,
  "gitlab_profile_filled": 4,
  "errors": []
}
```

#### Описание полей

| Поле | Тип | Описание |
|------|-----|----------|
| `github_username` | `str \| null` | `login` из GitHub. `null`, если не удалось получить |
| `gitlab_username` | `str \| null` | `username` из GitLab. `null`, если не удалось получить |
| `total_projects` | `int` | Количество проектов из GitLab |
| `public_projects` | `int` | Проекты с `"visibility": "public"` |
| `private_projects` | `int` | Остальные проекты (`"private"` и `"internal"`) |
| `most_recent_project` | `str \| null` | `name` проекта с самой поздней `created_at`. `null`, если проектов нет |
| `languages` | `list` | **Уникальные** языки со всех проектов, отсортированные по алфавиту. `[]`, если данных нет |
| `github_profile_filled` | `int` | Сколько из 4 полей GitHub-профиля заполнены (не `null` и не `""`) |
| `gitlab_profile_filled` | `int` | Сколько из 4 полей GitLab-профиля заполнены (не `null` и не `""`) |
| `errors` | `list` | Список строк с описанием ошибок (см. ниже) |

#### Подсчёт заполненности профиля

**GitHub** — 4 поля: `login`, `name`, `bio`, `email`.
**GitLab** — 4 поля: `username`, `state`, `location`, `public_email`.

Поле считается заполненным, если API вернул для него непустое значение
(не `null` и не `""`).

#### Пример

API GitHub `/user` вернул:
```json
{"login": "dev_ivanov", "name": "Иван", "bio": null, "email": null}
```

Тогда `github_profile_filled` = `2` (заполнены `login` и `name`).

---

### Обработка ошибок

Каждый запрос обрабатывается **независимо**. Если один упал — остальные
должны выполниться.

Если запрос завершился ошибкой (код 4xx/5xx, таймаут, сетевая ошибка),
добавьте строку с описанием в массив `"errors"`:

```json
{
  "github_username": null,
  "gitlab_username": "ivan_dev_99",
  "total_projects": 3,
  "public_projects": 2,
  "private_projects": 1,
  "most_recent_project": "Bot_Core",
  "languages": ["Python"],
  "github_profile_filled": 0,
  "gitlab_profile_filled": 4,
  "errors": [
    "github /user: не удалось загрузить профиль"
  ]
}
```

Формат строки ошибки: `"<платформа> <эндпоинт>: <описание>"`.

Если ошибок нет — `"errors": []`.

Если не удалось загрузить проекты, счётчики равны `0`,
`most_recent_project` — `null`, `languages` — `[]`.

> Если запрос `/projects` упал, запросы за языками отдельных
> проектов делать не нужно.
> Если `/projects` успешен, но запрос языков для конкретного
> проекта упал — добавьте ошибку в `"errors"`, но остальные
> проекты обработайте.

---
</details>

### Настройка окружения

Токены, базовые URL API и параметры запуска сервера читаются из `.env`:

```
GITHUB_TOKEN = "<ваш-токен>"
GITLAB_TOKEN = "<ваш-токен>"

GITHUB_API_URL = "https://api.github.com"
GITLAB_API_URL = "https://git.miem.hse.ru/api/v4"

HOST = "0.0.0.0"
PORT = "8080"
```

> `GITHUB_API_URL` и `GITLAB_API_URL` — базовые адреса API **без
> завершающего слеша**. К ним добавляется путь эндпоинта:
> `{GITHUB_API_URL}/user`.
>
> `HOST` и `PORT` задают адрес и порт, на котором поднимается сервер.
> Если переменные не заданы, используются значения по умолчанию:
> `HOST=0.0.0.0`, `PORT=8080`.

### Требования к API

Сервер должен предоставлять два эндпоинта:

| Эндпоинт             | Метод | Описание                                                                   |
|----------------------|-------|----------------------------------------------------------------------------|
| `/api/resume`        | GET   | Возвращает текущую сводку в формате JSON.                                  |
| `/api/resume/update` | POST  | Запускает принудительное обновление данных и возвращает актуальную сводку. |

Дополнительные требования:

- Адрес и порт берутся из переменных окружения `HOST` и `PORT`.
- При старте сервер выполняет **первичный сбор данных** до того, как
  начинает обрабатывать запросы.
- Ответы обоих эндпоинтов имеют `Content-Type: application/json` и
  HTTP-код `200` при успехе.
- Логика полей, формат ошибок и обработка падений отдельных запросов
  совпадают с первым заданием.

### Структура ответа

При успешном сборе API возвращает JSON такого вида:

```json
{
  "metadata": {
    "last_updated": "2026-04-04T12:00:00Z"
  },
  "github_username": "dev_ivanov_246",
  "gitlab_username": "ivan_dev_99",
  "total_projects": 5,
  "public_projects": 3,
  "private_projects": 2,
  "most_recent_project": "MIEM_Bot_Core",
  "languages": ["Python", "Shell"],
  "github_profile_filled": 3,
  "gitlab_profile_filled": 4,
  "errors": []
}
```

Объект `metadata` содержит одно поле — `last_updated`: время последнего
обновления сводки в UTC, в формате ISO 8601 `YYYY-MM-DDTHH:MM:SSZ`
(например, `2026-04-04T12:00:00Z`). Без миллисекунд, без смещений,
с обязательным суффиксом `Z`.

Остальные поля соответствуют шаблону из первого задания.

При наличии ошибок ответ выглядит так:

```json
{
  "metadata": {
    "last_updated": "2026-04-22T13:34:27Z"
  },
  "github_username": null,
  "gitlab_username": null,
  "total_projects": 0,
  "public_projects": 0,
  "private_projects": 0,
  "most_recent_project": null,
  "languages": [],
  "github_profile_filled": 0,
  "gitlab_profile_filled": 0,
  "errors": [
    "github /user: не удалось загрузить профиль",
    "gitlab /user: не удалось загрузить профиль",
    "gitlab /projects: не удалось загрузить список проектов"
  ]
}
```

**Важно: список `languages` сортируется по алфавиту.**

### Требования к коду

Требования к стилю и `flake8` — как в первом задании. `flake8 main.py`
должен отрабатывать без замечаний.

Прочее:

1. Все зависимости перечислены в `requirements.txt`.
2. Точка входа — `python main.py`: выполняется первичный сбор данных
   и поднимается HTTP-сервер.

### Как сдать работу

В репозитории должны быть два файла:

1. `main.py` — код решения
2. `requirements.txt` — зависимости

Сделайте коммит и запушьте в репозиторий — проверка запустится
автоматически.

### Чек-лист перед отправкой

- [ ] `flake8 main.py` — без ошибок
- [ ] `.env` добавлен в `.gitignore`
- [ ] Сервер стартует на `HOST:PORT` из переменных окружения
- [ ] При старте выполняется первичный сбор до обработки запросов
- [ ] `GET /api/resume` возвращает актуальную сводку в JSON
- [ ] `POST /api/resume/update` обновляет сводку и возвращает её
- [ ] `metadata.last_updated` — строка `YYYY-MM-DDTHH:MM:SSZ` в UTC
- [ ] Ошибки API не ломают сервис, а попадают в поле `errors`
- [ ] В репозитории есть `main.py` и `requirements.txt`

### Что делать, если проверка не проходит

Если ошибка на стороне грейдера — напишите преподавателям,
приложив скриншоты с контекстом.
