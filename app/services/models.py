from dataclasses import dataclass
from typing import List, Optional
from .type_availability import TYPE


@dataclass
class TimeSlot:
    day: str
    hour_index: int
    site: str


@dataclass
class Lesson:
    timeslot: TimeSlot
    subject: str
    group: Optional[str]
    teachers: List[str]
    duration: int
    site: str

@dataclass
class Permit:
    timeslots: List[TimeSlot]
    teacher: str

@dataclass
class Absence:
    lesson: Lesson
    teacher: str
    motive: str

@dataclass
class Availability:
    teacher: str
    timeslot: TimeSlot
    type_av: TYPE

class Assignment:
    def __init__(self, sede, ora, classe, assente, motivo):
        self.sede = sede
        self.ora = ora
        self.classe = classe
        self.assente = assente
        self.motivo = motivo
        self.supplente = ""
        self.note = ""
    
    def to_dict(self):
        return {
            "sede": self.sede,
            "ora": self.ora,
            "classe": self.classe,
            "assente": self.assente,
            "motivo": self.motivo,
            "supplente": self.supplente,
            "note": self.note
        }
    
    @classmethod
    def from_dict(cls, data):

        obj = cls(
            sede=data["sede"],
            ora=data["ora"],
            classe=data["classe"],
            assente=data["assente"],
            motivo=data["motivo"]
        )

        obj.supplente = data.get("supplente", "")
        obj.note = data.get("note", "")

        return obj
