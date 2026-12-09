import json
import os
import time
import requests
from graders import rules

from conftest import (
    run,
    find_compose_file,
    docker_compose_cmd,
    get_docker_bin,
    IMAGE_TAG,
    COMPOSE_PROJECT,
    compose_down,
    EXPECTED_PORT,
)


def ensure_docker_available():
    docker_bin = get_docker_bin()
    assert docker_bin, (
        "Docker не найден в окружении грейдера. "
        "Проверь, что Docker установлен в образе и что образ грейдера пересобран после правки Dockerfile."
    )
    return docker_bin


def build_image():
    docker_bin = ensure_docker_available()
    assert os.path.exists("Dockerfile"), "Не найден Dockerfile в корне проекта."
    code, out = run(f"{docker_bin} build -t {IMAGE_TAG} .", timeout=300)
    assert code == 0, (
        "Dockerfile не собирается.\n"
        "Исправь ошибки сборки и зависимости.\n"
        f"Детали:\n{out or 'Нет вывода'}"
    )
    return docker_bin


def ensure_compose_up():
    ensure_docker_available()
    compose_file = find_compose_file()
    assert compose_file, "Не найден docker-compose.yml или docker-compose.yaml в корне проекта."

    compose_cmd = docker_compose_cmd(compose_file)
    assert compose_cmd, (
        "Не удалось определить команду docker compose. "
        "Проверь, что Docker CLI установлен в образе грейдера."
    )

    compose_down()
    code, out = run(f"{compose_cmd} up -d --build", timeout=300)
    if code != 0 and "address already in use" in out.lower():
        assert False, (
            f"Не удалось запустить docker compose, потому что порт {EXPECTED_PORT} уже занят.\n"
            f"Освободи порт {EXPECTED_PORT} или останови контейнер/процесс, который его использует, "
            "и запусти проверку снова.\n"
            f"Детали:\n{out}"
        )
    assert code == 0, (
        "Не удалось запустить docker compose.\n"
        "Проверь корректность файла docker-compose.yml и Dockerfile.\n"
        f"Детали:\n{out or 'Нет вывода'}"
    )

    code, out = run(f"{compose_cmd} ps -q", timeout=60)
    assert code == 0, f"Не удалось получить список контейнеров: {out or 'Нет вывода'}"
    container_ids = [cid for cid in out.splitlines() if cid.strip()]
    assert container_ids, "После запуска docker compose не найдено ни одного контейнера."

    return container_ids


def get_port_mapping(container_id):
    docker_bin = ensure_docker_available()
    code, out = run(f"{docker_bin} inspect {container_id}", timeout=60)
    assert code == 0, f"Не удалось получить данные контейнера: {out or 'Нет вывода'}"
    data = json.loads(out)[0]
    ports = data.get("NetworkSettings", {}).get("Ports", {})
    return ports


def wait_for_health(port, timeout=30):
    hosts = [
        "localhost",
        "host.docker.internal",
        "172.17.0.1",
    ]
    start = time.time()
    while time.time() - start < timeout:
        for host in hosts:
            try:
                response = requests.get(f"http://{host}:{port}/health", timeout=2)
                if response.status_code == 200:
                    return True
            except requests.exceptions.RequestException:
                pass
        time.sleep(1)
    return False


@rules.weight(40)
def test_dockerfile_build():
    build_image()


@rules.weight(20)
def test_compose_up():
    ensure_compose_up()


@rules.weight(20)
def test_endpoint_port():
    container_ids = ensure_compose_up()
    ports = get_port_mapping(container_ids[0])

    expected_key = f"{EXPECTED_PORT}/tcp"
    assert expected_key in ports and ports[expected_key], (
        f"Порт {EXPECTED_PORT} не проброшен наружу. "
        "Нужно пробросить порт приложения через docker-compose.yml."
    )

    host_port = int(ports[expected_key][0]["HostPort"])
    assert host_port == EXPECTED_PORT, (
        f"Неверный внешний порт: ожидается {EXPECTED_PORT}, а получен {host_port}."
    )

    assert wait_for_health(host_port, timeout=30), (
        "Ручка /health недоступна снаружи на нужном порту. "
        "Убедись, что приложение слушает 0.0.0.0 и порт проброшен."
    )


@rules.weight(20)
def test_image_size():
    docker_bin = build_image()
    code, out = run(f"{docker_bin} image inspect -f '{{{{.Size}}}}' {IMAGE_TAG}", timeout=60)
    assert code == 0, f"Не удалось получить размер образа: {out or 'Нет вывода'}"
    size_bytes = int(out.strip())
    max_size = 20 * 1024 * 1024
    assert size_bytes < max_size, (
        f"Собранный образ слишком большой: {size_bytes / (1024 * 1024):.1f}MB. "
        "Нужно меньше 20MB. Используй легкий базовый образ и чистку слоев."
    )
