from datetime import date
from app.services.absence_service import load_absent_teachers
from app.services.trip_service import load_trips
from app.services.permits_service import load_permits
from app.services.xml_parser import Parser


def build_context(
    assenze_path: str,
    gite_path: str,
    permessi_path: str,
    parser: Parser,
    target_date: date
):

    absent_teachers = load_absent_teachers(assenze_path, target_date)
    trips = load_trips(gite_path, target_date)
    permits = load_permits(permessi_path, parser, target_date)

    return {
        "absent_teachers": absent_teachers,
        "trip_classes": trips,
        "permits": permits
    }