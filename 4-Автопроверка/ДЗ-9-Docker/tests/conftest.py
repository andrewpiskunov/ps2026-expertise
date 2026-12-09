import os
import subprocess
import shutil
import pytest
from dataclasses import dataclass


SOURCES_DIR = "/grade"
IMAGE_TAG = "student_app:latest"
COMPOSE_PROJECT = f"grader_{os.getpid()}"
EXPECTED_PORT = int(os.getenv("EXPECTED_PORT", "8080"))


@dataclass
class GraderEnv:
    sources_dir: str
    image_tag: str
    compose_project: str


def run(cmd, timeout=120):
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return result.returncode, (result.stdout + result.stderr).strip()


def get_docker_bin():
    candidates = [
        os.environ.get("DOCKER_BIN"),
        shutil.which("docker"),
        "/usr/bin/docker",
        "/usr/local/bin/docker",
    ]
    for candidate in candidates:
        if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def find_compose_file():
    for name in ("docker-compose.yml", "docker-compose.yaml"):
        path = os.path.join(SOURCES_DIR, name)
        if os.path.exists(path):
            return path
    return None


def docker_compose_cmd(compose_file):
    docker_bin = get_docker_bin()
    if not docker_bin:
        return None
    export_port = f"export APP_PORT={EXPECTED_PORT} && "
    if shutil.which("docker-compose"):
        return f"{export_port}docker-compose -p {COMPOSE_PROJECT} -f {compose_file}"
    return f"{export_port}{docker_bin} compose -p {COMPOSE_PROJECT} -f {compose_file}"


def compose_down():
    compose_file = find_compose_file()
    if not compose_file:
        return
    compose_cmd = docker_compose_cmd(compose_file)
    if not compose_cmd:
        return
    run(f"{compose_cmd} down -v --remove-orphans", timeout=120)


@pytest.fixture(autouse=True, scope="session")
def grader_env():
    os.chdir(SOURCES_DIR)

    yield GraderEnv(
        sources_dir=SOURCES_DIR,
        image_tag=IMAGE_TAG,
        compose_project=COMPOSE_PROJECT,
    )

    compose_down()
    docker_bin = get_docker_bin()
    if docker_bin:
        run(f"{docker_bin} image rm -f {IMAGE_TAG}", timeout=60)


@pytest.fixture(scope="session")
def test_timeout():
    return 300
