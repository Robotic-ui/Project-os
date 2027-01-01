"""Ensure the WOP package is importable when pytest runs from the repo root
(`python -m pytest Games/WOP/tests`). The sim core lives in Games/WOP/warops."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))