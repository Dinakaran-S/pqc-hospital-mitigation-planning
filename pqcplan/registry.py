"""Plug-in registries for mitigation actions and planners.

Add an action in one call:

    from pqcplan import Action, register_action
    register_action(Action("segment", 0.12, 0.4, 1.0, ("kex",), False))

Add a planner in a few lines (a planner maps a Problem and a budget to a Plan):

    from pqcplan import register_planner
    from pqcplan.planners import make_plan, defer_choices

    @register_planner("my_planner")
    def my_planner(problem, budget, rng):
        picks = defer_choices(problem.options)
        ...
        return make_plan("my_planner", picks)
"""

ACTION_REGISTRY = {}    # name -> Action, insertion ordered, "defer" first
PLANNER_REGISTRY = {}   # name -> callable(problem, budget, rng) -> Plan


def register_action(action, replace=False):
    if action.name in ACTION_REGISTRY and not replace:
        raise ValueError(f"Action already registered: {action.name}")
    ACTION_REGISTRY[action.name] = action
    return action


def register_planner(name, replace=False):
    def decorator(func):
        if name in PLANNER_REGISTRY and not replace:
            raise ValueError(f"Planner already registered: {name}")
        PLANNER_REGISTRY[name] = func
        return func
    return decorator


def default_actions():
    return tuple(ACTION_REGISTRY.values())
