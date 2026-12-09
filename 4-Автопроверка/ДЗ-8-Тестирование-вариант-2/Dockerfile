FROM python:3.11

RUN pip install --no-cache-dir -U \
    pytest \
    pytest-cov \
    flake8 \
    requests \
    && pip install pytest-graders \
    --index-url https://__token__:${PIP_TOKEN}@git.miem.hse.ru/api/v4/projects/9718/packages/pypi/simple

RUN mkdir -p /grade

# pytest-graders копирует из /grade-source в /grade; chmod на SOLUTION_NAME.
COPY ./sources /grade-source
COPY ./sources /grade
RUN touch /grade/solution.py /grade/test_solution.py
COPY ./tests /tests/

WORKDIR /

ENV TEST_COUNT=5
ENV BASE_URL='https://graders-api.miem.tv'
ENV API_KEY='api key'
ENV TASK_ID=0
ENV ASSIGNMENT_ID=0
ENV SOLUTION_NAME=test_solution.py
ENV BASE_DIR='/'
ENV API_ENABLED='0'
ENV STUDENT_EMAIL='STUDENT_EMAIL'
ENV STUDENT_NAME='STUDENT_NAME'

WORKDIR /tests
CMD ["/bin/sh"]