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
