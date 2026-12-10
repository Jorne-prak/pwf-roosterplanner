"""Read-only metrics for fictional timetable calculation."""
import time
import pandas as pd

def timed_generate(generate_func, data):
    start = time.perf_counter()
    result, problems = generate_func(data)
    return result, problems, round(time.perf_counter() - start, 3)

def metrics(result, data, elapsed):
    students = data['Leerlingen']
    if result is None:
        return {'Berekeningstijd (s)': elapsed, 'Leerlingen in invoer': len(students),
                'Leerlingen in rooster': 0, 'Roosterregels': 0,
                'Praktijkgroepen gepland': 0, 'Hoofdvakleerlingen': 0}
    group_rows = result[result['groep'].astype(str).str.startswith('PG-')]
    head_students = students['hoofdvak'].astype(str).str.strip().ne('').sum()
    return {'Berekeningstijd (s)': elapsed,
            'Leerlingen in invoer': len(students),
            'Leerlingen in rooster': result['leerling'].nunique(),
            'Roosterregels': len(result),
            'Praktijkgroepen gepland': group_rows['groep'].nunique(),
            'Hoofdvakleerlingen': int(head_students)}
