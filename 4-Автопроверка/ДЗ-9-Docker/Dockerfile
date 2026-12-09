FROM docker:27-cli AS docker_cli

FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    docker-compose \
    && rm -rf /var/lib/apt/lists/*

COPY --from=docker_cli /usr/local/bin/docker /usr/local/bin/docker

RUN pip install --no-cache-dir -U \
    pytest \
    pytest-cov \
    flake8 \
    requests \
    && pip install pytest-graders \
    --index-url https://__token__:${PIP_TOKEN}@git.miem.hse.ru/api/v4/projects/9718/packages/pypi/simple

RUN mkdir -p /grade

COPY ./sources /grade
COPY ./tests /tests/

WORKDIR /

ENV TEST_COUNT=5
ENV BASE_URL='https://graders-api.miem.tv'
ENV TASK_ID=0
ENV BASE_DIR='/'
ENV API_ENABLED='0'
ENV STUDENT_EMAIL='STUDENT_EMAIL'
ENV STUDENT_NAME='STUDENT_NAME'

WORKDIR /tests
CMD ["/bin/sh"]
