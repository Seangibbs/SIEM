# detection.py
import requests
from datetime import datetime, timedelta
import time
import smtplib
from email.message import EmailMessage

ES = "http://localhost:9200"
INDEX = "financial-logs-v1"


FAILED_LOGIN_THRESHOLD = 5
FAILED_LOGIN_WINDOW_MIN = 5
LARGE_TRANSFER_AMOUNT = 10000.0
BLACKLISTED_IPS = {"203.0.113.5", "198.51.100.2"}

def query_es(q):
    url = f"{ES}/{INDEX}/_search"
    r = requests.get(url, json=q)
    r.raise_for_status()
    return r.json()

def detect_failed_logins():
    window = datetime.utcnow() - timedelta(minutes=FAILED_LOGIN_WINDOW_MIN)
    q = {
        "size": 0,
        "query": {
            "bool": {
                "must": [
                    {"term": {"event_type": "login"}},
                    {"term": {"status": "failure"}},
                    {"range": {"timestamp": {"gte": window.isoformat()}}}
                ]
            }
        },
        "aggs": {
            "by_user": {"terms": {"field": "user", "size": 10}}
        }
    }
    res = query_es(q)
    alerts = []
    for bucket in res["aggregations"]["by_user"]["buckets"]:
        if bucket["doc_count"] >= FAILED_LOGIN_THRESHOLD:
            alerts.append((bucket["key"], bucket["doc_count"]))
    return alerts

def detect_large_transfers():
    q = {
        "size": 10,
        "query": {
            "bool": {
                "must": [
                    {"term": {"event_type": "transfer"}},
                    {"range": {"amount": {"gte": LARGE_TRANSFER_AMOUNT}}}
                ]
            }
        },
        "sort": [{"timestamp": {"order": "desc"}}]
    }
    res = query_es(q)
    return [hit["_source"] for hit in res["hits"]["hits"]]

def detect_blacklisted_ip_access():
    q = {
        "size": 10,
        "query": {
            "bool": {
                "must": [
                    {"terms": {"src_ip": list(BLACKLISTED_IPS)}}
                ]
            }
        },
        "sort": [{"timestamp": {"order": "desc"}}]
    }
    res = query_es(q)
    return [hit["_source"] for hit in res["hits"]["hits"]]

def send_email(subject, body, to_addrs):
    # set up your SMTP details if you want email alerts
    SMTP_HOST = "localhost"
    SMTP_PORT = 25
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = "siem@example.local"
    msg["To"] = ", ".join(to_addrs)
    msg.set_content(body)
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
            s.send_message(msg)
        print("Email sent")
    except Exception as e:
        print("Email failed:", e)

if __name__ == "__main__":
    # simple run once detection
    print("Checking failed logins...")
    fail_alerts = detect_failed_logins()
    for user, count in fail_alerts:
        text = f"[ALERT] User {user} had {count} failed logins in last {FAILED_LOGIN_WINDOW_MIN} minutes"
        print(text)
        # send_email("SIEM Alert: Failed logins", text, ["secops@example.com"])

    print("Checking large transfers...")
    large = detect_large_transfers()
    for ev in large:
        print(f"[ALERT] Large transfer: user={ev.get('user')}, amount={ev.get('amount')}, dst={ev.get('dst_account')}, time={ev.get('timestamp')}")

    print("Checking blacklisted IP access...")
    bad = detect_blacklisted_ip_access()
    for ev in bad:
        print(f"[ALERT] Access from blacklisted IP: ip={ev.get('src_ip')}, user={ev.get('user')}, event={ev.get('event_type')}, time={ev.get('timestamp')}")
