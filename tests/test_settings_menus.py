from contextlib import contextmanager

import pytest

from audiobook_maker import settings, terminal
from audiobook_maker.common import Settings
from audiobook_maker.terminal import GoBack, Key, Selection


def feed_keys(monkeypatch, keys):
    iterator = iter(keys)

    @contextmanager
    def keys_from_terminal():
        yield lambda: next(iterator)

    monkeypatch.setattr(terminal, "terminal_keys", keys_from_terminal)


def test_menu_prints_each_selected_item_once(monkeypatch, capsys):
    feed_keys(monkeypatch, [Key.UP, Key.DOWN, Key.DOWN, Key.ENTER])
    assert terminal.choose("Audio format", [("m4b", "M4B"), ("mp3", "MP3")]) == "mp3"
    assert capsys.readouterr().out.splitlines() == ["Audio format", "M4B", "MP3"]


def test_voice_search_keeps_query_position_and_recovers_when_there_are_no_matches(monkeypatch, capsys):
    choices = [("daniel", "Daniel"), ("sam", "Samantha"), ("serena", "Serena")]
    state = Selection("daniel")
    feed_keys(monkeypatch, ["s", Key.DOWN, Key.ESCAPE, Key.ENTER])
    with pytest.raises(GoBack):
        terminal.choose("Voices", choices, state=state, searchable=True)
    assert state.query == "s"
    assert terminal.choose("Voices", choices, state=state, searchable=True) == "serena"
    feed_keys(monkeypatch, ["xyz", Key.ENTER, Key.CLEAR, Key.ENTER])
    assert terminal.choose("Voices", choices, state=state, searchable=True) == "serena"
    assert "No matches" in capsys.readouterr().out


def test_run_original_action_accepts_saved_default(monkeypatch):
    feed_keys(monkeypatch, [Key.ENTER])
    assert settings.choose_run_original_action("archive") == "archive"


def test_book_original_action_can_apply_to_remaining_books(monkeypatch):
    feed_keys(monkeypatch, [Key.DOWN, Key.ENTER, Key.ESCAPE, Key.ENTER, Key.DOWN, Key.ENTER])
    assert settings.choose_book_original_action("Example") == ("archive", True)


def test_settings_returns_to_updated_selection_and_saves_once(monkeypatch, capsys, tmp_path):
    feed_keys(monkeypatch, [Key.DOWN, Key.ENTER, Key.ENTER, Key.DOWN, Key.ENTER,
                           Key.ESCAPE, Key.ESCAPE])
    path = tmp_path / "settings.json"
    settings.change_settings(Settings())
    assert settings.load_settings().verbosity == "detailed"
    output = capsys.readouterr().out
    assert "Amount of progress detail. Detailed" in output
    assert "Feedback and announcements" in output
    assert path.is_file()
