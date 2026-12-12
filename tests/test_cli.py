import json

import pytest

from todo.cli import main


@pytest.fixture
def todo_file(tmp_path, monkeypatch):
    path = tmp_path / "todo.json"
    monkeypatch.setenv("TODO_FILE", str(path))
    return path


def test_add_prints_confirmation(todo_file, capsys):
    assert main(["add", "Einkaufen"]) == 0
    assert capsys.readouterr().out == "Hinzugefügt: 1. Einkaufen\n"
    assert todo_file.exists()


def test_add_empty_text_errors(todo_file, capsys):
    assert main(["add", "   "]) == 1
    captured = capsys.readouterr()
    assert captured.err.strip() == "Fehler: Text darf nicht leer sein."
    assert captured.out == ""
    assert not todo_file.exists()


def test_list_with_tasks(todo_file, capsys):
    main(["add", "Einkaufen"])
    main(["add", "Putzen"])
    main(["done", "1"])
    capsys.readouterr()
    assert main(["list"]) == 0
    assert capsys.readouterr().out == "1. [x] Einkaufen\n2. [ ] Putzen\n"


def test_list_without_file_does_not_create_it(todo_file, capsys):
    assert main(["list"]) == 0
    assert capsys.readouterr().out == "Keine Aufgaben.\n"
    assert not todo_file.exists()


def test_list_empty_list(todo_file, capsys):
    todo_file.write_text("[]\n", encoding="utf-8")
    assert main(["list"]) == 0
    assert capsys.readouterr().out == "Keine Aufgaben.\n"


def test_done_marks_task(todo_file, capsys):
    main(["add", "Einkaufen"])
    capsys.readouterr()
    assert main(["done", "1"]) == 0
    assert capsys.readouterr().out == "Erledigt: 1. Einkaufen\n"


@pytest.mark.parametrize("number", ["5", "0", "-1"])
def test_done_nonexistent_task_errors(todo_file, capsys, number):
    main(["add", "Einkaufen"])
    capsys.readouterr()
    assert main(["done", number]) == 1
    assert capsys.readouterr().err.strip() == f"Fehler: Aufgabe {number} existiert nicht."


@pytest.mark.parametrize("content", ["{kaputt", '{"a": 1}'])
@pytest.mark.parametrize("args", [["list"], ["add", "X"], ["done", "1"]])
def test_corrupt_file_errors(todo_file, capsys, content, args):
    todo_file.write_text(content, encoding="utf-8")
    assert main(args) == 1
    assert capsys.readouterr().err.strip() == f"Fehler: Datei {todo_file} ist beschädigt."
    assert todo_file.read_text(encoding="utf-8") == content


def test_default_path_is_cwd_todo_json(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("TODO_FILE", raising=False)
    monkeypatch.chdir(tmp_path)
    assert main(["add", "Einkaufen"]) == 0
    assert (tmp_path / "todo.json").exists()


@pytest.mark.parametrize("args", [[], ["unbekannt"], ["done", "abc"]])
def test_argparse_errors_raise_system_exit_2(todo_file, args):
    with pytest.raises(SystemExit) as excinfo:
        main(args)
    assert excinfo.value.code == 2


# --- Nachtrag 1: Robustheit ---

INVALID_TASK_CONTENTS = [
    '[{"done": false}]',
    '[{"text": "x"}]',
    '[{"text": 5, "done": false}]',
    '[{"text": "x", "done": 0}]',
    '[{"text": "x", "done": 1}]',
    '[{"text": "x", "done": "true"}]',
    "[1]",
    '[{"text": "ok", "done": false}, {"text": "x", "done": 1}]',
]


@pytest.mark.parametrize("content", INVALID_TASK_CONTENTS)
@pytest.mark.parametrize("args", [["list"], ["add", "X"], ["done", "1"]])
def test_invalid_task_reports_corrupt_file(todo_file, capsys, content, args):
    todo_file.write_text(content, encoding="utf-8")
    before = todo_file.read_bytes()
    assert main(args) == 1
    captured = capsys.readouterr()
    assert captured.err.strip() == f"Fehler: Datei {todo_file} ist beschädigt."
    assert captured.out == ""
    assert todo_file.read_bytes() == before


def test_invalid_utf8_reports_corrupt_file(todo_file, capsys):
    todo_file.write_bytes(b"\xff\xfe\x00kaputt")
    assert main(["list"]) == 1
    assert capsys.readouterr().err.strip() == f"Fehler: Datei {todo_file} ist beschädigt."


@pytest.mark.parametrize("args", [["list"], ["add", "X"], ["done", "1"]])
def test_todo_file_is_directory_reports_io_error(tmp_path, monkeypatch, capsys, args):
    monkeypatch.setenv("TODO_FILE", str(tmp_path))
    assert main(args) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == (
        f"Fehler: Datei {tmp_path} kann nicht gelesen oder geschrieben werden."
    )
    assert "Traceback" not in captured.err
    assert tmp_path.is_dir()


def test_add_empty_text_on_directory_reports_empty_text(tmp_path, monkeypatch, capsys):
    # C: leerer Text wird VOR jedem Dateizugriff geprüft
    monkeypatch.setenv("TODO_FILE", str(tmp_path))
    assert main(["add", "  "]) == 1
    assert capsys.readouterr().err.strip() == "Fehler: Text darf nicht leer sein."


def test_list_does_not_modify_file(todo_file, capsys):
    content = '[{"text": "Einkaufen", "done": true, "extra": 1}, {"text": "Putzen", "done": false}]'
    todo_file.write_text(content, encoding="utf-8")
    before = todo_file.read_bytes()
    assert main(["list"]) == 0
    assert capsys.readouterr().out == "1. [x] Einkaufen\n2. [ ] Putzen\n"
    assert todo_file.read_bytes() == before


# --- Nachtrag 2: undo ---


def test_undo_reopens_task(todo_file, capsys):
    main(["add", "Einkaufen"])
    main(["done", "1"])
    capsys.readouterr()
    assert main(["undo", "1"]) == 0
    captured = capsys.readouterr()
    assert captured.out == "Wieder offen: 1. Einkaufen\n"
    assert captured.err == ""


def test_undo_already_open_is_no_error(todo_file, capsys):
    main(["add", "Einkaufen"])
    capsys.readouterr()
    assert main(["undo", "1"]) == 0
    assert capsys.readouterr().out == "Wieder offen: 1. Einkaufen\n"


def test_add_done_undo_list_roundtrip(todo_file, capsys):
    main(["add", "Einkaufen"])
    main(["add", "Putzen"])
    main(["done", "1"])
    main(["done", "2"])
    main(["undo", "1"])
    capsys.readouterr()
    assert main(["list"]) == 0
    assert capsys.readouterr().out == "1. [ ] Einkaufen\n2. [x] Putzen\n"


@pytest.mark.parametrize("number", ["5", "0", "-1"])
def test_undo_nonexistent_task_errors(todo_file, capsys, number):
    main(["add", "Einkaufen"])
    main(["done", "1"])
    capsys.readouterr()
    before = todo_file.read_bytes()
    assert main(["undo", number]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == f"Fehler: Aufgabe {number} existiert nicht."
    assert todo_file.read_bytes() == before


def test_undo_non_integer_is_argparse_error(todo_file):
    with pytest.raises(SystemExit) as excinfo:
        main(["undo", "abc"])
    assert excinfo.value.code == 2


def test_undo_without_number_is_argparse_error(todo_file):
    with pytest.raises(SystemExit) as excinfo:
        main(["undo"])
    assert excinfo.value.code == 2


@pytest.mark.parametrize("content", ["{kaputt", '{"a": 1}'] + INVALID_TASK_CONTENTS)
def test_undo_corrupt_file_errors(todo_file, capsys, content):
    todo_file.write_text(content, encoding="utf-8")
    before = todo_file.read_bytes()
    assert main(["undo", "1"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == f"Fehler: Datei {todo_file} ist beschädigt."
    assert todo_file.read_bytes() == before


def test_undo_todo_file_is_directory_reports_io_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("TODO_FILE", str(tmp_path))
    assert main(["undo", "1"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == (
        f"Fehler: Datei {tmp_path} kann nicht gelesen oder geschrieben werden."
    )
    assert "Traceback" not in captured.err
    assert tmp_path.is_dir()


# --- Nachtrag 3: delete ---


@pytest.fixture
def three_tasks(todo_file, capsys):
    main(["add", "Einkaufen"])
    main(["add", "Putzen"])
    main(["add", "Kochen"])
    capsys.readouterr()
    return todo_file


def test_delete_prints_old_number_and_shifts(three_tasks, capsys):  # (8)
    assert main(["delete", "2"]) == 0
    captured = capsys.readouterr()
    assert captured.out == "Gelöscht: 2. Putzen\n"
    assert captured.err == ""
    assert main(["list"]) == 0
    assert capsys.readouterr().out == "1. [ ] Einkaufen\n2. [ ] Kochen\n"


def test_numbers_shift_after_delete_for_done(todo_file, capsys):  # (9)
    main(["add", "Einkaufen"])
    main(["add", "Putzen"])
    capsys.readouterr()
    assert main(["delete", "1"]) == 0
    assert capsys.readouterr().out == "Gelöscht: 1. Einkaufen\n"
    assert main(["done", "1"]) == 0
    assert capsys.readouterr().out == "Erledigt: 1. Putzen\n"
    main(["list"])
    assert capsys.readouterr().out == "1. [x] Putzen\n"


def test_delete_done_task(todo_file, capsys):
    main(["add", "Einkaufen"])
    main(["add", "Putzen"])
    main(["done", "2"])
    capsys.readouterr()
    assert main(["delete", "2"]) == 0
    assert capsys.readouterr().out == "Gelöscht: 2. Putzen\n"


def test_delete_last_remaining_task(todo_file, capsys):  # (10)
    main(["add", "Einkaufen"])
    capsys.readouterr()
    assert main(["delete", "1"]) == 0
    assert capsys.readouterr().out == "Gelöscht: 1. Einkaufen\n"
    assert todo_file.exists()
    assert json.loads(todo_file.read_text(encoding="utf-8")) == []
    assert todo_file.read_text(encoding="utf-8") == "[]\n"
    assert main(["list"]) == 0
    assert capsys.readouterr().out == "Keine Aufgaben.\n"


@pytest.mark.parametrize("number", ["5", "0", "-1", "4"])
def test_delete_nonexistent_task_errors(three_tasks, capsys, number):  # (11)
    before = three_tasks.read_bytes()
    assert main(["delete", number]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == f"Fehler: Aufgabe {number} existiert nicht."
    assert three_tasks.read_bytes() == before


@pytest.mark.parametrize("number", ["1", "5", "0", "-1"])
def test_delete_without_file_errors_and_creates_nothing(todo_file, capsys, number):  # (11)
    assert main(["delete", number]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == f"Fehler: Aufgabe {number} existiert nicht."
    assert not todo_file.exists()


@pytest.mark.parametrize("args", [["delete", "abc"], ["delete"], ["delete", "1.5"]])
def test_delete_argparse_errors(todo_file, args):  # (12)
    with pytest.raises(SystemExit) as excinfo:
        main(args)
    assert excinfo.value.code == 2
    assert not todo_file.exists()


@pytest.mark.parametrize("content", ["{kaputt", '{"a": 1}'] + INVALID_TASK_CONTENTS)
def test_delete_corrupt_file_errors(todo_file, capsys, content):  # (13)
    todo_file.write_text(content, encoding="utf-8")
    before = todo_file.read_bytes()
    assert main(["delete", "1"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == f"Fehler: Datei {todo_file} ist beschädigt."
    assert todo_file.read_bytes() == before


def test_delete_todo_file_is_directory_reports_io_error(tmp_path, monkeypatch, capsys):  # (14)
    monkeypatch.setenv("TODO_FILE", str(tmp_path))
    assert main(["delete", "1"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == (
        f"Fehler: Datei {tmp_path} kann nicht gelesen oder geschrieben werden."
    )
    assert "Traceback" not in captured.err
    assert tmp_path.is_dir()


def test_delete_uses_default_path(tmp_path, monkeypatch, capsys):  # (15)
    monkeypatch.delenv("TODO_FILE", raising=False)
    monkeypatch.chdir(tmp_path)
    main(["add", "Einkaufen"])
    main(["add", "Putzen"])
    capsys.readouterr()
    assert main(["delete", "1"]) == 0
    assert capsys.readouterr().out == "Gelöscht: 1. Einkaufen\n"
    assert json.loads((tmp_path / "todo.json").read_text(encoding="utf-8")) == [
        {"text": "Putzen", "done": False}
    ]


def test_help_mentions_delete(capsys):  # (16)
    with pytest.raises(SystemExit) as excinfo:
        main(["--help"])
    assert excinfo.value.code == 0
    assert "delete" in capsys.readouterr().out


def test_delete_help_mentions_number(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["delete", "--help"])
    assert excinfo.value.code == 0
    assert "Nummer der Aufgabe" in capsys.readouterr().out
