import os
import json
import csv

os.makedirs("sample_data", exist_ok=True)

# 1. Тестовий JSON
with open("sample_data/data.json", "w", encoding="utf-8") as f:
    json.dump([
        {"id": "10", "name": "JsonItemA", "value": 100},
        {"id": "11", "name": "JsonItemB", "value": 200}
    ], f, indent=2)

# 2. Тестовий CSV
with open("sample_data/data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["id", "name", "value"])
    writer.writerow(["20", "CsvItemA", 300])
    writer.writerow(["21", "CsvItemB", 400])

# 3. Тестовий TXT (для перевірки мовчазного ігнорування у Варіанті 5)
with open("sample_data/ignored.txt", "w", encoding="utf-8") as f:
    f.write("This file must be ignored by S3 suffix filters.\n")

# 4. Файл для імітації збою та перевірки DLQ
with open("sample_data/fail.json", "w", encoding="utf-8") as f:
    json.dump([{"id": "ERROR", "name": "BrokenItem", "value": 0}], f, indent=2)

# 5. Пакет із 5 файлів для тесту конкурентності (атомарний ADD проти read-modify-write)
for i in range(1, 6):
    with open(f"sample_data/concurrent_{i}.json", "w", encoding="utf-8") as f:
        json.dump([{"id": f"c_{i}", "name": f"Item_{i}", "value": 1}], f)

print("Тестові файли успішно згенеровано у папці sample_data/")
