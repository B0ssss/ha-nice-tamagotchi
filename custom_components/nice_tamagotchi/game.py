"""Virtual pet rules, independent of Home Assistant."""

from dataclasses import dataclass, field
from random import choice, uniform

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


LABELS = dict(hunger="Hunger", happiness="Glück", life="Leben",
              discipline="Disziplin", weight="Gewicht")
ACTION_NAMES = dict(feed="Gefüttert", snack="Snack", play="Gespielt", clean="Kot entfernt",
                    medicine="Medizin", learn="Gelernt", light="Licht gewechselt")
HUNGER_RATE = (0, 2, 1.5, 1.5, 1, 1, 0)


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

    history: list = field(default_factory=list)
    lessons: list = field(default_factory=list)
    ill: bool = False
    dirty_due: float | None = None
    forgetting_left: float = 10 * HOUR

    def snapshot(self):
        return {key: getattr(self, key) for key in LABELS}

    def record(self, name, before=None):
        changes = {LABELS[key]: getattr(self, key) - value
                   for key, value in (before or {}).items() if getattr(self, key) != value}
        if name == "Zeit" and not changes:
            return
        history = self.history
        if name == "Zeit" and history and history[-1]["event"] == name:
            previous = history[-1]
            if previous["at"] // HOUR == self.updated_at // HOUR:
                for key, delta in previous["changes"].items():
                    changes[key] = changes.get(key, 0) + delta
                history = history[:-1]
        self.history = [*history[-9:], {"at": self.updated_at, "event": name, "changes": changes}]

    @classmethod
    def hatch_egg(cls, now):
        """Start a new life cycle."""
        pet = cls(now, 0, stage_deadline(0, now))
        pet.record("Neues Ei")
        return pet

    @property
    def active(self):
        """Whether the stage supports awake care."""
        return 0 < self.stage < len(STAGES) - 1 and not self.sleeping

    @property
    def sick(self):
        """Whether the pet can receive medicine."""
        return 0 < self.stage < len(STAGES) - 1 and (self.life <= 4 or self.ill)

    @property
    def available_actions(self):
        """List buttons that can be used in the current state."""
        if self.stage == 0:
            return []
        if self.stage == len(STAGES) - 1:
            return ["new_egg"]
        if self.sleeping:
            return ["light"]
        actions = ["feed", "snack", "play", "light"]
        if self.happiness >= 3 and self.weight < 10 and self.discipline < 10:
            actions.append("learn")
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
            before = self.snapshot()
            self.stage += 1
            if self.stage == len(STAGES) - 1:
                self.deadline = None
                self.sleeping = False
                self.dirty = False
                self.digestion_left = None
                self.life = 0
                self.dirty_due = None
            else:
                self.deadline = stage_deadline(self.stage, boundary)
            self.record(("Ei", "Baby", "Kind", "Teenager", "Erwachsen", "Opa", "Lebenszyklus beendet")[self.stage], before)
        self._decay(now)

    def _decay(self, until):
        if self.dirty and self.dirty_due is None and not self.ill:
            # Older saves did not store the time when droppings appeared.
            self.dirty_due = self.updated_at + uniform(5, 6) * HOUR
        while self.updated_at < until:
            end = until
            if self.dirty_due is not None:
                end = min(end, self.dirty_due)
            if self.active:
                end = min(end, (self.updated_at // HOUR + 1) * HOUR)
                if self.discipline:
                    end = min(end, self.updated_at + self.forgetting_left)
                if self.digestion_left is not None:
                    end = min(end, self.updated_at + self.digestion_left)
            elapsed = end - self.updated_at
            self.updated_at = end
            if self.active:
                before = self.snapshot()
                hours = elapsed / HOUR
                self.hunger = stat(self.hunger - HUNGER_RATE[self.stage] * hours)
                self.happiness = stat(self.happiness - 0.5 * hours)
                self.life = stat(self.life - hours)
                if self.discipline:
                    self.forgetting_left -= elapsed
                    if self.forgetting_left < 0.000001:
                        self.discipline -= 1
                        self.forgetting_left = 10 * HOUR
                self.record("Zeit", before)
                if self.digestion_left is not None:
                    self.digestion_left -= elapsed
                    if self.digestion_left < 0.000001:
                        self.dirty = True
                        self.digestion_left = None
                        self.dirty_due = end + uniform(5, 6) * HOUR
                        self.record("Kot abgesetzt")
            if self.dirty_due is not None and end >= self.dirty_due:
                self.ill = True
                self.dirty_due = None
                self.record("Krank durch Kot")

    def care(self, action):
        """Apply one available action."""
        if action not in self.available_actions:
            raise ValueError(f"Unavailable care action: {action}")
        before = self.snapshot()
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
                self.dirty_due = None
            case "medicine":
                self.life = stat(self.life + 2)
                self.ill = False
                if self.dirty and self.dirty_due is None:
                    self.dirty_due = self.updated_at + uniform(5, 6) * HOUR
            case "learn":
                self.discipline = stat(self.discipline + 1)
                self.happiness = stat(self.happiness - choice((1, 2)))
                self.lessons = [t for t in self.lessons if t > self.updated_at - HOUR] + [self.updated_at]
                if len(self.lessons) >= 3:
                    self.ill = True
                    self.lessons = []
                    self.record("Krank durch zu viel Lernen")
            case "light":
                self.sleeping = not self.sleeping
        self.record(ACTION_NAMES[action], before)
