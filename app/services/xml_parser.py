import xml.etree.ElementTree as ET
from typing import List
from datetime import datetime
from .models import Lesson, TimeSlot, Availability
from .type_availability import TYPE
from app.core.time_utils import normalize_time, get_hour_index


class Parser:

    def __init__(self):
        self.lessons: List[Lesson] = []

    DAY_MAP = {
        "MON": "LUN",
        "TUE": "MAR",
        "WED": "MER",
        "THU": "GIO",
        "FRI": "VEN",
        "SAT": "SAB",
        "SUN": "DOM",
    }

    def parse_lessons(self, xml_path: str):
        tree = ET.parse(xml_path)
        root = tree.getroot()

        self.lessons = []

        for node in root.findall("LESSON"):

            subject = self._get_text(node, "SUBJECT")

            site = self._get_text(node, "SITE")
            day = self._get_text(node, "DAY")
            time = normalize_time(
                self._get_text(node, "TIME")
            )

            base_hour_index = get_hour_index(time)

            if base_hour_index == -1:
                continue

            group = self._get_text(node, "GROUP")
            duration = self._parse_duration(
                self._get_text(node, "DURATION", default=1)
            )
            
            teachers = [
                t.text.strip()
                for t in node.findall("TEACHER")
                if t.text
            ]

            for i in range(duration):
                hour_index = base_hour_index + i

                self.lessons.append(
                    Lesson(
                        timeslot=TimeSlot(
                            day=day,
                            hour_index=hour_index,
                            site=site
                        ),
                        subject=subject,
                        group=group,
                        teachers=teachers,
                        duration=duration,
                        site=site
                    )
                )
                
    # utilità?
    def get_lessons(self):
        return self.lessons


    # creata per far funzionare anche altri giorni e non solo oggi (test)
    def get_lessons_for_date(self, target_date):
        python_day = target_date.strftime("%a").upper() #MON, TUE, ...

        xml_day = self.DAY_MAP.get(python_day)

        if not xml_day:
            return []

        return [
            lesson
            for lesson in self.lessons
            if lesson.timeslot.day == xml_day
        ]

    def get_lessons_today(self):
        python_day = datetime.now().strftime("%a").upper() #MON, TUE, ...

        xml_day = self.DAY_MAP.get(python_day)

        if not xml_day:
            return []

        return [
            lesson
            for lesson in self.lessons
            if lesson.timeslot.day == xml_day
        ]

    # ritorna l'elenco di tutti i docenti in orario
    def get_all_teachers(self):

        teachers = set()

        for lesson in self.lessons:
            for teacher in lesson.teachers:
                teachers.add(teacher.strip())

        return sorted(teachers)

    def get_class_council(self, group: str):

        teachers = set()

        for lesson in self.lessons:

            if lesson.group == group:

                for teacher in lesson.teachers:
                    teachers.add(teacher.strip())

        return sorted(teachers)

    def get_complex_by_index_and_teacher(self, teacher: str, slot_index: int):
        for lesson in self.lessons:
            isthere = False
            for teach in lesson.teachers:
                if teach == teacher:
                    isthere = True

            if not isthere:
                continue

            if lesson.timeslot.hour_index == slot_index:
                return lesson.site
        return None


    def _get_text(self, node, tag, default=None):

        el = node.find(tag)

        if el is None or el.text is None:
            return default

        return el.text.strip()

    def _get_int(self, node, tag, default=1):

        try:
            return int(self._get_text(node, tag, default))
        except:
            return default

    def _parse_duration(self, value):

        if not value:
            return 1

        value = str(value).strip()

        if ":" in value:
            hours, minutes = value.split(":")
            return int(hours)

        try:
            return int(value)
        except:
            return 1

    def get_disponibilities(self):

        result = []

        for lesson in self.lessons:

            subject = lesson.subject.strip().lower()

            if subject == "d sede" or subject == "d succ":
                result.append(
                    Availability(
                        lesson.teachers[0],
                        lesson.timeslot,
                        TYPE.DISPONIBILE
                    )
                )

            elif subject == "dpag_sede" or subject == "dpag_succ":
                result.append(
                    Availability(
                        lesson.teachers[0],
                        lesson.timeslot,
                        TYPE.PAGAMENTO
                    )
                )

            elif subject == "disp pro":
                result.append(
                    Availability(
                        lesson.teachers[0],
                        lesson.timeslot,
                        TYPE.PROGETTO
                    )
                )

            elif subject == "studio assistito":
                result.append(
                    Availability(
                        lesson.teachers[0],
                        lesson.timeslot,
                        TYPE.STUDIO_ASSISTITO
                    )
                )

        return result

    # test purpose TODO tornare al get_av_today()
    def get_av_for_date(self, target_date):
        python_day = target_date.strftime("%a").upper() #MON, TUE, ...

        xml_day = self.DAY_MAP.get(python_day)

        if not xml_day:
            return []

        return [
            av
            for av in self.get_disponibilities()
            if av.timeslot.day == xml_day
        ]

    def get_av_today(self):
        python_day = datetime.now().strftime("%a").upper() #MON, TUE, ...

        xml_day = self.DAY_MAP.get(python_day)

        if not xml_day:
            return []

        return [
            av
            for av in self.get_disponibilities()
            if av.timeslot.day == xml_day
        ]
    
    def get_effective_availability_today(self, trip_classes: set):
        availabilities = self.get_av_today()
        lessons_today = self.get_lessons_today()
        for lesson in lessons_today:
            if (lesson.group, lesson.timeslot.hour_index) in trip_classes:
                for teacher in lesson.teachers:
                    availabilities.append(
                        Availability(
                            teacher.strip(),
                            lesson.timeslot,
                            TYPE.GITA
                        )
                    )
        return availabilities

    def get_effective_availability_for_date(self, trip_classes: set, target_date):
        availabilities = self.get_av_for_date(target_date)
        lessons_today = self.get_lessons_for_date(target_date)
        for lesson in lessons_today:
            if (lesson.group, lesson.timeslot.hour_index) in trip_classes:
                for teacher in lesson.teachers:
                    availabilities.append(
                        Availability(
                            teacher.strip(),
                            lesson.timeslot,
                            TYPE.GITA
                        )
                    )
        return availabilities
    
    def get_teacher_classes_map(self):
        result = {}

        for lesson in self.lessons:
            for teacher in lesson.teachers:
                t = teacher.strip()

                if t not in result:
                    result[t] = set()

                if lesson.group:
                    result[t].add(lesson.group)

        return result