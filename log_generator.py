
import requests
import random
import time
import uuid
from datetime import datetime, timezone

ES = "http://localhost:9200"
INDEX = "financial-logs-v1"
PIPELINE = "financial_parse"

USERS = ["alice", "bob", "carol", "dave", "eve"]
IPS = ["10.0.0.1", "10.0.0.2", "192.168.1.50", "203.0.113.5", "198.51.100.2"]
ACCOUNTS = ["ACCT-1001", "ACCT-2002", "ACCT-3003", "ACCT-4004"]

EVENT_TYPES = ["login", "transfer", "admin_change"]

def make_log():
    t = datetime.now(timezone.utc).isoformat()
    et = random.choices(EVENT_TYPES, weights=[0.5, 0.4, 0.1])[0]
    user = random.choice(USERS)
    ip = random.choice(IPS)
    if et == "login":
        status = random.choices(["success", "failure"], weights=[0.85, 0.15])[0]
        amount = 0
        dst = "-"
    elif et == "transfer":
        status = "success" if random.random() > 0.05 else "failure"
        amount = round(random.choice([50,100,200,500,1000,5000,20000]) * random.random(), 2)
        dst = random.choice(ACCOUNTS)
    else:
        status = "success"
        amount = 0
        dst = "-"
    # message format: timestamp event_type user src_ip dst_account amount status message
    message = f"{t} {et} {user} {ip} {dst} {amount} {status} event_id={uuid.uuid4()}"
    return {"message": message, "event_type": et, "user": user, "src_ip": ip, "dst_account": dst,
            "amount": amount, "status": status}

def index_doc(doc):
    url = f"{ES}/{INDEX}/_doc?pipeline={PIPELINE}"
    r = requests.post(url, json=doc)
    r.raise_for_status()
    return r.json()

if __name__ == "__main__":
    print("Starting generator. CTRL-C to stop. Generating 300 events...")
    for i in range(300):
        d = make_log()
        index_doc(d)
        if i % 50 == 0:
            print(f"Indexed {i} events")
        time.sleep(0.05)
    print("Done.")
