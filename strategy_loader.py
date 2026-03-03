import importlib, importlib.util, inspect, logging, os
from pathlib import Path
from typing import List
from base_strategy import BaseStrategy

logger = logging.getLogger(__name__)
STRATEGIES_DIR = Path(__file__).parent / "strategies"
SKIP_FILES = {"__init__.py", "TEMPLATE.py"}

def discover_strategies() -> List[BaseStrategy]:
    strategies = []
    if not STRATEGIES_DIR.exists(): return strategies
    for filepath in sorted(STRATEGIES_DIR.glob("*.py")):
        if filepath.name in SKIP_FILES or filepath.name.startswith("_"): continue
        try:
            spec = importlib.util.spec_from_file_location(f"strategies.{filepath.stem}", filepath)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, BaseStrategy) and obj is not BaseStrategy:
                    instance = obj()
                    strategies.append(instance)
                    logger.info(f"✅ Loaded: {instance.name} v{instance.version} from {filepath.name}")
        except Exception as e:
            logger.error(f"❌ Failed to load {filepath.name}: {e}", exc_info=True)
    logger.info(f"Loaded {len(strategies)} strategies total")
    return strategies
