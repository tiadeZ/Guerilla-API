# zedait
import requests
import re
import time
import random
import os
from flask import Flask, jsonify

app = Flask(__name__)

BASE_URL = "http://api.guerrillamail.com/ajax.php"

sessions = {}
proxies_list = []

def load_proxies():
    global proxies_list
    try:
        with open("proxy.txt", "r") as f:
            lines = f.read().splitlines()
            for line in lines:
                try:
                    ip, port, user, pwd = line.strip().split(":")
                    proxy = f"http://{user}:{pwd}@{ip}:{port}"
                    proxies_list.append({
                        "http": proxy,
                        "https": proxy
                    })
                except:
                    continue
    except:
        proxies_list = []

def get_proxy():
    if not proxies_list:
        return None
    return random.choice(proxies_list)

def create_session():
    s = requests.Session()
    proxy = get_proxy()
    if proxy:
        s.proxies.update(proxy)
    return s

def safe_request(session, params):
    try:
        r = session.get(BASE_URL, params=params, timeout=10)
        return r.json()
    except:
        return {}

def get_email(session):
    data = safe_request(session, {
        "f": "get_email_address",
        "ip": "127.0.0.1",
        "agent": "zedait-client"
    })
    return data.get("email_addr")

def set_email(session, email):
    username = email.split("@")[0]
    safe_request(session, {
        "f": "set_email_user",
        "email_user": username,
        "ip": "127.0.0.1",
        "agent": "zedait-client"
    })

def check_inbox(session):
    return safe_request(session, {
        "f": "check_email",
        "seq": "0",
        "ip": "127.0.0.1",
        "agent": "zedait-client"
    })

def fetch_mail(session, mail_id):
    return safe_request(session, {
        "f": "fetch_email",
        "email_id": mail_id,
        "ip": "127.0.0.1",
        "agent": "zedait-client"
    })

def extract_code(text):
    m = re.search(r"\b\d{6}\b", text)
    return m.group(0) if m else None

@app.route("/")
def home():
    return jsonify({"status": "ok"})

@app.route("/new")
def new_mail():
    s = create_session()
    email = get_email(s)

    if not email:
        return jsonify({"error": "mail alınamadı"})

    sessions[email] = s

    return jsonify({"email": email})

@app.route("/code/mail:<mail>")
def get_code(mail):
    if mail in sessions:
        s = sessions[mail]
    else:
        s = create_session()
        sessions[mail] = s

    set_email(s, mail)

    start = time.time()

    while time.time() - start < 45:
        inbox = check_inbox(s)

        if "list" in inbox:
            for m in inbox["list"]:
                mail_id = m["mail_id"]
                content = fetch_mail(s, mail_id)

                body = content.get("mail_body", "") + content.get("mail_excerpt", "")
                code = extract_code(body)

                if code:
                    return jsonify({
                        "mail": mail,
                        "code": code,
                        "from": m["mail_from"]
                    })

        time.sleep(3)

    return jsonify({"error": "kod yok"})

load_proxies()
