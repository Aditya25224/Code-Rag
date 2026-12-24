import requests
import json

def test_ingest():
    url = "http://localhost:8000/ingest"
    data = {"repo_url": "https://github.com/pallets/flask"}
    try:
        response = requests.post(url, json=data)
        print(f"Status: {response.status_code}")
        print(json.dumps(response.json(), indent=2))
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_ingest()
