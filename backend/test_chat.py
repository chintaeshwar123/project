import requests
res = requests.post("http://127.0.0.1:8000/chat", json={"query": "hello"})
print(res.status_code)
print(res.json())
