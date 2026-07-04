from datetime import datetime
from app.services.csv_loader import load_csv, parse_date
from app.core.time_utils import get_hour_from_clock

# carica il file delle uscite, ritorna l'elenco dei docenti assenti per gita in un certo giorno e l'elenco delle classi in gita
def load_trips(csv_path: str, target_date):

    rows = load_csv(csv_path)

    trip_classes = set()
    trip_teachers = set()

    for row in rows:

        start = parse_date(row["dal"])
        end = parse_date(row["al"])

        if not (start <= target_date <= end):
            continue

        teachers = [
            t.strip()
            for t in row["Insegnanti (separati da virgole)"].split(",")
            if t.strip()
        ]

        classes = [
            c.strip()
            for c in row["classi (separate da virgola)"].split(",")
            if c.strip()
        ]

        departure = row["orario partenza dalle lezioni"].strip()
        arrival = row["orario ritorno alle lezioni"].strip()

        if departure:
            first_hour = get_hour_from_clock(departure)
        else:
            first_hour = 1

        if arrival:
            last_hour = get_hour_from_clock(arrival) - 1
        else:
            last_hour = 7

        for classe in classes:
            for hour in range(first_hour, last_hour + 1):
                trip_classes.add((classe, hour))
        
        trip_teachers.update(teachers)

    return {
        "trip_teachers": trip_teachers,
        "trip_classes": trip_classes
    }