from datetime import datetime

from app.services.csv_loader import load_csv, parse_date

# carica il file delle assenze, ritorna l'elenco dei docenti assenti in un certo giorno
def load_absent_teachers(csv_path: str, target_date: datetime.date):

    rows = load_csv(csv_path)

    absent_teachers = set()

    for row in rows:

        teacher = row["Insegnante"].strip()

        start_date = parse_date(row["dal"])
        end_date = parse_date(row["al"])

        if start_date <= target_date <= end_date:
            absent_teachers.add(teacher)

    return absent_teachers