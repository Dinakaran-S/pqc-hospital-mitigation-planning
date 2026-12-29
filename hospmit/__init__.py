"""hospmit: action-aware post-quantum mitigation planning benchmark.

Importing the package registers the built-in actions and planners.
Extend it with `register_action(...)` and `@register_planner("name")`.
"""

__version__ = "0.4.0"

from .registry import (  # noqa: F401
    ACTION_REGISTRY, PLANNER_REGISTRY, register_action, register_planner,
)
from . import model, planners  # noqa: F401  (register built-ins)
from .model import (  # noqa: F401
    Action, Asset, Scenario, VendorPolicy, make_problem,
)
from .inventory import GENERATOR_VERSION, generate_inventory  # noqa: F401
