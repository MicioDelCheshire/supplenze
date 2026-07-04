import json
from pathlib import Path
from datetime import date


class SessionManager:

    def __init__(self, folder="sessions"):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    # -------------------------
    # utility
    # -------------------------

    def _file_for_date(self, target_date: date):
        return self.folder / f"{target_date.isoformat()}.json"

    # -------------------------
    # salva
    # -------------------------

    def save(self, target_date: date, assignments):

        filename = self._file_for_date(target_date)

        data = {
            "date": target_date.isoformat(),
            "assignments": [
                a.to_dict()
                for a in assignments
            ]
        }

        with open(filename, "w", encoding="utf8") as f:
            json.dump(
                data,
                f,
                ensure_ascii=False,
                indent=4
            )

    # -------------------------
    # carica
    # -------------------------

    def load(self, target_date: date):

        filename = self._file_for_date(target_date)

        if not filename.exists():
            return None

        with open(filename, encoding="utf8") as f:
            return json.load(f)

    # -------------------------
    # esiste?
    # -------------------------

    def exists(self, target_date: date):
        return self._file_for_date(target_date).exists()

    # -------------------------
    # ultima sessione
    # -------------------------

    def get_last_session_date(self):

        files = list(self.folder.glob("*.json"))

        if not files:
            return None

        latest = max(files, key=lambda p: p.stat().st_mtime)

        return date.fromisoformat(latest.stem)