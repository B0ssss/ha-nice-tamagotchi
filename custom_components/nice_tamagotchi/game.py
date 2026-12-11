"""Virtual pet rules, independent of Home Assistant."""

from datetime import UTC, datetime
from dataclasses import dataclass, field
from math import ceil, inf
from types import SimpleNamespace
from typing import ClassVar
from random import choice, random, uniform

HOUR = 3600
DAY = 24 * HOUR
STAGES = ("egg", "baby", "child", "teen", "adult", "senior", "ended")
CARE_ACTIONS = (
    "feed", "snack", "play", "clean", "medicine", "learn", "light", "new_egg"
)


def stage_deadline(stage, start):
    """Sample a single deadline for the new stage."""
    low, high = getattr(Pet.rules.stage_hours, STAGES[stage])
    return start + uniform(low * HOUR, high * HOUR)


LABELS = dict(hunger="Hunger", happiness="Glücklich", life="Leben",
              discipline="Disziplin", weight="Gewicht", energy="Energie")
ACTION_NAMES = dict(feed="Gefüttert", snack="Snack", play="Gespielt", clean="Aufgeräumt",
                    medicine="Medizin", learn="Gelernt", light="Licht gewechselt",
                    rope="Seilspringen begonnen", jump="Seilsprung")



@dataclass
class Pet:
    """Persisted snapshot of a pet."""

    rules: ClassVar[SimpleNamespace]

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
    session_extra_energy: float | None = None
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

    def stat(self, value):
        return min(self.rules.stats.maximum, max(0, value))

    @property
    def play_energy_rate(self):
        if self.playing_until is None:
            return 0
        if self.session_extra_energy is not None:
            return self.session_extra_energy
        return 1 if self.play_gain else 0  # Legacy saved session.

    def __post_init__(self):
        for name in ("hunger", "happiness", "life", "discipline", "energy"):
            setattr(self, name, self.stat(getattr(self, name)))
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
            self.rested_at = self.updated_at + self.rules.sleep.rest_hours * HOUR

    def sleep(self):
        if not self.sleeping:
            self.stop_playing()
            self.sleeping = True
            self.rested_at = self.updated_at + self.rules.sleep.rest_hours * HOUR
            self.record("Eingeschlafen")

    def finish_rest(self):
        if self.sleeping and self.updated_at >= self.rested_at:
            before = self.snapshot()
            self.energy = self.rules.stats.maximum
            if self.light_on:
                # Hunger stays constant while asleep.
                long_sleep = self.updated_at >= self.rested_at + (self.rules.sleep.bonus_sleep_hours - self.rules.sleep.rest_hours) * HOUR
                bonus_ready = self.last_sleep_heal is None or self.updated_at >= self.last_sleep_heal + self.rules.sleep.bonus_cooldown_hours * HOUR
                if long_sleep and bonus_ready and self.hunger >= self.rules.sleep.bonus_min_hunger and not self.sick and self.life < self.rules.stats.maximum:
                    self.life = self.stat(self.life + self.rules.sleep.bonus_life)
                    self.last_sleep_heal = self.updated_at
                self.sleeping = False
                self.rested_at = None
                self.record("Aufgewacht", before)
            elif before["energy"] != self.energy:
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
            if self.play_gain or self.session_extra_energy is not None:
                self.happiness = self.stat(self.happiness + 2 * self.play_gain * hours)
                self.weight = max(0, self.weight - self.play_weight * self.rules.play.weight_loss_fraction_per_hour * hours)
                # The extra energy cost was already deducted during play.
                before["energy"] += self.play_energy_rate * hours
            self.record("hat am Computer gespielt.", before)
        self.session_extra_energy = None
        self.reward_since = None
        self.play_gain = 0
        self.playing_until = None
        self.game_id = None

    def illness(self, reason):
        self.stop_playing()
        before = self.snapshot()
        if not self.ill:
            self.life = self.stat(self.life - self.rules.illness.life_loss)
            self.energy = min(self.energy, self.rules.illness.energy_cap)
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
        stats = cls.rules.stats
        pet = cls(now, 0, stage_deadline(0, now), hunger=stats.initial_hunger,
                  happiness=stats.initial_happiness, life=stats.initial_life,
                  discipline=stats.initial_discipline, weight=stats.initial_weight_kg,
                  energy=stats.initial_energy)
        pet.record("Neues Ei")
        return pet

    @property
    def active(self):
        """Whether the stage supports awake care."""
        return 0 < self.stage < len(STAGES) - 1 and not self.sleeping

    @property
    def sick(self):
        """Whether the pet can receive medicine."""
        return 0 < self.stage < len(STAGES) - 1 and (self.life <= self.rules.illness.sick_at_or_below_life or self.ill)

    @property
    def lesson_warning_until(self):
        count = self.rules.learn.sickness_lessons - 1
        if len(self.lessons) < count:
            return None
        return sorted(self.lessons)[-count] + self.rules.learn.window_minutes * 60

    @property
    def lesson_warning(self):
        until = self.lesson_warning_until
        return until is not None and self.updated_at < until

    @property
    def learning_until(self):
        if self.learned_at is not None:
            return self.learned_at + self.rules.learn.duration_seconds
        return None

    @property
    def learning(self):
        until = self.learning_until
        return until is not None and self.updated_at < until

    @property
    def rope_closes_at(self):
        if self.rope_target is not None:
            return self.rope_target + self.rules.rope.tolerance_seconds
        return None

    @property
    def energy_loss_per_hour(self):
        return self.rules.awake.energy_loss_per_hour + self.play_energy_rate

    def next_deadline(self):
        deadlines = [self.playing_until, self.rested_at, self.dirty_due, self.rope_closes_at,
                     self.learning_until, self.lesson_warning_until]
        if self.active and self.playing_until is not None and self.energy_loss_per_hour:
            deadlines.append(self.updated_at + self.energy / self.energy_loss_per_hour * HOUR)
        return min((t for t in deadlines if t is not None and t > self.updated_at), default=None)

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
        if self.hunger < self.rules.feed.hunger_below:
            actions.append("feed")
        if self.hunger < self.rules.snack.hunger_below:
            actions.append("snack")
        ready = self.playing_until is None and self.rope_target is None
        if ready and self.energy > 0 and self.happiness < self.rules.play.happiness_below and not self.sick:
            actions.extend(("play", "rope"))
        if self.rope_target is not None:
            actions.append("jump")
        if ready and (self.energy >= self.rules.learn.min_energy and self.happiness >= self.rules.learn.min_happiness
                      and self.weight < self.rules.learn.weight_below_kg and self.discipline < self.rules.stats.maximum):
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
            self.dirty_due = self.updated_at + uniform(*self.rules.digestion.illness_delay_hours) * HOUR
        while self.updated_at < until:
            hour_end = (self.updated_at // HOUR + 1) * HOUR
            end = min(until, hour_end) if self.active or self.hourly_changes else until
            if self.rope_target is not None:
                end = min(end, max(self.updated_at, self.rope_closes_at))
            if self.playing_until is not None:
                end = min(end, self.playing_until)
            if self.dirty_due is not None:
                end = min(end, self.dirty_due)
            if self.sleeping and self.rested_at > self.updated_at:
                end = min(end, self.rested_at)
            if self.active:
                energy_rate = self.energy_loss_per_hour
                hunger_rate = getattr(self.rules.hunger_per_awake_hour, STAGES[self.stage])
                fed_hours = self.hunger / hunger_rate if hunger_rate else (inf if self.hunger else 0)
                life_rate = self.rules.awake.starving_life_loss_per_hour
                sick_level = self.rules.illness.sick_at_or_below_life
                if energy_rate:
                    end = min(end, self.updated_at + self.energy / energy_rate * HOUR)
                if self.life > sick_level and not self.ill and life_rate:
                    hours_to_sickness = fed_hours + (self.life - sick_level) / life_rate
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
                hungry_hours = max(0, hours - fed_hours)
                self.energy = self.stat(self.energy - energy_rate * hours)
                self.hunger = self.stat(self.hunger - hunger_rate * hours)
                happiness_rate = self.rules.awake.happiness_loss_per_hour
                if self.dirty:
                    happiness_rate += self.rules.awake.dirty_extra_happiness_loss_per_hour
                self.happiness = self.stat(self.happiness - happiness_rate * hours)
                self.life = self.stat(self.life - life_rate * hungry_hours)
                if before["life"] > sick_level and self.life <= sick_level + 1e-9 and not self.ill:
                    self.life = sick_level
                    self.energy = min(self.energy, self.rules.illness.energy_cap)
                remaining = hours
                for lower, rate in self.rules.awake.discipline_bands:
                    if self.discipline > lower:
                        if rate == 0:
                            break
                        loss = min(self.discipline - lower, remaining * rate)
                        self.discipline -= loss
                        remaining = max(0, remaining - loss / rate)
                deltas = self.stat_changes(before)
                if self.play_gain or self.session_extra_energy is not None:
                    # The computer summary accounts for the additional energy cost.
                    deltas["energy"] = deltas.get("energy", 0) + self.play_energy_rate * hours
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
                        self.dirty_due = end + uniform(*self.rules.digestion.illness_delay_hours) * HOUR
                        chance = next(prob for floor, prob in self.rules.digestion.packing_chances
                                      if self.discipline >= floor)
                        if chance and random() < chance:
                            self.packing_left = self.rules.digestion.packing_hours * HOUR
                        self.record("Kot abgesetzt")
                if self.energy < 0.000001:
                    self.energy = 0
                    self.sleep()
            if self.dirty_due is not None and end >= self.dirty_due:
                self.illness("Krank durch Kot")
                self.dirty_due = None
            if self.playing_until is not None and (end >= self.playing_until or self.sick):
                self.stop_playing()
            if self.rope_target is not None and (end >= self.rope_closes_at or self.sick):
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
            self.weight = round(self.weight + getattr(self.rules, action).weight_gain_kg, 10)
            if not (self.dirty or self.bag) and self.digestion_left is None:
                self.digestion_left = self.rules.digestion.delay_hours * HOUR
        match action:
            case "feed":
                self.hunger = self.stat(self.hunger + self.rules.feed.hunger_gain)
            case "snack":
                self.hunger = self.stat(self.hunger + self.rules.snack.hunger_gain)
                self.happiness = self.stat(self.happiness + self.rules.snack.happiness_gain)
            case "play":
                self.playing_until = self.updated_at + self.rules.play.duration_minutes * 60
                self.game_id = game_id
                day = local_day or datetime.fromtimestamp(self.updated_at, UTC).date().isoformat()
                trick = self.discipline >= self.rules.play.trick_min_discipline and self.last_play_day != day
                self.last_play_day = day
                if trick:
                    self.trick_at = self.updated_at
                event = "fängt an, am Computer zu spielen."
                self.reward_since = self.updated_at
                self.play_gain = (self.rules.play.trick_happiness_per_hour if trick else self.rules.play.happiness_per_hour) / 2
                self.session_extra_energy = self.rules.play.extra_energy_per_hour
                self.play_weight = self.weight
            case "rope":
                self.rope_changes = {}
                self.rope_score = 0
                self.rope_target = self.updated_at + self.rules.rope.initial_interval_seconds
            case "jump":
                if abs(self.updated_at - self.rope_target) > self.rules.rope.tolerance_seconds:
                    self.stop_rope()
                    return
                self.rope_score += 1
                self.rope_best = max(self.rope_best, self.rope_score)
                if self.rope_score <= self.rules.rope.rewarded_hits:
                    self.happiness = self.stat(self.happiness + self.rules.rope.happiness_per_hit)
                self.energy = self.stat(self.energy - self.rules.rope.energy_per_hit)
                self.weight = max(0, self.weight - self.rules.rope.weight_loss_kg_per_hit)
                self.rope_target = self.updated_at + max(
                    self.rules.rope.min_interval_seconds, self.rules.rope.initial_interval_seconds
                    * (1 - self.rules.rope.interval_reduction_percent / 100) ** self.rope_score)
            case "clean":
                event = "Papiertüte entsorgt" if self.bag else "Haufen entfernt"
                self.bag = False
                self.packing_left = None
                self.dirty = False
                self.dirty_due = None
            case "medicine":
                self.life = self.stat(self.life + (self.rules.medicine.high_discipline_life_gain
                    if self.discipline >= self.rules.medicine.high_discipline_threshold else self.rules.medicine.life_gain))
                self.ill = False
                if self.dirty and self.dirty_due is None:
                    self.dirty_due = self.updated_at + uniform(*self.rules.digestion.illness_delay_hours) * HOUR
            case "learn":
                self.learned_at = self.updated_at
                self.discipline = self.stat(self.discipline + self.rules.learn.discipline_gain)
                self.happiness = self.stat(self.happiness - choice(self.rules.learn.happiness_loss_choices))
                self.lessons = [t for t in self.lessons if t > self.updated_at - self.rules.learn.window_minutes * 60] + [self.updated_at]
                if len(self.lessons) >= self.rules.learn.sickness_lessons:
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
            self.energy = self.stat(self.energy - self.rules.learn.energy_cost)
        if not was_sick and self.sick:
            self.energy = min(self.energy, self.rules.illness.energy_cap)
        if action == "jump":
            self.rope_changes = self.accumulate(self.rope_changes, self.stat_changes(before))
        elif action != "rope":
            self.record(event, before)
        if self.energy == 0:
            self.sleep()
