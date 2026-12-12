# Plan: Startprojekt

## Ziel

Ein kleines Python-Kommandozeilenprogramm `todo`, mit dem man Aufgaben in einer JSON-Datei anlegen, auflisten und als erledigt markieren kann. Nur Standardbibliothek (argparse, json, pathlib), Tests mit pytest, Python >= 3.10.

## Ordnerstruktur

```
Danyal/
├── README.md
├── PLAN.md
├── .gitignore
├── pyproject.toml
├── src/
│   └── todo/
│       ├── __init__.py
│       ├── __main__.py      # Start mit: python -m todo
│       ├── cli.py           # argparse: add, list, done
│       └── storage.py       # Aufgaben aus todo.json laden und speichern
└── tests/
    └── test_storage.py
```

## Erste drei Arbeitsschritte

1. Grundgerüst anlegen: Ordner `src/todo/` und `tests/`, leeres `__init__.py`, `.gitignore` (`__pycache__/`, `.venv/`, `todo.json`) und minimale `pyproject.toml` (Name „todo“, `requires-python = ">=3.10"`, Paketpfad `src`).
2. `storage.py` mit `load_tasks(path)` (gibt `[]` zurück, wenn die Datei fehlt) und `save_tasks(path, tasks)` (speichert als JSON); dazu `tests/test_storage.py` mit einem Speichern-und-Laden-Test über `tmp_path`.
3. `cli.py` und `__main__.py` mit den Unterbefehlen `add "Text"`, `list` (Nummer und [x]/[ ]) und `done <Nummer>`; danach von Hand prüfen mit `PYTHONPATH=src python -m todo add "Test"` und `PYTHONPATH=src python -m todo list`.
