from app.services.models import Absence


def get_absent_lessons(context, lessons_today):

    absent = {t.strip() for t in context.get("absent_teachers", [])}
    permits = context["permits"]["permits"]
    trip_absent = {t.strip() for t in context["trip_classes"]["trip_teachers"]}
    trip_classes = context["trip_classes"]["trip_classes"]

    absences = {}

    def add_absence(teacher, lesson, motive):

        # scegli una chiave che identifichi la lezione
        key = (
            teacher,
            lesson.group,
            lesson.timeslot.day,
            lesson.timeslot.hour_index,
        )

        new_absence = Absence(
            teacher=teacher,
            lesson=lesson,
            motive=motive
        )

        if key not in absences:
            absences[key] = new_absence

        elif motive == "Assenza":
            # Assenza ha priorità su tutto
            absences[key] = new_absence

    for lesson in lessons_today:

        # Ignora lezioni senza classe (esempio: ricevimenti, potenziamento ecc.)
        if not lesson.group:
            continue

        # Assenze normali
        for teacher in lesson.teachers:

            if teacher.strip() in absent:
                # Ignora le assenze se tanto la classe è in gita
                if (lesson.group, lesson.timeslot.hour_index) in trip_classes:
                    continue
                add_absence(teacher, lesson, "Assenza")

        # Gite
        for teacher in lesson.teachers:
            if teacher.strip() in trip_absent:
                # Segna assente solo nelle classi NON in gita
                if (lesson.group, lesson.timeslot.hour_index) not in trip_classes:
                    add_absence(teacher, lesson, "Gita")

        # Permessi
        for permit in permits:

            if lesson.teachers[0] != permit.teacher:
                continue

            for timeslot in permit.timeslots:

                if lesson.timeslot.hour_index == timeslot.hour_index:

                    add_absence(
                        permit.teacher,
                        lesson,
                        "Permesso"
                    )

    return list(absences.values())