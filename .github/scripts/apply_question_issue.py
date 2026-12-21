import json
import os
import re
from pathlib import Path


def fields_from_body(body):
    parts = re.split(r"(?m)^### ", body or "")
    fields = {}
    for part in parts[1:]:
        name, _, value = part.partition("\n")
        value = re.sub(r"(?m)^<!--.*?-->\s*$", "", value).strip()
        fields[name.strip()] = value
    return fields


def required(fields, key):
    value = fields.get(key, "").strip()
    if not value:
        raise ValueError(f"Не заполнено поле: {key}")
    return value


path = Path("questions.json")
data = json.loads(path.read_text(encoding="utf-8"))
fields = fields_from_body(os.environ.get("ISSUE_BODY", ""))
operation = required(fields, "Операция").lower()
if operation == "add":
    block = int(required(fields, "Блок"))
    if block < 1 or block > len(data["topics"]):
        raise ValueError("Номер блока должен быть от 1 до 60")
    question = required(fields, "Вопрос")
    answer = required(fields, "Правильный ответ")
    if any(q["question"].strip().casefold() == question.casefold() for q in data["questions"]):
        raise ValueError("Такой вопрос уже есть в базе")
    ids = [int(m.group(1)) for q in data["questions"] if (m := re.fullmatch(r"q-(\d+)", q.get("id", "")))]
    new_id = f"q-{max(ids, default=0)+1:04d}"
    item = {"id": new_id, "block": block, "question": question, "answer": answer}
    if fields.get("Пояснение", "").strip():
        item["explanation"] = fields["Пояснение"].strip()
    if fields.get("Источник", "").strip():
        item["source"] = fields["Источник"].strip()
    data["questions"].append(item)
elif operation == "edit":
    question_id = required(fields, "ID вопроса")
    item = next((q for q in data["questions"] if q.get("id") == question_id), None)
    if item is None:
        raise ValueError(f"Вопрос {question_id} не найден")
    item["question"] = required(fields, "Вопрос")
    item["answer"] = required(fields, "Правильный ответ")
    item["explanation"] = fields.get("Пояснение", "").strip()
    if fields.get("Источник", "").strip():
        item["source"] = fields["Источник"].strip()
elif operation == "":
    raise ValueError("В issue отсутствует поле операции")
else:
    raise ValueError("Допустимы операции add и edit")

path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Изменение принято: {operation}")
