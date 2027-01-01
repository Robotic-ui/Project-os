"""Central configuration constants for WAR OPERATIONS PLAN (WOP)."""

# Map / window
MAP_W = 160
MAP_H = 48
TILE_SIZE = 12
WINDOW_W = MAP_W * TILE_SIZE
HUD_H = 150
WINDOW_H = MAP_H * TILE_SIZE + HUD_H

# Palette (CRT green/amber)
BLACK = (0, 0, 0)
NATION_COLORS = {
    "AZURE": (0, 229, 190),     # cyan-green
    "CRIMSON": (255, 60, 60),   # red
    "AMBER": (255, 176, 0),     # amber/yellow
    "VERDANT": (60, 220, 90),   # green
}
GREEN = (51, 255, 102)
AMBER = (255, 176, 0)
RED = (255, 51, 51)
DIM_GREEN = (20, 120, 40)
WHITE = (220, 255, 230)

# Nations
NATIONS = ["AZURE", "CRIMSON", "AMBER", "VERDANT"]

# Points / costs
START_POINTS = 100
UNIT_COSTS = {
    "silo": 20,
    "sub": 15,
    "bomber": 25,
    "aa": 10,
    "radar": 8,
    "midcourse": 12,
}
TECH_COSTS = {1: 10, 2: 15, 3: 20}

# Timers (simulated seconds)
BUILDUP_SECONDS = 300
ATTACK_MAX_SECONDS = 600
DEFCON_START = 5
DEFCON_END = 2

# Warhead yields (index 0=tactical, 1=strategic, 2=mega)
YIELDS = [
    {"name": "tactical", "blast": 3, "flight": 8, "pop_loss": 0.40},
    {"name": "strategic", "blast": 5, "flight": 12, "pop_loss": 0.60},
    {"name": "mega", "blast": 8, "flight": 18, "pop_loss": 0.85},
]

# Interception probabilities
MIDCOURSE_INTERCEPT = 0.45
AA_HIT = 0.60
RADAR_RANGE = 90
MIDCOURSE_RANGE = 60
AA_RANGE = 40

# AI
AI_DIFFICULTIES = {
    "easy": {"points": 70, "reaction": 0.5},
    "normal": {"points": 100, "reaction": 0.75},
    "hard": {"points": 130, "reaction": 0.9},
}
