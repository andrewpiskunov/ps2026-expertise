import subprocess
import os
import pytest
from dataclasses import dataclass


@dataclass
class TaskRunningArtifact:
    """Артефакты запуска решения студента."""
    solution_text: str
    output_file: str


@pytest.fixture(autouse=True, scope='session')
def grader_env(make_work_dir):
    with open('/grade/test_solution.py', 'r', encoding='utf-8') as solution:
        solution_text = solution.read()

    os.chdir('/grade')

    yield TaskRunningArtifact(solution_text, None)

    subprocess.run('rm -R /grade/*', shell=True)


@pytest.fixture(scope='session')
def test_timeout():
    """Таймаут для тестов."""
    return 15
