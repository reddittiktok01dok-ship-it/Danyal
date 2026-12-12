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


# --- Nachtrag 1: Robustheit (A) ---

INVALID_TASK_FILES = [
    ('[{"done": false}]', 1),
    ('[{"text": "x"}]', 1),
    ('[{"text": 5, "done": false}]', 1),
    ('[{"text": null, "done": false}]', 1),
    ('[{"text": "x", "done": 0}]', 1),
    ('[{"text": "x", "done": 1}]', 1),
    ('[{"text": "x", "done": "true"}]', 1),
    ('[{"text": "x", "done": null}]', 1),
    ("[1]", 1),
    ('["x"]', 1),
    ("[[]]", 1),
    ('[{"text": "ok", "done": false}, {"text": "x", "done": 1}]', 2),
]


@pytest.mark.parametrize("content,number", INVALID_TASK_FILES)
def test_load_invalid_task_raises_value_error(tmp_path, content, number):
    path = tmp_path / "todo.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError) as excinfo:
        load_tasks(path)
    assert str(excinfo.value) == f"Datei {path} enthält eine ungültige Aufgabe (Nr. {number})."


def test_load_allows_extra_keys(tmp_path):
    path = tmp_path / "todo.json"
    tasks = [{"text": "x", "done": True, "prio": 3}]
    path.write_text(json.dumps(tasks), encoding="utf-8")
    assert load_tasks(path) == tasks


def test_load_empty_list_is_valid(tmp_path):
    path = tmp_path / "todo.json"
    path.write_text("[]", encoding="utf-8")
    assert load_tasks(path) == []


@pytest.mark.parametrize("content,number", INVALID_TASK_FILES)
def test_add_task_on_invalid_task_file_raises_without_writing(tmp_path, content, number):
    path = tmp_path / "todo.json"
    path.write_text(content, encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(ValueError):
        add_task(path, "Neu")
    assert path.read_bytes() == before


@pytest.mark.parametrize("content,number", INVALID_TASK_FILES)
def test_mark_done_on_invalid_task_file_raises_without_writing(tmp_path, content, number):
    path = tmp_path / "todo.json"
    path.write_text(content, encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(ValueError):
        mark_done(path, 1)
    assert path.read_bytes() == before


def test_load_directory_raises_os_error(tmp_path):
    # storage.py fängt OSError nicht ab (Nachtrag 1, B)
    with pytest.raises(OSError):
        load_tasks(tmp_path)


# --- Nachtrag 2: undo ---

from todo import storage as _storage  # noqa: E402


def test_mark_undone_valid(tmp_path):
    path = tmp_path / "todo.json"
    add_task(path, "Einkaufen")
    add_task(path, "Putzen")
    mark_done(path, 1)
    mark_done(path, 2)
    task = _storage.mark_undone(path, 2)
    assert task == {"text": "Putzen", "done": False}
    assert load_tasks(path) == [
        {"text": "Einkaufen", "done": True},
        {"text": "Putzen", "done": False},
    ]
    content = path.read_text(encoding="utf-8")
    assert content == json.dumps(load_tasks(path), indent=2, ensure_ascii=False) + "\n"


def test_mark_undone_already_open_is_no_error(tmp_path):
    path = tmp_path / "todo.json"
    add_task(path, "Einkaufen")
    assert _storage.mark_undone(path, 1) == {"text": "Einkaufen", "done": False}
    assert load_tasks(path) == [{"text": "Einkaufen", "done": False}]


@pytest.mark.parametrize("number", [0, -1, 2])
def test_mark_undone_invalid_number_raises_without_writing(tmp_path, number):
    path = tmp_path / "todo.json"
    add_task(path, "Einkaufen")
    mark_done(path, 1)
    before = path.read_bytes()
    with pytest.raises(IndexError) as excinfo:
        _storage.mark_undone(path, number)
    assert str(excinfo.value) == f"Aufgabe {number} existiert nicht."
    assert path.read_bytes() == before


def test_mark_undone_missing_file_raises_without_creating(tmp_path):
    path = tmp_path / "todo.json"
    with pytest.raises(IndexError, match="Aufgabe 1 existiert nicht."):
        _storage.mark_undone(path, 1)
    assert not path.exists()


@pytest.mark.parametrize(
    "content", ["{kaputt", '{"a": 1}'] + [c for c, _ in INVALID_TASK_FILES]
)
def test_mark_undone_on_invalid_file_raises_without_writing(tmp_path, content):
    path = tmp_path / "todo.json"
    path.write_text(content, encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(ValueError):  # JSONDecodeError ist eine ValueError-Unterklasse
        _storage.mark_undone(path, 1)
    assert path.read_bytes() == before


# --- Nachtrag 3: delete ---


def _write(path, tasks):
    path.write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


THREE_TASKS = [
    {"text": "Einkaufen", "done": False},
    {"text": "Putzen", "done": False},
    {"text": "Kochen", "done": False},
]


def test_delete_task_middle_returns_task_and_shifts(tmp_path):  # (1)
    path = tmp_path / "todo.json"
    _write(path, THREE_TASKS)
    assert _storage.delete_task(path, 2) == {"text": "Putzen", "done": False}
    assert load_tasks(path) == [THREE_TASKS[0], THREE_TASKS[2]]
    content = path.read_text(encoding="utf-8")
    assert content == json.dumps(load_tasks(path), indent=2, ensure_ascii=False) + "\n"


@pytest.mark.parametrize(
    "number,expected_rest",
    [(1, [THREE_TASKS[1], THREE_TASKS[2]]), (3, [THREE_TASKS[0], THREE_TASKS[1]])],
)
def test_delete_task_first_and_last_keep_order(tmp_path, number, expected_rest):  # (2)
    path = tmp_path / "todo.json"
    _write(path, THREE_TASKS)
    assert _storage.delete_task(path, number) == THREE_TASKS[number - 1]
    assert load_tasks(path) == expected_rest


def test_delete_task_only_task_leaves_empty_list_file(tmp_path):  # (3)
    path = tmp_path / "todo.json"
    add_task(path, "Einkaufen")
    assert _storage.delete_task(path, 1) == {"text": "Einkaufen", "done": False}
    assert path.exists()
    assert path.read_text(encoding="utf-8") == "[]\n"
    assert load_tasks(path) == []


def test_delete_task_done_task_with_extra_keys(tmp_path):  # (4)
    path = tmp_path / "todo.json"
    tasks = [
        {"text": "Einkaufen", "done": True, "prio": 3, "tags": ["a"]},
        {"text": "Putzen", "done": False},
    ]
    _write(path, tasks)
    assert _storage.delete_task(path, 1) == {
        "text": "Einkaufen", "done": True, "prio": 3, "tags": ["a"],
    }
    assert load_tasks(path) == [{"text": "Putzen", "done": False}]


@pytest.mark.parametrize("number", [0, -1, 4])
def test_delete_task_invalid_number_raises_without_writing(tmp_path, number):  # (5)
    path = tmp_path / "todo.json"
    _write(path, THREE_TASKS)
    before = path.read_bytes()
    with pytest.raises(IndexError) as excinfo:
        _storage.delete_task(path, number)
    assert str(excinfo.value) == f"Aufgabe {number} existiert nicht."
    assert path.read_bytes() == before


@pytest.mark.parametrize("number", [1, 0, -1])
def test_delete_task_missing_file_raises_without_creating(tmp_path, number):  # (6)
    path = tmp_path / "todo.json"
    with pytest.raises(IndexError) as excinfo:
        _storage.delete_task(path, number)
    assert str(excinfo.value) == f"Aufgabe {number} existiert nicht."
    assert not path.exists()


@pytest.mark.parametrize(
    "content", ["{kaputt", '{"a": 1}'] + [c for c, _ in INVALID_TASK_FILES]
)
@pytest.mark.parametrize("number", [1, 99])
def test_delete_task_on_invalid_file_raises_without_writing(tmp_path, content, number):  # (7)
    path = tmp_path / "todo.json"
    path.write_text(content, encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(ValueError):
        _storage.delete_task(path, number)
    assert path.read_bytes() == before


def test_delete_task_directory_raises_os_error(tmp_path):
    with pytest.raises(OSError):
        _storage.delete_task(tmp_path, 1)
