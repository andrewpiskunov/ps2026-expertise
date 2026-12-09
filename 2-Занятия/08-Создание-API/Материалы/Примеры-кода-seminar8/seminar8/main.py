from flask import Flask
from jinja2 import Template
from dotenv import load_dotenv
from datetime import datetime
import os

load_dotenv()

name = os.getenv("NAME")
age = os.getenv("AGE")
org = os.getenv("ORG")
port = os.getenv("PORT")

app = Flask(__name__)

f = open("template.html")
template_html = f.read()

template = Template(template_html)
rendered_resume = template.render(
    name=name,
    age=age,
    org=org,
    datetime=datetime.now()
)

@app.route("/")
def get_resume():
    return rendered_resume

@app.route("/update_resume", methods=["POST"])
def update_resume():
    global rendered_resume
    rendered_resume = template.render(
        name=name,
        age=age,
        org=org,
        datetime=datetime.now()
    )
    return rendered_resume
    

app.run(host="localhost", port=port)