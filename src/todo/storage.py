"""Laden und Speichern der Aufgabenliste in einer JSON-Datei."""

import json
from pathlib import Path


def load_tasks(path: Path) -> list[dict]:
    """Lädt die Aufgaben; fehlt die Datei, wird eine leere Liste geliefert."""
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Datei {path} enthält keine Liste.")
    for n, task in enumerate(data, start=1):
        if not _is_valid_task(task):
            raise ValueError(f"Datei {path} enthält eine ungültige Aufgabe (Nr. {n}).")
    return data


def _is_valid_task(task: object) -> bool:
    """Prüft, ob ein Element ein dict mit "text" (str) und "done" (bool) ist."""
    return (
        isinstance(task, dict)
        and isinstance(task.get("text"), str)
        and type(task.get("done")) is bool
    )


def save_tasks(path: Path, tasks: list[dict]) -> None:
    """Schreibt die Aufgaben vollständig als formatiertes JSON (UTF-8)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(tasks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def add_task(path: Path, text: str) -> int:
    """Fügt eine neue Aufgabe hinzu und gibt ihre Nummer zurück."""
    text = text.strip()
    if not text:
        raise ValueError("Text darf nicht leer sein.")
    tasks = load_tasks(path)
    tasks.append({"text": text, "done": False})
    save_tasks(path, tasks)
    return len(tasks)


def mark_done(path: Path, number: int) -> dict:
    """Markiert die Aufgabe mit der 1-basierten Nummer als erledigt."""
    tasks = load_tasks(path)
    if number < 1 or number > len(tasks):
        raise IndexError(f"Aufgabe {number} existiert nicht.")
    task = tasks[number - 1]
    task["done"] = True
    save_tasks(path, tasks)
    return task


def mark_undone(path: Path, number: int) -> dict:
    """Setzt die Aufgabe mit der 1-basierten Nummer wieder auf offen."""
    tasks = load_tasks(path)
    if number < 1 or number > len(tasks):
        raise IndexError(f"Aufgabe {number} existiert nicht.")
    task = tasks[number - 1]
    task["done"] = False
    save_tasks(path, tasks)
    return task


def delete_task(path: Path, number: int) -> dict:
    """Löscht die Aufgabe mit der 1-basierten Nummer; nachfolgende rücken auf."""
    tasks = load_tasks(path)
    if number < 1 or number > len(tasks):
        raise IndexError(f"Aufgabe {number} existiert nicht.")
    task = tasks.pop(number - 1)
    save_tasks(path, tasks)
    return task
