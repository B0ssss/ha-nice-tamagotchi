"""Read the bundled balance and merge a partial local override at entry setup."""

from math import isfinite
from pathlib import Path
from types import SimpleNamespace

import yaml


def _number(value, key):
    if type(value) not in (int, float) or not isfinite(value) or value < 0:
        raise ValueError(f"{key}: expected a finite, non-negative number")
    return value


def _merge(default, value, key):
    if isinstance(default, dict):
        if not isinstance(value, dict) or value.keys() - default.keys():
            raise ValueError(f"{key}: invalid section or unknown setting")
        return SimpleNamespace(**{
            name: _merge(item, value.get(name, item), f"{key}.{name}")
            for name, item in default.items()
        })
    if isinstance(default, list):
        if not isinstance(value, list) or not value:
            raise ValueError(f"{key}: expected a non-empty list")
        return tuple(_merge(default[0], item, key) for item in value)
    return _number(value, key)


def load_rules(override=None):
    """Raise a useful setup error instead of applying a partially invalid file."""
    defaults = yaml.safe_load(Path(__file__).with_name("game_rules.yaml").read_text("utf-8"))
    values = {}
    if override is not None and override.exists():
        values = yaml.safe_load(override.read_text("utf-8"))
        if values is None:
            values = {}
    rules = _merge(defaults, values, "rules")
    for bounds in (*vars(rules.stage_hours).values(), rules.digestion.illness_delay_hours):
        if len(bounds) != 2 or not 0 < bounds[0] <= bounds[1]:
            raise ValueError("Time ranges require two positive, ascending bounds")
    for bands in (rules.awake.discipline_bands, rules.digestion.packing_chances):
        if any(len(pair) != 2 for pair in bands) or bands[-1][0] != 0 or any(
            high[0] <= low[0] for high, low in zip(bands, bands[1:])
        ):
            raise ValueError("Threshold tables must descend to zero")
    if any(chance > 1 for _, chance in rules.digestion.packing_chances):
        raise ValueError("Packing probabilities must be between zero and one")
    if not 0 < rules.rope.min_interval_seconds <= rules.rope.initial_interval_seconds:
        raise ValueError("Invalid rope interval bounds")
    if rules.rope.interval_reduction_percent >= 100:
        raise ValueError("Rope interval reduction must be below 100 percent")
    if type(rules.learn.sickness_lessons) is not int or rules.learn.sickness_lessons < 2:
        raise ValueError("At least two lessons are required for sickness")
    if min(rules.sleep.rest_hours, rules.play.duration_minutes, rules.learn.window_minutes,
           rules.learn.duration_seconds, rules.stats.maximum) <= 0:
        raise ValueError("Durations and the maximum stat must be positive")
    if rules.sleep.bonus_sleep_hours < rules.sleep.rest_hours:
        raise ValueError("Bonus sleep duration must cover the minimum rest")
    if any(getattr(rules.stats, "initial_" + name) > rules.stats.maximum
           for name in ("energy", "discipline", "life", "hunger", "happiness")):
        raise ValueError("Starting stats must fit the configured maximum")
    return rules
