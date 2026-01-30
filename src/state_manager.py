from states import *
from threading import Lock

class StateManager:
    state: GameState = GameState()
    history: list = []
    max_history = 1000  # Keep last 1000 states for replay

global_state_manager = StateManager()
global_state_mutex = Lock()