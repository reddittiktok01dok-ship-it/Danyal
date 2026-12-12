import json

import pytest

from todo.storage import add_task, load_tasks, mark_done, save_tasks


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "sub" / "todo.json"
    tasks = [{"text": "Einkaufen", "done": False}, {"text": "Grüße", "done": True}]
    save_tasks(path, tasks)
    assert load_tasks(path) == tasks
    content = path.read_text(encoding="utf-8")
    assert content == json.dumps(tasks, indent=2, ensure_ascii=False) + "\n"


def test_load_missing_file_returns_empty_list(tmp_path):
    path = tmp_path / "todo.json"
    assert load_tasks(path) == []
    assert not path.exists()


def test_load_invalid_json_raises(tmp_path):
    path = tmp_path / "todo.json"
    path.write_text("{kaputt", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        load_tasks(path)


def test_load_non_list_raises_value_error(tmp_path):
    path = tmp_path / "todo.json"
    path.write_text('{"text": "x"}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_tasks(path)


def test_add_task_trims_and_returns_number(tmp_path):
    path = tmp_path / "todo.json"
    assert add_task(path, "  Einkaufen  ") == 1
    assert add_task(path, "Putzen") == 2
    assert load_tasks(path) == [
        {"text": "Einkaufen", "done": False},
        {"text": "Putzen", "done": False},
    ]


def test_add_task_empty_text_raises_without_writing(tmp_path):
    path = tmp_path / "todo.json"
    with pytest.raises(ValueError, match="Text darf nicht leer sein."):
        add_task(path, "   ")
    assert not path.exists()


def test_mark_done_valid(tmp_path):
    path = tmp_path / "todo.json"
    add_task(path, "Einkaufen")
    task = mark_done(path, 1)
    assert task == {"text": "Einkaufen", "done": True}
    assert load_tasks(path) == [{"text": "Einkaufen", "done": True}]


@pytest.mark.parametrize("number", [0, -1, 2])
def test_mark_done_invalid_number_raises_without_writing(tmp_path, number):
    path = tmp_path / "todo.json"
    add_task(path, "Einkaufen")
    before = path.read_text(encoding="utf-8")
    with pytest.raises(IndexError, match=f"Aufgabe {number} existiert nicht."):
        mark_done(path, number)
    assert path.read_text(encoding="utf-8") == before


def test_mark_done_already_done_is_no_error(tmp_path):
    path = tmp_path / "todo.json"
    add_task(path, "Einkaufen")
    mark_done(path, 1)
    assert mark_done(path, 1) == {"text": "Einkaufen", "done": True}
