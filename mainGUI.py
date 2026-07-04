import sys

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTreeWidget, QTreeWidgetItem,
    QHBoxLayout, QListWidget, QListWidgetItem,
    QLabel, QLineEdit, QSplitter, QCompleter,
    QPushButton, QVBoxLayout, QDateEdit
)

from PySide6.QtCore import Qt, QStringListModel, QDate

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

from app.core.holes_engine import get_absent_lessons
from app.core.context_engine import build_context
from app.services.xml_parser import Parser
from app.core.availability_engine import Availability_Engine
from app.services.models import Absence, TYPE, Assignment
from app.services.session_manager import SessionManager

from datetime import date
from collections import defaultdict

# -------------------------
# DATA
# -------------------------

def find_holes(context, lessons):
    absent = get_absent_lessons(context, lessons)

    holes = []

    for item in absent:
        lesson = item.lesson
        motive = item.motive
        teacher = item.teacher

        holes.append({
            "sede": item.lesson.site,
            "ora": item.lesson.timeslot.hour_index,
            "classe": item.lesson.group,
            "docente_assente": teacher,
            "motivo": motive
        })

    return holes

# -------------------------
# MAIN
# -------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Supplenze Galilei")

        self.assignments = []
        self.absent_teachers = []
        self.teacher_hour_assignments = {}
        self.selected_assignment = None
        self.teacher_assignments = {}
        self.target_date = None
        self.item_map = {}  # item -> assignment
        self.dirty = False # flag per verificare se cambia qualcosa per salvare o meno

        self.parser = Parser()
        self.av = Availability_Engine()

        self.teacher_classes_map = None
        self.parser.parse_lessons("app/data/orario.xml")
        self.teacher_classes_map = self.parser.get_teacher_classes_map()

        self.av.set_teacher_classes_map(
            self.teacher_classes_map
        )

        self.context = None
        self.session_manager = SessionManager()

        self.init_completer()
        self.init_ui()

        last = self.session_manager.get_last_session_date()
        if last is None:
            last = date.today()
        self.load_day(last)


    # -------------------------
    # DATA
    # -------------------------

    def load_day(self, target_date):

        self.target_date = target_date

        self.assignments.clear()
        self.teacher_assignments.clear()
        self.teacher_hour_assignments.clear()
        self.selected_assignment = None

        # -------------------------
        # contesto
        # -------------------------

        self.context = build_context(
            "app/data/Assenze Giornaliere - Foglio1.csv",
            "app/data/Uscite - Foglio1.csv",
            "app/data/Permessi e Recuperi - Foglio1.csv",
            self.parser,
            target_date
        )

        self.absent_teachers = list(
            self.context["absent_teachers"]
        )

        lessons_today = self.parser.get_lessons_for_date(
            target_date
        )

        holes = find_holes(
            self.context,
            lessons_today
        )

        for d in holes:

            self.assignments.append(

                Assignment(
                    sede=d["sede"],
                    ora=d["ora"],
                    classe=d["classe"],
                    assente=d["docente_assente"],
                    motivo=d["motivo"]
                )

            )

        # -------------------------
        # availability
        # -------------------------

        self.av.build_availability_for_date(
            self.parser,
            self.context,
            target_date
        )

        self.av.set_context(
            self.context
        )

        self.slot_classes = defaultdict(set)

        for a in self.assignments:
            self.slot_classes[(a.sede, a.ora)].add(a.classe)

        # -------------------------
        # applica eventuale salvataggio
        # -------------------------

        self.restore_session()

        # -------------------------
        # GUI
        # -------------------------

        self.build_tree()
        self.sync_date_picker()
        self.clear_dirty()

    def restore_session(self):
        data = self.session_manager.load(
            self.target_date
        )

        if data is None:
            return

        saved = {}

        for item in data["assignments"]:

            key = (
                item["sede"],
                item["ora"],
                item["classe"],
                item["assente"]
            )

            saved[key] = item

        for assignment in self.assignments:

            key = (
                assignment.sede,
                assignment.ora,
                assignment.classe,
                assignment.assente
            )

            if key not in saved:
                continue

            record = saved[key]

            assignment.supplente = record.get(
                "supplente",
                ""
            )

            assignment.note = record.get(
                "note",
                ""
            )

            if assignment.supplente:

                self.teacher_assignments[
                    assignment.supplente
                ] = assignment

                self.teacher_hour_assignments[
                    (
                        assignment.supplente,
                        assignment.ora
                    )
                ] = assignment

    # -------------------------
    # COMPLETER
    # -------------------------

    def init_completer(self):
        model = QStringListModel(self.parser.get_all_teachers(), self)

        self.completer = QCompleter(model, self)
        self.completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchContains)

    # -------------------------
    # UI
    # -------------------------

    def init_ui(self):

        root = QWidget()
        main_layout = QVBoxLayout(root)

        self.date_picker = QDateEdit()
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setDisplayFormat("yyyy-MM-dd")

        self.date_picker.dateChanged.connect(self.on_date_changed)

        splitter = QSplitter(Qt.Horizontal)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemClicked.connect(self.on_item_clicked)

        self.teacher_list = QListWidget()
        self.teacher_list.itemDoubleClicked.connect(self.assign_from_list)

        splitter.addWidget(self.tree)
        splitter.addWidget(self.teacher_list)

        main_layout.addWidget(self.date_picker)
        main_layout.addWidget(splitter)

        self.btn_pdf = QPushButton("STAMPA PDF")
        self.btn_pdf.clicked.connect(self.export_pdf)
        main_layout.addWidget(self.btn_pdf)

        self.setCentralWidget(root)

    # -------------------------
    # TREE
    # -------------------------

    def build_tree(self):
        self.tree.clear()
        self.item_map.clear()

        grouped = {}

        for a in self.assignments:
            grouped.setdefault(a.sede, {}).setdefault(a.ora, []).append(a)

        for sede, ore in grouped.items():
            sede_item = QTreeWidgetItem([sede])
            self.tree.addTopLevelItem(sede_item)

            for ora, classes in sorted(ore.items()):
                ora_item = QTreeWidgetItem([f"Ora {ora}"])
                sede_item.addChild(ora_item)

                for a in classes:
                    item = QTreeWidgetItem()
                    item.setData(0, Qt.UserRole, a)

                    ora_item.addChild(item)

                    widget = self.build_row_widget(a)

                    # ✔ CLICK OVUNQUE ATTIVO
                    widget.mousePressEvent = lambda e, it=item: self.select_item(it)

                    self.tree.setItemWidget(item, 0, widget)

                    self.item_map[a] = item

        self.tree.expandAll()

    # -------------------------
    # ROW
    # -------------------------

    def build_row_widget(self, assignment):
        widget = QWidget()
        layout = QHBoxLayout(widget)

        label = QLabel(f"{assignment.classe} ({assignment.assente}) - {assignment.motivo}")

        edit_teacher = QLineEdit()
        edit_teacher.setPlaceholderText("Supplente...")
        edit_teacher.setText(assignment.supplente)
        edit_teacher.setCompleter(self.completer)

        edit_note = QLineEdit()
        edit_note.setPlaceholderText("Note...")
        edit_note.setText(assignment.note)

        edit_teacher.textChanged.connect(
            lambda t, a=assignment: self.on_teacher_changed(a, t)
        )

        edit_note.textChanged.connect(
            lambda t, a=assignment: self.on_note_changed(a, t)
        )

        layout.addWidget(label)
        layout.addWidget(edit_teacher)
        layout.addWidget(edit_note)

        return widget

    # -------------------------
    # SELEZIONE 
    # -------------------------

    def select_item(self, item):
        a = item.data(0, Qt.UserRole)
        if not a:
            return

        self.selected_assignment = a
        self.tree.setCurrentItem(item)
        self.update_highlight()
        self.load_availability(a)

    def on_item_clicked(self, item, _):
        a = item.data(0, Qt.UserRole)
        if not a:
            return

        self.selected_assignment = a
        self.tree.setCurrentItem(item)

        self.update_highlight()
        self.load_availability(a)

    # -------------------------
    # HIGHLIGHT VISIVO
    # -------------------------

    def update_highlight(self):
        for a, item in self.item_map.items():
            widget = self.tree.itemWidget(item, 0)
            if not widget:
                continue

            if a == self.selected_assignment:
                widget.setStyleSheet("background-color: #6d5110;")
            else:
                widget.setStyleSheet("")

    # -------------------------
    # LISTA
    # -------------------------

    def load_availability(self, assignment):
        self.teacher_list.clear()

        if not assignment:
            return

        slot_key = (assignment.sede, assignment.ora)
        target_classes = self.slot_classes.get(slot_key, set())

        hour_index = assignment.ora
        site_filter = assignment.sede

        availabilities = self.av.get_availability_by_hour_index(hour_index)

        # filtro per sede
        availabilities = [
            av for av in availabilities
            if av.timeslot.site == site_filter
        ]

        priority_map = {
            TYPE.DISPONIBILE: 0,
            TYPE.GITA: 1,
            TYPE.PROGETTO: 2,
            TYPE.STUDIO_ASSISTITO: 3,
            TYPE.PAGAMENTO: 4
        }

        def get_priority(av):
            return priority_map.get(av.type_av, 99)

        # ordina per priorità
        availabilities.sort(key=get_priority)

        for av in availabilities:
            teacher_name = av.teacher.strip()

            teacher_classes = self.av.teacher_classes_map.get(teacher_name, set())

            preferred = teacher_classes & target_classes

            preferred_str = ""
            if preferred:
                preferred_str = "[" + ", ".join(sorted(preferred)) + "]"
            
            disp_type = av.type_av

            item = QListWidgetItem(f"{preferred_str} {teacher_name} - {disp_type.value}")

            if preferred:
                font = item.font()
                font.setUnderline(True)
                item.setFont(font)
                item.setForeground(Qt.red)

            item.setData(Qt.UserRole, teacher_name)

            # docente già assegnato a quell’ora
            if self.is_teacher_used(teacher_name, hour_index):
                font = item.font()
                font.setStrikeOut(True)
                item.setFont(font)
                item.setForeground(Qt.gray)

            # colorazione per tipo
            if disp_type == TYPE.DISPONIBILE:
                item.setBackground(Qt.white)
                item.setForeground(Qt.black)

            elif disp_type == TYPE.GITA:
                item.setBackground(Qt.yellow)
                item.setForeground(Qt.black)

            elif disp_type == TYPE.PROGETTO:
                item.setBackground(Qt.cyan)
                item.setForeground(Qt.black)

            elif disp_type == TYPE.STUDIO_ASSISTITO:
                item.setBackground(Qt.green)
                item.setForeground(Qt.black)

            elif disp_type == TYPE.PAGAMENTO:
                item.setBackground(Qt.magenta)
                item.setForeground(Qt.black)

            else:
                item.setBackground(Qt.lightGray)
                item.setForeground(Qt.black)

            self.teacher_list.addItem(item)

    # -------------------------
    # ASSEGNA
    # -------------------------

    def assign_from_list(self, item):
        if self.selected_assignment:
            teacher = item.data(Qt.UserRole)
            self.set_teacher(self.selected_assignment, teacher)

    # -------------------------
    # LOGICA
    # -------------------------

    def set_teacher(self, assignment, teacher):
        old = assignment.supplente

        # rimuove vecchia assegnazione
        if old:
            self.teacher_assignments.pop(old, None)
            self.teacher_hour_assignments.pop((old, assignment.ora), None)

        assignment.supplente = teacher

        # aggiunge nuova assegnazione
        if teacher:
            self.teacher_assignments[teacher] = assignment
            self.teacher_hour_assignments[(teacher, assignment.ora)] = assignment

        self.refresh()
        self.mark_dirty()
    
    def is_teacher_used(self, teacher, hour_index):
        return (teacher, hour_index) in self.teacher_hour_assignments

    def on_teacher_changed(self, assignment, text):
        self.set_teacher(assignment, text.strip())

    def on_note_changed(self, assignment, text):
        assignment.note = text

        self.mark_dirty()

    # -------------------------
    # REFRESH
    # -------------------------

    def refresh(self):
        if self.selected_assignment:
            self.load_availability(self.selected_assignment)

        self.refresh_tree_values()
        self.update_highlight()

    def refresh_tree_values(self):
        for a, item in self.item_map.items():
            w = self.tree.itemWidget(item, 0)
            if not w:
                continue

            edits = w.findChildren(QLineEdit)
            if len(edits) >= 2:

                edits[0].blockSignals(True)
                edits[0].setText(a.supplente)
                edits[0].blockSignals(False)

                edits[1].blockSignals(True)
                edits[1].setText(a.note)
                edits[1].blockSignals(False)

    # -------------------------------
    # DATE & SAVING
    # -------------------------------

    def mark_dirty(self):
        self.dirty = True
    
    def clear_dirty(self):
        self.dirty = False

    def save_current_session(self):

        if self.target_date is None:
            return
        
        if not self.dirty:
            return

        self.session_manager.save(
            self.target_date,
            self.assignments
        )

        self.clear_dirty()

    def on_date_changed(self, qdate):

        new_date = date(
            qdate.year(),
            qdate.month(),
            qdate.day()
        )

        if new_date == self.target_date:
            return
        
        self.save_current_session()

        self.load_day(new_date)

    def sync_date_picker(self):
        
        self.date_picker.blockSignals(True)

        self.date_picker.setDate(
            QDate(
                self.target_date.year,
                self.target_date.month,
                self.target_date.day
            )
        )

        self.date_picker.blockSignals(False)
    
    def closeEvent(self, event):
        
        self.save_current_session()

        event.accept()


    # -------------------------
    # PDF
    # -------------------------

    def export_pdf(self):
        doc = SimpleDocTemplate("supplenze.pdf", pagesize=A4)
        elements = []

        for sede in ["Succursale", "Sede"]:
            data = [["Ora", "Classe", "Supplente", "Firma", "Note"]]

            for a in self.assignments:
                if a.sede == sede:
                    data.append([a.ora, a.classe, a.supplente, "", a.note])

            table = Table(data, repeatRows=1)

            table.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ]))

            elements.append(table)
            elements.append(Spacer(1, 20))

        doc.build(elements)

# -------------------------
# RUN
# -------------------------

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.resize(1100, 650)
    w.show()
    sys.exit(app.exec())