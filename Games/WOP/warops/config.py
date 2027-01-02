"""Central configuration constants for WAR OPERATIONS PLAN (WOP)."""

from .world import WORLD_W, WORLD_H, HUD_H, WINDOW_W, WINDOW_H

# Map / window geometry — imported from world.py (never redefine)

# Palette (CRT green/amber)
BLACK = (0, 0, 0)
GREEN = (51, 255, 102)
AMBER = (255, 176, 0)
RED = (255, 51, 51)
DIM_GREEN = (20, 120, 40)
WHITE = (220, 255, 230)

# Nations (v2 real countries)
NATIONS = ["USA", "RUSSIA", "CHINA", "UK"]
NATION_COLORS = {
    "USA": (80, 160, 255),
    "RUSSIA": (255, 60, 60),
    "CHINA": (255, 176, 0),
    "UK": (60, 220, 90),
}

# Points / costs
START_POINTS = 100
UNIT_COSTS = {
    "silo": 20,
    "silo_field": 32,
    "tel": 26,
    "sub": 15,
    "bomber": 25,
    "cruiser": 12,
    "carrier": 18,
    "fighter": 14,
    "aa": 10,
    "radar": 8,
    "midcourse": 12,
    "abm": 16,
}
TECH_COSTS = {1: 10, 2: 15, 3: 20}

# Timers (simulated seconds)
BUILDUP_SECONDS = 300
ATTACK_MAX_SECONDS = 600
DEFCON_START = 5
DEFCON_END = 2

# Warhead yields (index 0=tactical, 1=strategic, 2=mega)
YIELDS = [
    {"name": "tactical", "blast": 150, "flight": 10, "pop_loss": 0.40},
    {"name": "strategic", "blast": 300, "flight": 14, "pop_loss": 0.60},
    {"name": "mega", "blast": 450, "flight": 18, "pop_loss": 0.85},
]

# Interception probabilities
MIDCOURSE_INTERCEPT = 0.45
AA_HIT = 0.60
ABM_INTERCEPT = 0.55
ASW_HIT = 0.35
FIGHTER_HIT = 0.50

# Ranges (world units)
RADAR_RANGE = 260
MIDCOURSE_RANGE = 200
AA_RANGE = 120
ABM_RANGE = 90
ASW_RANGE = 100
FIGHTER_RANGE = 160

# Movement (world units/sec)
MOVE_SPEED = {
    "tel": 6,
    "sub": 5,
    "cruiser": 7,
    "carrier": 6,
    "bomber": 14,
    "fighter": 18,
}

# Unit combat
UNIT_COOLDOWN = 3.0
CARRIER_REPLENISH = 45.0
CARRIER_FIGHTER_CAP = 2

# Death counters
DEATH_TTL = 30.0

# AI
AI_DIFFICULTIES = {
    "easy": {"points": 70, "reaction": 0.5},
    "normal": {"points": 100, "reaction": 0.75},
    "hard": {"points": 130, "reaction": 0.9},
}
