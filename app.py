# zedait
import requests
import re
import time
import random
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
        r = session.get(BASE_URL, params=params, timeout=15)
        try:
            return r.json()
        except:
            return {}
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
    try:
        username = email.split("@")[0]
        safe_request(session, {
            "f": "set_email_user",
            "email_user": username,
            "ip": "127.0.0.1",
            "agent": "zedait-client"
        })
    except:
        pass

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

def clean_html(text):
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text

def extract_code(text):
    if not text:
        return None

    text = clean_html(text)

    codes = re.findall(r"\b\d{6}\b", text)

    if not codes:
        return None

    for c in codes:
        if not c.startswith("0850"):
            return c

    return codes[0]

@app.route("/")
def home():
    return jsonify({"status": "ok"})

@app.route("/new")
def new_mail():
    try:
        s = create_session()
        email = get_email(s)

        if not email:
            return jsonify({"error": "mail alınamadı"}), 500

        sessions[email] = s

        return jsonify({"email": email})
    except Exception as e:
        return jsonify({"error": "internal error", "detail": str(e)}), 500

@app.route("/code/mail:<mail>")
def get_code(mail):
    try:
        s = sessions.get(mail)

        if not s:
            s = create_session()
            sessions[mail] = s

        set_email(s, mail)

        start = time.time()

        while time.time() - start < 45:
            inbox = check_inbox(s)

            for m in inbox.get("list", []):
                mail_id = m.get("mail_id")
                if not mail_id:
                    continue

                content = fetch_mail(s, mail_id)

                body = (content.get("mail_body") or "") + " " + (content.get("mail_excerpt") or "")

                code = extract_code(body)

                if code:
                    return jsonify({
                        "mail": mail,
                        "code": code,
                        "from": m.get("mail_from")
                    })

            time.sleep(3)

        return jsonify({"error": "kod yok"})
    except Exception as e:
        return jsonify({"error": "internal error", "detail": str(e)}), 500

load_proxies()
