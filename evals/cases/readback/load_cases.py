import json


def load(path="cases.json"):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
