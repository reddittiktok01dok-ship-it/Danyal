"""Kommandozeilenschnittstelle für das todo-Programm."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from todo.storage import add_task, delete_task, load_tasks, mark_done, mark_undone


def get_todo_path() -> Path:
    """Ermittelt den Pfad der Aufgabendatei (TODO_FILE oder ./todo.json)."""
    env = os.environ.get("TODO_FILE")
    if env:
        return Path(env)
    return Path.cwd() / "todo.json"


def _build_parser() -> argparse.ArgumentParser:
    """Erzeugt den Argumentparser mit den Unterbefehlen add, list, done, undo und delete."""
    parser = argparse.ArgumentParser(
        prog="todo", description="Aufgaben in einer JSON-Datei verwalten."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Neue Aufgabe hinzufügen")
    p_add.add_argument("text", help="Text der Aufgabe")

    sub.add_parser("list", help="Alle Aufgaben anzeigen")

    p_done = sub.add_parser("done", help="Aufgabe als erledigt markieren")
    p_done.add_argument("number", type=int, help="Nummer der Aufgabe")

    p_undo = sub.add_parser(
        "undo", help="Erledigte Aufgabe wieder auf offen setzen"
    )
    p_undo.add_argument("number", type=int, help="Nummer der Aufgabe")

    p_delete = sub.add_parser(
        "delete", help="Aufgabe löschen (nachfolgende Nummern rücken auf)"
    )
    p_delete.add_argument("number", type=int, help="Nummer der Aufgabe")

    return parser


def _error(message: str) -> int:
    """Gibt eine Fehlermeldung nach stderr aus und liefert Exit-Code 1."""
    print(f"Fehler: {message}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    """Einstiegspunkt: parst Argumente, führt den Befehl aus, gibt Exit-Code zurück."""
    args = _build_parser().parse_args(argv)
    path = get_todo_path()

    try:
        if args.command == "add":
            if not args.text.strip():
                return _error("Text darf nicht leer sein.")
            number = add_task(path, args.text)
            print(f"Hinzugefügt: {number}. {args.text.strip()}")
            return 0

        if args.command == "list":
            tasks = load_tasks(path)
            if not tasks:
                print("Keine Aufgaben.")
                return 0
            for n, task in enumerate(tasks, start=1):
                mark = "x" if task["done"] else " "
                print(f"{n}. [{mark}] {task['text']}")
            return 0

        if args.command == "done":
            try:
                task = mark_done(path, args.number)
            except IndexError:
                return _error(f"Aufgabe {args.number} existiert nicht.")
            print(f"Erledigt: {args.number}. {task['text']}")
            return 0

        if args.command == "undo":
            try:
                task = mark_undone(path, args.number)
            except IndexError:
                return _error(f"Aufgabe {args.number} existiert nicht.")
            print(f"Wieder offen: {args.number}. {task['text']}")
            return 0

        if args.command == "delete":
            try:
                task = delete_task(path, args.number)
            except IndexError:
                return _error(f"Aufgabe {args.number} existiert nicht.")
            print(f"Gelöscht: {args.number}. {task['text']}")
            return 0
    except ValueError:
        # Ungültiges JSON, falsche Struktur oder falsches Encoding.
        return _error(f"Datei {path} ist beschädigt.")
    except OSError:
        return _error(f"Datei {path} kann nicht gelesen oder geschrieben werden.")

    return 1  # unerreichbar: Unterbefehl ist Pflicht
