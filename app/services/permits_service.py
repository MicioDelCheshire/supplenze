from app.services.csv_loader import load_csv, parse_date
from app.core.time_utils import get_time_index_from_interval
from .models import Permit, TimeSlot
from .xml_parser import Parser

def parse_time(value: str):
    return value.strip()

def load_permits(csv_path: str, parser: Parser, target_date):

    rows = load_csv(csv_path)

    permits = []      # docenti NON disponibili in certe ore
    pending_hours = set()   # docenti con ore da recuperare

    for row in rows:

        teacher = row["Insegnante"].strip()

        day = parse_date(row["data"])
        if day != target_date:
            continue

        # -------------------------
        # 1. PERMESSI ORARI
        # -------------------------
        slots = get_time_index_from_interval(parse_time(row["dalle ore"]), parse_time(row["alle ore"]))

        timeslots = []
        for slot in slots:
            site = parser.get_complex_by_index_and_teacher(teacher, slot)
            timeslots.append(
                TimeSlot(
                    day=day,
                    hour_index=slot,
                    site=site
                )
            )

        permits.append(
            Permit(
                timeslots=timeslots,
                teacher=teacher
            )
        )

    # -------------------------
    # 2. RECUPERI (ORE RESIDUE)
    # -------------------------
    for row in rows:

        teacher = row["Insegnante"].strip()

        total_hours = int(row["numero ore"] or 0)
        recovered = int(row["ore recuperate"] or 0)

        if total_hours - recovered != 0:
            pending_hours.add(teacher)

    return {
        "permits": permits,
        "pending_hours": pending_hours
    }