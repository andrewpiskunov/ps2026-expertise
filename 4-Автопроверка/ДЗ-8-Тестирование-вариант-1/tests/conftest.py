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
def grader_env():
    if os.path.isdir('/grade-source') and os.path.isdir('/grade'):
        if not os.path.exists('/grade/test_solution.py'):
            subprocess.run('cp -a /grade-source/. /grade', shell=True, stdout=subprocess.PIPE)

    with open('/grade/test_solution.py', 'r', encoding='utf-8') as solution:
        solution_text = solution.read()

    os.chdir('/grade')

    yield TaskRunningArtifact(solution_text, None)

    subprocess.run('rm -R /grade/*', shell=True)


@pytest.fixture(scope='session')
def grader_timeout():
    """Таймаут для тестов."""
    return 15
