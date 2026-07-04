from datetime import datetime

HOURS = {
    "08:00": 1,
    "08:55": 2,
    "09:50": 3, 
    # ricreazione dalle 10:45
    "11:00": 4,
    "11:55": 5,
    "12:50": 6,
    # pausa dalle 13:45
    #"13:45", # introdotto perché c'è uno che ha ricevimento alle 13:45. probabilmente sballa l'indice delle lezioni. TODO sistemare
    "14:00": 7
    # fine alle 14:45
}

def get_hour_index(time_str: str) -> int:

    return HOURS.get(time_str, -1)

def get_times():
    return sorted(HOURS.keys(), key=lambda t: HOURS[t])

def normalize_time(t: str) -> str:
    h, m = t.strip().split(":")
    return f"{int(h):02d}:{int(m):02d}"

def get_time_index_from_interval(time_from: str, time_to: str):
    time_from = normalize_time(time_from)
    time_to = normalize_time(time_to)
    
    t_from = HOURS.get(time_from, -1)
    t_to = HOURS.get(time_to, -1) - 1

    slots = []

    slots.append(t_from)

    if (t_to != t_from):
        slots.append(t_to)

    return slots


def get_hour_from_clock(time_str: str) -> int:
    """
    Ritorna l'indice dell'ora scolastica in cui cade un orario reale (es. 09:55).
    Se l'orario è prima della prima ora o dopo l'ultima, restituisce -1.
    """

    # normalizza input
    t = normalize_time(time_str)
    t_dt = datetime.strptime(t, "%H:%M")

    # ordina le ore scolastiche
    times = sorted(HOURS.items(), key=lambda x: x[1])

    previous_time = None
    previous_index = None

    for hour_time, index in times:
        current_dt = datetime.strptime(hour_time, "%H:%M")

        # prima iterazione
        if previous_time is None:
            previous_time = current_dt
            previous_index = index
            continue

        # se l'orario cade tra previous_time e current_time
        if previous_time <= t_dt < current_dt:
            return previous_index

        previous_time = current_dt
        previous_index = index

    # se è oltre l'ultima fascia
    if t_dt >= datetime.strptime(times[-1][0], "%H:%M"):
        return times[-1][1]

    return -1