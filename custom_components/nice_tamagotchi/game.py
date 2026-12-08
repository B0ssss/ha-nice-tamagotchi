"""Virtual pet rules, independent of Home Assistant."""

from dataclasses import dataclass
from random import uniform

HOUR = 3600
DAY = 24 * HOUR
STAGES = ("egg", "baby", "child", "teen", "adult", "senior", "ended")
DURATIONS = (
    (HOUR, HOUR / 2),
    (6 * HOUR, HOUR),
    (5 * DAY, DAY),
    (5 * DAY, DAY),
    (15 * DAY, 2 * DAY),
    (5 * DAY, DAY),
)
CARE_ACTIONS = (
    "feed", "snack", "play", "clean", "medicine", "learn", "light", "new_egg"
)


def stage_deadline(stage, start):
    """Sample a single deadline for the new stage."""
    average, deviation = DURATIONS[stage]
    return start + uniform(average - deviation, average + deviation)


def stat(value):
    """Keep a stat within its range."""
    return min(10, max(0, value))


@dataclass
class Pet:
    """Persisted snapshot of a pet."""

    updated_at: float
    stage: int
    deadline: float | None
    hunger: float = 10
    happiness: float = 10
    life: float = 10
    discipline: int = 0
    weight: float = 1
    sleeping: bool = False
    dirty: bool = False
    digestion_left: float | None = None

    @classmethod
    def hatch_egg(cls, now):
        """Start a new life cycle."""
        return cls(now, 0, stage_deadline(0, now))

    @property
    def active(self):
        """Whether the stage supports awake care."""
        return 0 < self.stage < len(STAGES) - 1 and not self.sleeping

    @property
    def sick(self):
        """Whether the pet can receive medicine."""
        return 0 < self.stage < len(STAGES) - 1 and self.life <= 4

    @property
    def available_actions(self):
        """List buttons that can be used in the current state."""
        if self.stage == 0:
            return []
        if self.stage == len(STAGES) - 1:
            return ["new_egg"]
        if self.sleeping:
            return ["light"]
        actions = ["feed", "snack", "play", "learn", "light"]
        if self.dirty:
            actions.append("clean")
        if self.sick:
            actions.append("medicine")
        return actions

    def advance(self, now):
        """Apply time since the snapshot and process all crossed stages."""
        if now <= self.updated_at:
            return
        while self.deadline is not None and self.deadline <= now:
            boundary = self.deadline
            self._decay(boundary)
            self.stage += 1
            if self.stage == len(STAGES) - 1:
                self.deadline = None
                self.sleeping = False
                self.dirty = False
                self.digestion_left = None
                self.life = 0
            else:
                self.deadline = stage_deadline(self.stage, boundary)
        self._decay(now)

    def _decay(self, until):
        elapsed = until - self.updated_at
        self.updated_at = until
        if not self.active:
            return
        hours = elapsed / HOUR
        self.hunger = stat(self.hunger - hours)
        self.happiness = stat(self.happiness - 0.5 * hours)
        self.life = stat(self.life - hours)
        if self.digestion_left is not None:
            self.digestion_left -= elapsed
            if self.digestion_left <= 0:
                self.dirty = True
                self.digestion_left = None

    def care(self, action):
        """Apply an action already checked against available_actions."""
        if action in ("feed", "snack"):
            self.weight += 1
            if not self.dirty and self.digestion_left is None:
                self.digestion_left = 2 * HOUR
        match action:
            case "feed":
                self.hunger = stat(self.hunger + 2)
            case "snack":
                self.hunger = stat(self.hunger + 1)
                self.happiness = stat(self.happiness + 2)
                self.life = stat(self.life - 1)
            case "play":
                self.happiness = stat(self.happiness + 2)
                self.weight *= 0.95
            case "clean":
                self.dirty = False
            case "medicine":
                self.life = stat(self.life + 2)
                self.discipline = stat(self.discipline + 1)
            case "learn":
                self.discipline = stat(self.discipline + 1)
            case "light":
                self.sleeping = not self.sleeping
