"""STANDBY menu model (pygame-free): nation + difficulty selection."""

from .config import NATIONS

DIFFICULTIES = ["easy", "normal", "hard"]


class MenuModel:
    """Two-stage selection: nation (stage 0) -> difficulty (stage 1).

    Keys: '1'-'4' nation, '1'-'3'/'f1'-'f3' difficulty,
    'enter'/'space' start, 'q' quit, 'left'/'right' stage nav.
    """

    def __init__(self, nations=None, difficulties=None):
        self.nations = list(nations or NATIONS)
        self.difficulties = list(difficulties or DIFFICULTIES)
        self.nation_index = 0
        self.difficulty_index = 1  # normal default
        self.stage = 0
        self.started = False
        self.quit = False

    @property
    def nation(self):
        return self.nations[self.nation_index]

    @property
    def difficulty(self):
        return self.difficulties[self.difficulty_index]

    def handle_key(self, key):
        """Normalize pygame key to a string; returns True if started/quit."""
        key = (key or "").lower()
        if key == "q":
            self.quit = True
            return True
        if key in ("enter", "space"):
            self.started = True
            return True
        if self.stage == 0:
            if key in ("1", "2", "3", "4"):
                n = int(key) - 1
                if n < len(self.nations):
                    self.nation_index = n
                    self.stage = 1
            elif key == "right":
                self.stage = 1
        else:
            if key in ("1", "2", "3"):
                n = int(key) - 1
                if n < len(self.difficulties):
                    self.difficulty_index = n
            elif key.startswith("f") and key[1:].isdigit():
                n = int(key[1:]) - 1
                if n < len(self.difficulties):
                    self.difficulty_index = n
            elif key == "left":
                self.stage = 0
        return False

    def cursor_text(self):
        if self.stage == 0:
            return ">"
        return ">"
