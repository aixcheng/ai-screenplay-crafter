"""测试 KG API 链路"""
import requests, json, time, os
os.chdir("C:/剧本制作家")

# 用简短文本测试
content = "项云峰走进屋里。王显生看着他。大姑夫从里屋走出来说：你来干什么？项云峰回答：借钱。"

print("Submitting...")
resp = requests.post("http://localhost:5000/api/analyze", json={
    "title": "test", "content": content, "chapter_count": 1
})
task = resp.json()
tid = task["id"]
print(f"Task: {tid}")

while True:
    resp = requests.get(f"http://localhost:5000/api/status/{tid}")
    st = resp.json()["status"]
    print(f"  {st}")
    if st in ("COMPLETED", "FAILED"):
        break
    time.sleep(5)

print("\nKG query...")
resp = requests.get(f"http://localhost:5000/api/kg/{tid}")
kg = resp.json()
print(f"Nodes: {len(kg.get('nodes', []))}, Edges: {len(kg.get('edges', []))}")

for n in kg.get("nodes", []):
    print(f"  [{n['group']}] {n['label']}")
for e in kg.get("edges", []):
    print(f"  {e['source'][:12]} -[{e['label']}]-> {e['target'][:12]}")

if kg.get("error"):
    print(f"Error: {kg['error'][:300]}")

