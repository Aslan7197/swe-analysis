import json

with open(r"C:\Users\UOS\Desktop\ksce2026src\source\assessed_output.json", "r", encoding="utf-8") as f:
    items = json.load(f)
for a in items:
    if a['instance_id']=="django__django-12453":
        print(a['patch'])