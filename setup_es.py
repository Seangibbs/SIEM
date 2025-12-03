# setup_es.py
import requests
import time
import json

ES = "http://localhost:9200"
INDEX = "financial-logs-v1"

def wait_es():
    for i in range(20):
        try:
            r = requests.get(ES)
            if r.ok:
                print("Elasticsearch is up")
                return
        except Exception:
            pass
        print("Waiting for ES...")
        time.sleep(1)
    raise SystemExit("ES did not start")

def create_pipeline():

    pipeline = {
      "description": "Parse our financial log lines",
      "processors": [
        {
          "dissect": {
            "field": "message",
            "pattern": "%{timestamp} %{event_type} %{user} %{src_ip} %{dst_account} %{amount} %{status} %{rest}",

            "on_failure": [
              {
                "set": {
                  "field": "parse_error",
                  "value": "{{ _ingest.on_failure_message }}"
                }
              }
            ]
          }
        },
        {"date": {"field": "timestamp", "formats": ["ISO8601", "yyyy-MM-dd'T'HH:mm:ss.SSS'Z'", "yyyy-MM-dd HH:mm:ss"]}},
        {"convert": {"field": "amount", "type": "double", "ignore_missing": True}},
        {"remove": {"field": "rest"}}
      ]
    }
    r = requests.put(f"{ES}/_ingest/pipeline/financial_parse", json=pipeline)
    r.raise_for_status()
    print("Created ingest pipeline")

def create_index():
    mapping = {
      "mappings": {
        "properties": {
          "timestamp": {"type": "date"},
          "event_type": {"type": "keyword"},
          "user": {"type": "keyword"},
          "src_ip": {"type": "ip"},
          "dst_account": {"type": "keyword"},
          "amount": {"type": "double"},
          "status": {"type": "keyword"},
          "message": {"type": "text"},
          "parse_error": {"type": "text"}
        }
      }
    }
    r = requests.put(f"{ES}/{INDEX}", json=mapping)
    if r.status_code in (200, 201):
        print("Created index", INDEX)
    else:
        print("Index create response:", r.status_code, r.text)

if __name__ == "__main__":
    wait_es()
    create_pipeline()
    create_index()
    print("Setup complete.")
