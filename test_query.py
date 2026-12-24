import requests
import json

def test_query():
    url = "http://localhost:8000/query"
    data = {
        "repo_id": "pallets_flask",
        "question": "What is the purpose of the Flask class?",
        "top_k": 3
    }
    try:
        response = requests.post(url, json=data)
        print(f"Status: {response.status_code}")
        print(json.dumps(response.json(), indent=2))
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_query()
