from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "red_skills/songrong-parent-child-communication/scripts/generate_solution.py"


def load_solution_module():
    spec = spec_from_file_location("songrong_solution", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {MODULE_PATH}")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
