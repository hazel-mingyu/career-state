from pathlib import Path
from tools.load_state import load_state
from views.decline_patterns import build_decline_pattern_view
def get_decline_patterns(state_dir: str | Path) -> dict: return build_decline_pattern_view(load_state(state_dir))
