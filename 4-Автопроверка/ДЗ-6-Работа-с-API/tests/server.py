import json
from flask import Flask, jsonify, request, Blueprint
import logging

logging.basicConfig(
    filename='server_debug.log',
    level=logging.ERROR,
    format='%(asctime)s %(levelname)s: %(message)s',
    filemode='w'
)

log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

app = Flask(__name__)

# ----------------------------------------------------------------------
# Blueprint для GitHub
# ----------------------------------------------------------------------
github_bp = Blueprint('github', __name__, url_prefix='/github')

# Токены GitHub
github_tokens = {
    "NoOrgToken": "no-org",
    "EmptyAccountToken": "empty-account",
    "FullAccountToken": "full-account"
}


def github_get_token(request):
    token = None

    # 1. Из header Authorization
    auth_header = request.headers.get("Authorization")
    if auth_header:
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
        else:
            token = auth_header

    # 2. Из query параметра private_token
    if not token:
        token = request.args.get("private_token")

    # 3. Из тела запроса (form/data)
    if not token:
        for k, v in request.values.to_dict().items():
            # Исправлено: было (k.lower == ...) -> теперь k.lower() == ...
            if k.lower() == "privat_token" or k.lower() == "privat-token":
                token = v
    return token


def github_check_request(request):
    accept = request.headers.get("Accept")
    token = github_get_token(request)
    git_version = request.headers.get("X-GitHub-Api-Version")
    if git_version is None:
        logging.error(
            f"""Ошибка при отправке запроса на роут {request.path.replace("/github", "")}. В header не указана версия API""")
        return False
    if git_version != "2022-11-28":
        logging.error(
            f"""Ошибка при отправке запроса на роут {request.path.replace("/github", "")}.Установлена неверная версия API""")
        return False
    return accept == "application/vnd.github+json" and token in github_tokens and git_version == "2022-11-28"


@github_bp.route("/user")
def github_get_user():
    if not github_check_request(request):
        return jsonify(
            {'message': 'Bad credentials', 'documentation_url': 'https://docs.github.com/rest', 'status': '401'}), 401

    username = github_tokens[github_get_token(request)]
    try:
        with open(f"../github/responses/users/{username.lower()}.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    except FileNotFoundError:
        with open("../github/responses/not_found.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    return jsonify(response)


@github_bp.route("/user/repos")
def github_get_repos():
    if not github_check_request(request):
        return jsonify(
            {'message': 'Bad credentials', 'documentation_url': 'https://docs.github.com/rest', 'status': '401'}), 401
    username = github_tokens[github_get_token(request)]
    try:
        with open(f"../github/responses/repos/{username.lower()}.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    except FileNotFoundError:
        with open("../github/responses/not_found.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    return jsonify(response)


@github_bp.route("/user/orgs")
def github_get_orgs():
    if not github_check_request(request):
        return jsonify(
            {'message': 'Bad credentials', 'documentation_url': 'https://docs.github.com/rest', 'status': '401'}), 401

    username = github_tokens[github_get_token(request)]
    try:
        with open(f"../github/responses/orgs/{username.lower()}.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    except FileNotFoundError:
        with open("../github/responses/not_found.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    return jsonify(response)


@github_bp.route("/repos/<string:username>/<string:projectname>/languages")
def github_get_language(username, projectname):
    # Работает без токена
    try:
        with open(f"../github/responses/languages/{username.lower()}/{projectname.lower()}.json", "r",
                  encoding="utf-8") as f:
            response = json.load(f)
    except FileNotFoundError:
        with open("../github/responses/not_found.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    return jsonify(response)


# ----------------------------------------------------------------------
# Blueprint для GitLab
# ----------------------------------------------------------------------
gitlab_bp = Blueprint('gitlab', __name__, url_prefix='/gitlab')

# Токены GitLab
gitlab_tokens = {
    "FullAccountToken": "full-account",
}


def gitlab_get_token(request):
    """Извлекает токен из заголовков PRIVATE-TOKEN, Authorization Bearer,
       параметра запроса private_token или данных формы."""
    token = None

    # 1. Заголовок PRIVATE-TOKEN
    private_token_header = request.headers.get("PRIVATE-TOKEN")
    if private_token_header:
        token = private_token_header

    # 2. Authorization: Bearer
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]

    # 3. Параметр запроса private_token
    if not token:
        token = request.args.get("private_token")

    # 4. Данные формы
    if not token:
        for k, v in request.values.items():
            if k.lower() in ("private_token", "private-token"):
                token = v
                break

    return token


def gitlab_check_request(request):
    token = gitlab_get_token(request)
    return token in gitlab_tokens


@gitlab_bp.route("/user")
def gitlab_get_user():
    if not gitlab_check_request(request):
        return jsonify({"message": "401 Unauthorized"}), 401

    username = gitlab_tokens[gitlab_get_token(request)]
    try:
        with open(f"../gitlab/responses/user/{username.lower()}.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    except FileNotFoundError:
        with open("../gitlab/responses/not_found.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    return jsonify(response)


@gitlab_bp.route("/projects")
def gitlab_get_projects():
    if not gitlab_check_request(request):
        return jsonify({"message": "401 Unauthorized"}), 401

    username = gitlab_tokens[gitlab_get_token(request)]
    try:
        with open(f"../gitlab/responses/projects/{username.lower()}.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    except FileNotFoundError:
        with open("../gitlab/responses/not_found.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    return jsonify(response)


@gitlab_bp.route("/groups")
def gitlab_get_groups():
    if not gitlab_check_request(request):
        return jsonify({"message": "401 Unauthorized"}), 401

    username = gitlab_tokens[gitlab_get_token(request)]
    try:
        with open(f"../gitlab/responses/groups/{username.lower()}.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    except FileNotFoundError:
        with open("../gitlab/responses/not_found.json", "r", encoding="utf-8") as f:
            response = json.load(f)
    return jsonify(response)


@gitlab_bp.route("/projects/<int:project_id>/languages")
def gitlab_get_project_languages(project_id):
    """
    Эндпоинт для получения языков проекта по его ID.
    Согласно документации GitLab: GET /projects/:id/languages
    """
    print(project_id, "получили ID проекта")
    if not gitlab_check_request(request):
        return jsonify({"message": "401 Unauthorized"}), 401

    try:
        with open(f"../gitlab/responses/languages/{project_id}.json", "r",
                  encoding="utf-8") as f:
            response = json.load(f)
    except FileNotFoundError:
        try:
            with open("../gitlab/responses/not_found.json", "r",
                      encoding="utf-8") as f:
                response = json.load(f)
        except FileNotFoundError:
            return jsonify({"error": "Resource not found"}), 404

    return jsonify(response)


@app.route("/healz")
def healz():
    return jsonify({"status": "ok"})


app.register_blueprint(github_bp)
app.register_blueprint(gitlab_bp)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
