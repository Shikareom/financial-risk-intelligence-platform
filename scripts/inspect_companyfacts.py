import json

file_path = "data/raw/apple/companyfacts.json"

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

print("Company:", data["entityName"])
print("Company ID:", data["cik"])
print("Top-level keys:", list(data.keys()))
print("Accounting taxonomies:", list(data["facts"].keys()))