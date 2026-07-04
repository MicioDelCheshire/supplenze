from app.services.xml_parser import Parser

class Availability_Engine:
    def __init__(self):
        self.availables: List[Availability] = []
        self.context: None
        self.teacher_classes_map: None
    
    def set_context(self, context: set):
        self.context = context

    def build_availability(self, parser: Parser, context: set):
        trip_classes = context["trip_classes"]["trip_classes"]
        self.availables = parser.get_effective_availability_today(trip_classes)

    def build_availability_for_date(self, parser: Parser, context: set, target_date):
        trip_classes = context["trip_classes"]["trip_classes"]
        self.availables = parser.get_effective_availability_for_date(trip_classes, target_date)

    def get_availability_by_hour_index(self, hour_index: int):
        result_list = []

        absent = {t.strip() for t in self.context.get("absent_teachers", [])}

        permits = {
            p.teacher.strip()
            for p in self.context["permits"]["permits"]
        }

        blocked = absent | permits

        for item in self.availables:
            if item.timeslot.hour_index != hour_index:
                continue

            teacher = item.teacher.strip()

            # filtro finale: mai disponibile se assente o in permesso
            if teacher in blocked:
                continue

            result_list.append(item)

        return result_list
    
    def set_teacher_classes_map(self, mapping):
        self.teacher_classes_map = mapping
    
    def get_teacher_preferred_classes(self, teacher):
        return self.teacher_classes_map.get(teacher.strip(), set())
