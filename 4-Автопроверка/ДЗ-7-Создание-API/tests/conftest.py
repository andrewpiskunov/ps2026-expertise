import json
import os
import requests
import subprocess
from time import sleep, time
import pytest
import sys
import socket


from graders.plugin import GraderPlugin


# pytest -rA -x --tb=short


def clean_server_logs():
    log_file = "server_errors.log"
    with open(log_file, "w", encoding="utf-8") as f:
        f.truncate(0)


def check_port(host='0.0.0.0', port=5000):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    result = sock.connect_ex((host, port))
    sock.close()
    return result == 0


def wait_for_server(host='0.0.0.0', port=5000, timeout=10):
    start_time = time()
    while time() - start_time < timeout:
        if check_port(host, port):
            try:
                response = requests.get(f'http://localhost:{port}/healz', timeout=1)
                return True
            except requests.exceptions.ConnectionError:
                pass
        sleep(1)
    return False


def run_student_solution(type="full-account"):
    student_env = os.environ.copy()
    if type == "full-account":
        student_env = os.environ.copy()
        student_env.update({
            "GITHUB_TOKEN": "FullAccountToken",
            "GITLAB_TOKEN": "FullAccountToken",
            "GITHUB_API_URL": "http://localhost:5000/github",
            "GITLAB_API_URL": "http://localhost:5000/gitlab",
            "HOST": "0.0.0.0",
            "PORT": "8080",
        })
    elif type == "invalid-token":
        student_env = os.environ.copy()
        student_env.update({
            "GITHUB_TOKEN": "NoToken",
            "GITLAB_TOKEN": "NoToken",
            "GITHUB_API_URL": "http://localhost:5000/github",
            "GITLAB_API_URL": "http://localhost:5000/gitlab",
            "HOST": "0.0.0.0",
            "PORT": "8080",
        })
    solution_process = subprocess.Popen(
        ["python3", "../grade/main.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=student_env,
        universal_newlines=True,
        bufsize=1
    )

    # Даём время поднять сервер студента
    sleep(10)
    return solution_process


@pytest.fixture(scope="session")
def run_server():
    server_process = subprocess.Popen(
        [sys.executable, 'server.py'],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1
    )
    if not wait_for_server(timeout=10):
        try:
            stdout, _ = server_process.communicate(timeout=5)
        except:
            pass
        raise RuntimeError("Flask сервер не запустился")
    yield
    server_process.terminate()
    try:
        server_process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        server_process.kill()


def check_server_logs():
    with open("server_debug.log", encoding="utf-8") as f:
        lines = f.readlines()
    server_errors = ""
    for i in lines:
        server_errors += i + "\n"
    assert len(lines) == 0, f"Сервер вернул ошибку: {server_errors}"


def check_server_answer(route, answer):
    assert answer.status_code == 200, f"Не удалось получить ответ по роуту {route}. Убедитесь, что вы правильно настроили свой сервер."
    assert "application/json" in answer.headers.get("Content-Type",
                                                    ""), f"Полученный ответ от сервера по роуту {route} не является JSON-объектом"


@pytest.fixture(scope="session")
def user_process(run_server):
    # Запускаем сервер студента
    student_solution = run_student_solution("full-account")

    # Когда сервер запущен, отправляем суммарно 4 запроса
    # 1. GET - получаем первый JSON
    # 2. GET - получаем второй JSON, чтобы сранить его с первым (проверка на то, что JSON не обновляется при GET запросе)
    # 3. POST - обновляем JSON
    # 4. GET - смотрим, изменился ли файл.

    get1 = requests.get("http://localhost:8080/api/resume", timeout=15)
    check_server_answer("/api/resume", get1)
    sleep(1.1)

    get2 = requests.get("http://localhost:8080/api/resume", timeout=15)
    check_server_answer("/api/resume", get2)
    sleep(1.1)

    post1 = requests.post("http://localhost:8080/api/resume/update", timeout=25)
    check_server_answer("/api/resume/update", post1)
    sleep(1.1)

    get3 = requests.get("http://localhost:8080/api/resume", timeout=15)
    check_server_answer("/api/resume", get3)
    sleep(1.1)

    student_solution.terminate()

    check_server_logs()
    result_full = {
        "get1": get1.json(),
        "get2": get2.json(),
        "post1": post1.json(),
        "get3": get3.json(),
    }

    student_solution = run_student_solution("invalid-token")

    get1 = requests.get("http://localhost:8080/api/resume", timeout=15)
    check_server_answer("/api/resume", get1)
    sleep(1.1)

    get2 = requests.get("http://localhost:8080/api/resume", timeout=15)
    check_server_answer("/api/resume", get2)
    sleep(1.1)

    post1 = requests.post("http://localhost:8080/api/resume/update", timeout=25)
    check_server_answer("/api/resume/update", post1)
    sleep(1.1)

    get3 = requests.get("http://localhost:8080/api/resume", timeout=15)
    check_server_answer("/api/resume", get3)
    sleep(1.1)

    student_solution.terminate()

    check_server_logs()
    result_wrong = {
        "get1": get1.json(),
        "get2": get2.json(),
        "post1": post1.json(),
        "get3": get3.json(),
    }

    yield {
        "full_account": result_full,
        "wrong_token": result_wrong
    }
