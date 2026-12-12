# Danyal

Mein Projekt.

Danyal soll ein einfaches Kommandozeilenprogramm in Python werden, mit dem man Aufgaben anlegen, auflisten und abhaken kann. Den Plan mit Ordnerstruktur und ersten Arbeitsschritten findest du in [PLAN.md](PLAN.md).

## Installation

Voraussetzung: Python >= 3.10. Im Projektordner installieren:

```console
$ python3 -m pip install -e .
```

Danach steht der Befehl `todo` in jedem Ordner zur Verfügung, z. B. `todo add "Einkaufen"` oder `todo list`. Damit die Aufgaben immer in derselben Datei landen, statt in einer `todo.json` im jeweils aktuellen Ordner, kannst du `TODO_FILE` dauerhaft setzen, z. B. in `~/.bashrc`: `export TODO_FILE=~/aufgaben.json`.

## Benutzung

Ohne Installation funktionieren die Befehle im Projektordner so:

```console
$ PYTHONPATH=src python3 -m todo add "Einkaufen"
Hinzugefügt: 1. Einkaufen
$ PYTHONPATH=src python3 -m todo list
1. [ ] Einkaufen
$ PYTHONPATH=src python3 -m todo done 1
Erledigt: 1. Einkaufen
$ PYTHONPATH=src python3 -m todo list
1. [x] Einkaufen
$ PYTHONPATH=src python3 -m todo undo 1
Wieder offen: 1. Einkaufen
$ PYTHONPATH=src python3 -m todo list
1. [ ] Einkaufen
```

Mit `undo NUMMER` wird eine erledigte Aufgabe wieder auf offen gesetzt.

Die Aufgaben werden in `todo.json` im aktuellen Ordner gespeichert. Mit der Umgebungsvariable `TODO_FILE` lässt sich ein anderer Speicherort wählen, z. B. `TODO_FILE=~/aufgaben.json PYTHONPATH=src python3 -m todo list`.

Tests ausführen:

```console
$ python3 -m pytest
```
