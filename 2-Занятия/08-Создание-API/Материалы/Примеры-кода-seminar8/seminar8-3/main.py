from flask import Flask
from jinja2 import Template
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv()

HOST = os.getenv("HOST")
PORT = os.getenv("PORT")

NAME = os.getenv("NAME")
AGE = os.getenv("AGE")

app = Flask(__name__)

f = open("template.html")
template_html = f.read()

template = Template(template_html)
html = template.render(name = NAME, age = AGE, time=datetime.now())

@app.route("/")
def get_resume():
    return html

@app.route("/update", methods=["POST"])
def update_resume():
    global html
    html = template.render(name = NAME, age = AGE, time=datetime.now())
    return html


app.run(host=HOST, port=PORT, debug=True)
