FROM python:3.11

# Устанавливаем зависимости для тестов
RUN pip install --upgrade pip
RUN pip install --no-cache-dir pytest
RUN pip install --no-cache-dir pylint
RUN pip install --no-cache-dir python-dotenv
RUN pip install --no-cache-dir flake8
RUN pip install --no-cache-dir flask
RUN pip3 install -U requests
RUN pip3 install pytest-graders  \
    --index-url https://__token__:${PIP_TOKEN}@git.miem.hse.ru/api/v4/projects/9718/packages/pypi/simple

RUN mkdir grade
COPY tests /tests/
COPY ./github /github/
COPY ./gitlab /gitlab/
COPY ./answers /answers/

WORKDIR /tests
EXPOSE 5000
EXPOSE 8080

# Переменные для pytest-graders (в CI подставляются из GitLab Variables)
ENV BASE_URL='https://graders-api.miem.tv'
ENV API_KEY=''
ENV TASK_ID=0
ENV ASSIGNMENT_ID=1000
ENV API_ENABLED='1'
ENV STUDENT_EMAIL=''
ENV STUDENT_NAME=''
ENV BASE_DIR='/'


#Устанавливаем зависимости студента
RUN if [ -f ../grade/requirements.txt ]; then \
    pip install -r ../grade/requirements.txt; \
    fi
