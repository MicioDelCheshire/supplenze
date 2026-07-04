from datetime import datetime
import csv

def load_csv(path: str):
    with open(path, encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        return list(reader)

def parse_date(value: str):
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Formato data non valido: {value}")