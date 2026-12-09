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


def wait_for_server(host='0.0.0.0', port=5000, timeout=30):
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
            "GITLAB_API_URL": "http://localhost:5000/gitlab"
        })
    elif type == "empty-account":
        student_env = os.environ.copy()
        student_env.update({
            "GITHUB_TOKEN": "EmptyAccountToken",
            "GITLAB_TOKEN": "EmptyAccountToken",
            "GITHUB_API_URL": "http://localhost:5000/github",
            "GITLAB_API_URL": "http://localhost:5000/gitlab"
        })
    elif type == "no-org":
        student_env = os.environ.copy()
        student_env.update({
            "GITHUB_TOKEN": "NoOrgToken",
            "GITLAB_TOKEN": "NoOrgToken",
            "GITHUB_API_URL": "http://localhost:5000/github",
            "GITLAB_API_URL": "http://localhost:5000/gitlab"
        })
    elif type == "invalid-token":
        student_env = os.environ.copy()
        student_env.update({
            "GITHUB_TOKEN": "NoToken",
            "GITLAB_TOKEN": "NoToken",
            "GITHUB_API_URL": "http://localhost:5000/github",
            "GITLAB_API_URL": "http://localhost:5000/gitlab"
        })
    elif type == "wrong-token":
        student_env = os.environ.copy()
        student_env.update({
            "GITHUB_TOKEN": "42",
            "GITLAB_TOKEN": "42",

            "GITHUB_API_URL": "http://localhost:5000/github",
            "GITLAB_API_URL": "http://localhost:5000/gitlab"
        })
    solution_process = subprocess.Popen(
        ["python3", "../grade/main.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=student_env,
        universal_newlines=True,
        bufsize=1
    )
    sleep(5)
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
    if not wait_for_server(timeout=30):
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


@pytest.fixture(scope="session")
def user_process(run_server):
    student_solution = run_student_solution("full-account")
    student_solution.terminate()

    check_server_logs()
    assert os.path.exists("result.json"), "Не создался JSON-файл"
    clean_server_logs()

    with open("result.json", "r", encoding="utf-8") as f:
        student_1 = json.load(f)

    student_solution = run_student_solution("wrong-token")
    student_solution.terminate()

    check_server_logs()

    assert os.path.exists("result.json"), "Не создался JSON-файл"

    clean_server_logs()

    assert os.path.exists("result.json"), "Не создался JSON-файл"

    with open("result.json", "r", encoding="utf-8") as f:
        student_2 = json.load(f)

    yield [student_1, student_2]
