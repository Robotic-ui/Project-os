"""Tests for the STANDBY menu model (pygame-free)."""

from warops.menu import MenuModel


def test_menu_starts_on_enter_with_defaults():
    m = MenuModel()
    m.handle_key("enter")
    assert m.started
    assert m.nation == "USA"
    assert m.difficulty == "normal"


def test_nation_selection_advances_stage():
    m = MenuModel()
    m.handle_key("3")
    assert m.nation == "CHINA"
    assert m.stage == 1


def test_difficulty_selection_via_number():
    m = MenuModel()
    m.handle_key("2")  # RUSSIA, stage -> 1
    m.handle_key("3")
    assert m.difficulty == "hard"


def test_difficulty_selection_via_fkeys():
    m = MenuModel()
    m.handle_key("1")
    m.handle_key("f2")
    assert m.difficulty == "normal"


def test_start_via_space():
    m = MenuModel()
    m.handle_key("space")
    assert m.started


def test_quit_via_q():
    m = MenuModel()
    m.handle_key("q")
    assert m.quit


def test_left_returns_to_nation_stage():
    m = MenuModel()
    m.handle_key("4")  # UK
    m.handle_key("left")
    assert m.stage == 0
    assert m.nation == "UK"


def test_right_advances_stage():
    m = MenuModel()
    m.handle_key("right")
    assert m.stage == 1
