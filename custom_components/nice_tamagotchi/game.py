"""Virtual pet rules, independent of Home Assistant."""

from datetime import UTC, datetime
from dataclasses import dataclass, field
from math import ceil
from random import choice, random, uniform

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


LABELS = dict(hunger="Hunger", happiness="Glücklich", life="Leben",
              discipline="Disziplin", weight="Gewicht", energy="Energie")
ACTION_NAMES = dict(feed="Gefüttert", snack="Snack", play="Gespielt", clean="Aufgeräumt",
                    medicine="Medizin", learn="Gelernt", light="Licht gewechselt",
                    rope="Seilspringen begonnen", jump="Seilsprung")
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
    discipline: float = 0
    weight: float = 1
    sleeping: bool = False
    dirty: bool = False
    digestion_left: float | None = None

    history: list = field(default_factory=list)
    lessons: list = field(default_factory=list)
    ill: bool = False
    dirty_due: float | None = None
    forgetting_left: float = 10 * HOUR

    energy: float = 10
    light_on: bool = True
    rested_at: float | None = None
    last_sleep_heal: float | None = None
    bag: bool = False
    packing_left: float | None = None
    last_play_day: str = ""
    trick_at: float | None = None

    playing_until: float | None = None
    game_id: str | None = None
    play_gain: float = 0  # Zero for existing sessions already rewarded on 0.11.
    play_weight: float = 0
    rope_target: float | None = None
    hourly_changes: dict = field(default_factory=dict)
    rope_changes: dict = field(default_factory=dict)
    rope_score: int = 0
    rope_best: int = 0
    learned_at: float | None = None
    reward_since: float | None = None
    last_care_at: float | None = None

    @property
    def exhaustion_minutes(self):
        """Remaining mandatory rest after energy reached zero."""
        if self.sleeping and self.energy == 0 and self.rested_at is not None:
            return max(0, ceil((self.rested_at - self.updated_at) / 60))
        return 0

    def greeting(self, local_now, local_last_care):
        if not self.active:
            return ""
        if 5 <= local_now.hour < 10:
            if (local_last_care is None or local_last_care.date() != local_now.date()
                    or local_last_care.hour < 5):
                return "Moin"
        if local_now.hour >= 21:
            return "gn8"
        return ""

    def __post_init__(self):
        if any("Glück" in item["changes"] for item in self.history):
            self.history = [
                {**item, "changes": {("Glücklich" if k == "Glück" else k): v
                                     for k, v in item["changes"].items()}}
                for item in self.history
            ]
        if self.playing_until is not None and self.reward_since is None:
            # A 0.12 save already received rewards through its snapshot time.
            self.reward_since = self.updated_at
        if self.sleeping and self.rested_at is None:
            # Previously only switching the light off could initiate sleep.
            self.light_on = False
            self.rested_at = self.updated_at + 2 * HOUR

    def sleep(self):
        if not self.sleeping:
            self.stop_playing()
            self.sleeping = True
            self.rested_at = self.updated_at + 2 * HOUR
            self.record("Eingeschlafen")

    def finish_rest(self):
        if self.sleeping and self.updated_at >= self.rested_at:
            before = self.snapshot()
            self.energy = 10
            if self.light_on:
                # Hunger stays constant during sleep. rested_at is two hours after bedtime.
                long_sleep = self.updated_at >= self.rested_at + 4 * HOUR
                bonus_ready = self.last_sleep_heal is None or self.updated_at >= self.last_sleep_heal + DAY
                if long_sleep and bonus_ready and self.hunger >= 5 and not self.sick and self.life < 10:
                    self.life = stat(self.life + 1)
                    self.last_sleep_heal = self.updated_at
                self.sleeping = False
                self.rested_at = None
                self.record("Aufgewacht", before)
            elif before["energy"] != 10:
                self.record("Ausgeschlafen", before)

    def stop_rope(self):
        if self.rope_target is not None:
            unit = "Sprung" if self.rope_score == 1 else "Sprünge"
            self.record_changes(f"Seilspringen beendet ({self.rope_score} {unit})", self.rope_changes)
            self.rope_changes = {}
            self.rope_target = None

    def stop_playing(self):
        self.stop_rope()
        if self.playing_until is not None:
            hours = max(0, min(self.updated_at, self.playing_until) - self.reward_since) / HOUR
            before = self.snapshot()
            if self.play_gain:
                self.happiness = stat(self.happiness + 2 * self.play_gain * hours)
                self.weight = max(0, self.weight - self.play_weight * .1 * hours)
                # The extra energy cost was already deducted during play.
                before["energy"] += hours
            self.record("hat am Computer gespielt.", before)
        self.reward_since = None
        self.play_gain = 0
        self.playing_until = None
        self.game_id = None

    def illness(self, reason):
        self.stop_playing()
        before = self.snapshot()
        if not self.ill:
            self.life = stat(self.life - 3)
            self.energy = min(self.energy, 2)
        self.ill = True
        self.record(reason, before)

    def snapshot(self):
        return {key: getattr(self, key) for key in LABELS}

    def record(self, name, before=None):
        self.record_changes(name, self.stat_changes(before or {}))

    def stat_changes(self, before):
        return {key: getattr(self, key) - old for key, old in before.items()
                if getattr(self, key) != old}

    def record_changes(self, name, changes):
        entry = {"at": self.updated_at, "event": name,
                 "changes": {LABELS[key]: delta for key, delta in changes.items()},
                 "totals": {LABELS[key]: getattr(self, key) for key in changes}}
        self.history = [*self.history[-9:], entry]

    @staticmethod
    def accumulate(previous, changes):
        # Runtime snapshots are shallow copies. Keep pending deltas copy-on-write.
        result = previous.copy()
        for key, delta in changes.items():
            result[key] = result.get(key, 0) + delta
        return result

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
    def lesson_warning(self):
        return sum(t > self.updated_at - HOUR for t in self.lessons) >= 2

    @property
    def learning(self):
        return self.learned_at is not None and self.updated_at < self.learned_at + 5

    @property
    def available_actions(self):
        """List buttons that can be used in the current state."""
        if self.stage == 0 or self.learning:
            return []
        if self.stage == len(STAGES) - 1:
            return ["clean", "new_egg"]
        if self.sleeping:
            return ["light", "clean"] if self.dirty or self.bag else ["light"]
        actions = ["light"]
        if self.hunger < 8:
            actions.append("feed")
        if self.hunger < 9:
            actions.append("snack")
        ready = self.playing_until is None and self.rope_target is None
        if ready and self.energy > 0 and self.happiness < 9 and not self.sick:
            actions.extend(("play", "rope"))
        if self.rope_target is not None:
            actions.append("jump")
        if ready and self.energy >= 1 and self.happiness >= 3 and self.weight < 10 and self.discipline < 10:
            actions.append("learn")
        if self.dirty or self.bag:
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
            if self.stage == len(STAGES) - 2:
                self.stop_playing()
            before = self.snapshot()
            self.stage += 1
            if self.stage == len(STAGES) - 1:
                self.deadline = None
                self.sleeping = False
                self.dirty = False
                self.digestion_left = None
                self.bag = False
                self.packing_left = None
                self.rested_at = None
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
            hour_end = (self.updated_at // HOUR + 1) * HOUR
            end = min(until, hour_end) if self.active or self.hourly_changes else until
            if self.rope_target is not None:
                end = min(end, self.rope_target + 0.35)
            if self.playing_until is not None:
                end = min(end, self.playing_until)
            if self.dirty_due is not None:
                end = min(end, self.dirty_due)
            if self.sleeping and self.rested_at > self.updated_at:
                end = min(end, self.rested_at)
            if self.active:
                energy_rate = 1.5 if self.play_gain else 0.5
                end = min(end, self.updated_at + self.energy / energy_rate * HOUR)
                if self.life > 4 and not self.ill:
                    hours_to_sickness = self.hunger / HUNGER_RATE[self.stage] + (self.life - 4) * 2
                    end = min(end, self.updated_at + hours_to_sickness * HOUR)
                if self.packing_left is not None:
                    end = min(end, self.updated_at + self.packing_left)
                if self.digestion_left is not None:
                    end = min(end, self.updated_at + self.digestion_left)
            elapsed = end - self.updated_at
            self.updated_at = end
            if self.active:
                before = self.snapshot()
                hours = elapsed / HOUR
                hungry_hours = max(0, hours - self.hunger / HUNGER_RATE[self.stage])
                self.energy = stat(self.energy - energy_rate * hours)
                self.hunger = stat(self.hunger - HUNGER_RATE[self.stage] * hours)
                self.happiness = stat(self.happiness - (0.3 + (0.2 if self.dirty else 0)) * hours)
                self.life = stat(self.life - 0.5 * hungry_hours)
                if before["life"] > 4 and self.life <= 4.000000001 and not self.ill:
                    self.life = 4
                    self.energy = min(self.energy, 2)
                remaining = hours
                for lower, rate in ((8, .15), (6, .1), (3, .05), (0, .025)):
                    if self.discipline > lower:
                        loss = min(self.discipline - lower, remaining * rate)
                        self.discipline -= loss
                        remaining = max(0, remaining - loss / rate)
                deltas = self.stat_changes(before)
                if self.play_gain:
                    # The computer summary accounts for the additional energy cost.
                    deltas["energy"] = deltas.get("energy", 0) + hours
                self.hourly_changes = self.accumulate(self.hourly_changes, deltas)
                if self.packing_left is not None:
                    self.packing_left -= elapsed
                    if self.packing_left < 0.000001:
                        self.packing_left = None
                        self.dirty_due = None
                        self.dirty = False
                        self.bag = True
                        self.record("Kot selbst eingepackt")
                if self.digestion_left is not None:
                    self.digestion_left -= elapsed
                    if self.digestion_left < 0.000001:
                        self.dirty = True
                        self.digestion_left = None
                        self.dirty_due = end + uniform(5, 6) * HOUR
                        chance = 0.5 if self.discipline >= 8 else 0.25 if self.discipline >= 5 else 0
                        if chance and random() < chance:
                            self.packing_left = HOUR
                        self.record("Kot abgesetzt")
                if self.energy < 0.000001:
                    self.energy = 0
                    self.sleep()
            if self.dirty_due is not None and end >= self.dirty_due:
                self.illness("Krank durch Kot")
                self.dirty_due = None
            if self.playing_until is not None and (end >= self.playing_until or self.sick):
                self.stop_playing()
            if self.rope_target is not None and (end >= self.rope_target + .35 or self.sick):
                self.stop_rope()
            self.finish_rest()
            if end == hour_end and self.hourly_changes:
                self.record_changes("Zeit", self.hourly_changes)
                self.hourly_changes = {}

    def care(self, action, local_day=None, game_id=None):
        """Apply one available action."""
        if action not in self.available_actions:
            raise ValueError(f"Unavailable care action: {action}")
        self.last_care_at = self.updated_at
        before = self.snapshot()
        event = ACTION_NAMES[action]
        was_sick = self.sick
        if action in ("feed", "snack"):
            self.weight = round(self.weight + (0.1 if action == "feed" else 0.3), 10)
            if not (self.dirty or self.bag) and self.digestion_left is None:
                self.digestion_left = 2 * HOUR
        match action:
            case "feed":
                self.hunger = stat(self.hunger + 2)
            case "snack":
                self.hunger = stat(self.hunger + 1)
                self.happiness = stat(self.happiness + 2)
            case "play":
                self.playing_until = self.updated_at + HOUR / 2
                self.game_id = game_id
                day = local_day or datetime.fromtimestamp(self.updated_at, UTC).date().isoformat()
                trick = self.discipline >= 6 and self.last_play_day != day
                self.last_play_day = day
                if trick:
                    self.trick_at = self.updated_at
                event = "fängt an, am Computer zu spielen."
                self.reward_since = self.updated_at
                self.play_gain = 3 if trick else 2
                self.play_weight = self.weight
            case "rope":
                self.rope_changes = {}
                self.rope_score = 0
                self.rope_target = self.updated_at + 2
            case "jump":
                if abs(self.updated_at - self.rope_target) > .35:
                    self.stop_rope()
                    return
                self.rope_score += 1
                self.rope_best = max(self.rope_best, self.rope_score)
                if self.rope_score <= 50:
                    self.happiness = stat(self.happiness + .02)
                self.energy = stat(self.energy - .02)
                self.weight = max(0, self.weight - .005)
                self.rope_target = self.updated_at + max(.85, 2 * .97 ** self.rope_score)
            case "clean":
                event = "Papiertüte entsorgt" if self.bag else "Haufen entfernt"
                self.bag = False
                self.packing_left = None
                self.dirty = False
                self.dirty_due = None
            case "medicine":
                self.life = stat(self.life + (3 if self.discipline >= 8 else 2))
                self.ill = False
                if self.dirty and self.dirty_due is None:
                    self.dirty_due = self.updated_at + uniform(5, 6) * HOUR
            case "learn":
                self.learned_at = self.updated_at
                self.discipline = stat(self.discipline + 1)
                self.happiness = stat(self.happiness - choice((1, 2)))
                self.lessons = [t for t in self.lessons if t > self.updated_at - HOUR] + [self.updated_at]
                if len(self.lessons) >= 3:
                    self.lessons = []
                    self.illness("Krank durch zu viel Lernen")
                    before["life"] = self.life
                    before["energy"] = self.energy
            case "light":
                self.light_on = not self.light_on
                if self.light_on:
                    self.finish_rest()
                else:
                    self.sleep()
                return
        if action == "learn":
            self.energy = stat(self.energy - 0.5)
        if not was_sick and self.sick:
            self.energy = min(self.energy, 2)
        if action == "jump":
            self.rope_changes = self.accumulate(self.rope_changes, self.stat_changes(before))
        elif action != "rope":
            self.record(event, before)
        if self.energy == 0:
            self.sleep()
