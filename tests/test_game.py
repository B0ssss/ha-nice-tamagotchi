"""Regression tests for the pet timeline and care rules."""

import importlib.util
import sys
from tempfile import TemporaryDirectory
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

GAME_PATH = Path(__file__).resolve().parents[1] / "custom_components/nice_tamagotchi/game.py"
SPEC = importlib.util.spec_from_file_location("nice_tamagotchi_game", GAME_PATH)
game = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = game
SPEC.loader.exec_module(game)
RULE_SPEC = importlib.util.spec_from_file_location("nice_tamagotchi_rules", GAME_PATH.with_name("rules.py"))
rules_module = importlib.util.module_from_spec(RULE_SPEC)
RULE_SPEC.loader.exec_module(rules_module)
game.Pet.rules = rules_module.load_rules()


class ConfiguredRulesTests(unittest.TestCase):
    def overrides(self, text):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "nice_tamagotchi.yaml"
        path.write_text(text, encoding="utf-8")
        rules = rules_module.load_rules(path)
        setting = patch.object(game.Pet, "rules", rules)
        setting.start()
        self.addCleanup(setting.stop)
        return rules

    def test_partial_overrides_and_new_egg(self):
        rules = self.overrides("stats: {initial_life: 7}\nhunger_per_awake_hour: {baby: 0}")
        p = game.Pet.hatch_egg(0)
        self.assertEqual(p.life, 7)
        self.assertEqual(rules.hunger_per_awake_hour.child, 1.5)
        p.advance(p.deadline + game.HOUR)
        self.assertEqual(p.hunger, 10)
        self.assertAlmostEqual(p.happiness, 9.7)

    def test_custom_rope_and_lesson_deadlines(self):
        self.overrides("rope: {initial_interval_seconds: 3, tolerance_seconds: 0.6}\n"
                       "learn: {duration_seconds: 8, sickness_lessons: 2, window_minutes: 5}")
        p = game.Pet(0, 4, game.DAY, happiness=7)
        p.care("rope")
        self.assertEqual(p.next_deadline(), 3.6)
        p.advance(2.5)
        p.care("jump")
        self.assertEqual(p.rope_score, 1)
        p.advance(p.next_deadline())
        p.care("learn")
        self.assertEqual(p.next_deadline(), p.learned_at + 8)
        p.advance(p.next_deadline())
        self.assertFalse(p.learning)
        self.assertEqual(p.next_deadline(), p.learned_at + 300)

    def test_zero_rewards_and_configured_cost_survive_restore(self):
        self.overrides("play: {duration_minutes: 10, extra_energy_per_hour: 3, happiness_per_hour: 0}\n"
                       "awake: {energy_loss_per_hour: 0, happiness_loss_per_hour: 0}")
        p = game.Pet(0, 4, game.DAY, happiness=5)
        p.care("play")
        p.advance(180)
        p = game.Pet(**asdict(p))
        p.advance(600)
        self.assertIsNone(p.playing_until)
        self.assertEqual(p.happiness, 5)
        self.assertAlmostEqual(p.energy, 9.5)

    def test_invalid_overrides_rejected(self):
        for text in ("rope: {typo: 2}", "learn: {duration_seconds: false}",
                     "stage_hours: {baby: [8, 3]}", "rope: {initial_interval_seconds: 0}",
                     "awake: {discipline_bands: [[3, 0.1]]}", "feed: {hunger_gain: .nan}"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.overrides(text)


class PetTests(unittest.TestCase):
    def setUp(self):
        midpoint = patch.object(game, "uniform", lambda start, end: (start + end) / 2)
        midpoint.start()
        self.addCleanup(midpoint.stop)
        self.pet = game.Pet.hatch_egg(0)

    def test_exact_stage_boundaries_and_restore(self):
        cursor = 0
        for stage, hours in enumerate((1, 6, 120, 120, 360, 120)):
            self.assertEqual(self.pet.stage, stage)
            cursor += hours * game.HOUR
            self.assertEqual(self.pet.deadline, cursor)
            self.pet.advance(cursor - 1)
            self.assertEqual(self.pet.stage, stage)
            self.pet = game.Pet(**asdict(self.pet))
            self.pet.advance(cursor)
        self.assertEqual(self.pet.available_actions, ["clean", "new_egg"])

        self.pet = game.Pet.hatch_egg(0)
        self.pet.advance(cursor + game.DAY)
        self.assertEqual(self.pet.stage, 6)
        self.assertEqual(self.pet.life, 0)
        self.assertIsNone(self.pet.deadline)

    def test_requested_development_ranges(self):
        ranges = [(0.5, 1.5), (5, 7), (96, 144), (96, 144), (312, 408), (96, 144)]
        for stage, bounds in enumerate(ranges):
            for edge in (0, 1):
                with patch.object(game, "uniform", side_effect=lambda *points: points[edge]):
                    self.assertEqual(game.stage_deadline(stage, 9), 9 + bounds[edge] * game.HOUR)

    def test_last_half_hour_of_egg_has_no_decay(self):
        self.pet.advance(1.5 * game.HOUR)
        self.assertEqual(self.pet.hunger, 9)
        self.assertEqual(self.pet.happiness, 9.85)
        self.assertEqual(self.pet.life, 10)

    def test_sleep_pauses_decay_and_digestion_across_stage_and_restart(self):
        self.pet.advance(6 * game.HOUR)
        self.pet.care("feed")
        self.pet.care("light")
        sleeping = game.Pet(**asdict(self.pet))
        sleeping.advance(8 * game.HOUR)
        self.assertEqual(sleeping.stage, 2)
        self.assertAlmostEqual(sleeping.happiness, 8.5)
        self.assertEqual((sleeping.hunger, sleeping.life), (2, 10))
        self.assertFalse(sleeping.dirty)
        self.assertEqual(sleeping.available_actions, ["light"])
        sleeping.care("light")
        sleeping.advance(10 * game.HOUR)
        self.assertTrue(sleeping.dirty)
        self.assertIn("clean", sleeping.available_actions)
        sleeping.care("clean")
        self.assertNotIn("clean", sleeping.available_actions)

    def test_care_bounds_and_sickness(self):
        self.pet.advance(7 * game.HOUR)
        self.assertEqual(self.pet.life, 9.5)
        self.pet.life = 4
        self.assertIn("medicine", self.pet.available_actions)
        self.pet.care("feed")
        self.assertEqual((self.pet.hunger, self.pet.weight), (2, 1.1))
        self.pet.care("snack")
        self.assertEqual((self.pet.hunger, self.pet.happiness, self.pet.life), (3, 10, 4))
        self.assertNotIn("play", self.pet.available_actions)
        self.pet.care("medicine")
        self.assertEqual((self.pet.life, self.pet.discipline), (6, 0))
        self.assertNotIn("medicine", self.pet.available_actions)
        for _ in range(3):
            self.pet.advance(self.pet.updated_at + 5)
            self.pet.care("learn")
        self.assertTrue(self.pet.sick)
        self.assertAlmostEqual(self.pet.discipline, 3 - 10 * .025 / game.HOUR)
        self.assertLessEqual(self.pet.happiness, 7)
        self.pet.happiness = 2.9
        self.assertNotIn("learn", self.pet.available_actions)
        self.pet.happiness = 10
        self.pet.weight = 10
        self.assertNotIn("learn", self.pet.available_actions)

    def test_droppings_and_forgetting_survive_restart(self):
        self.pet.advance(game.HOUR)
        self.pet.hunger = 7.9
        self.pet.discipline = 4
        self.pet.care("feed")
        self.pet.advance(3 * game.HOUR)
        self.assertTrue(self.pet.dirty)
        due = self.pet.dirty_due
        self.pet.care("light")
        self.pet = game.Pet(**asdict(self.pet))
        self.pet.advance(due)
        self.assertTrue(self.pet.ill)
        self.pet.care("light")
        self.pet.care("clean")
        self.pet.care("medicine")
        self.assertFalse(self.pet.ill)
        self.pet.advance(due + 8 * game.HOUR)
        self.assertAlmostEqual(self.pet.discipline, 3.5)
        self.assertLessEqual(len(self.pet.history), 10)
        self.assertTrue(any("Disziplin" in e["changes"] for e in self.pet.history))

    def test_self_cleaning_roll_and_bag(self):
        for discipline, roll, success in [(4, 0, False), (5, .24, True), (7, .25, False),
                                          (8, .49, True), (10, .50, False)]:
            p = game.Pet(0, 4, 15 * game.DAY, discipline=discipline + (0.5 if discipline < 10 else 0), hunger=7)
            p.care("feed")
            with patch.object(game, "random", return_value=roll):
                p.advance(2 * game.HOUR)
            self.assertTrue(p.dirty)
            p = game.Pet(**asdict(p))
            p.advance(3 * game.HOUR)
            self.assertEqual(p.bag, success)
            self.assertEqual(p.dirty, not success)
            if success:
                p.advance(8 * game.HOUR)
                self.assertFalse(p.ill)
            p.care("clean")
            self.assertFalse(p.dirty or p.bag)
            self.assertIsNone(p.dirty_due)

    def test_energy_nap_and_light(self):
        p = game.Pet(0, 4, 15 * game.DAY, energy=1, happiness=8)
        p.care("learn")
        with self.assertRaises(ValueError):
            p.care("learn")
        self.assertEqual(p.available_actions, [])
        p.advance(5)
        self.assertIn("play", p.available_actions)
        p.advance(game.HOUR)
        self.assertTrue(p.sleeping and p.light_on)
        p.advance(3 * game.HOUR)
        self.assertFalse(p.sleeping)
        self.assertEqual(p.energy, 10)
        p.care("light")
        p.advance(3.5 * game.HOUR)
        p.care("light")
        self.assertTrue(p.sleeping and p.light_on)
        p.advance(5 * game.HOUR)
        self.assertFalse(p.sleeping)
        p.care("light")
        p.advance(7 * game.HOUR)
        self.assertTrue(p.sleeping)
        p.care("light")
        self.assertFalse(p.sleeping)
        p.energy = 0.25
        p.advance(9.5 * game.HOUR)
        self.assertFalse(p.sleeping)
        self.assertEqual(p.energy, 10)

    def test_daily_trick_and_medicine(self):
        p = game.Pet(0, 4, 15 * game.DAY, discipline=8, happiness=0, life=4)
        p.care("medicine")
        self.assertEqual(p.life, 7)
        p.care("play", "2026-12-08")
        self.assertEqual(p.happiness, 0)
        p.advance(game.HOUR / 2)
        p = game.Pet(**asdict(p))
        p.care("play", "2026-12-08")
        self.assertAlmostEqual(p.happiness, 3)
        p.advance(game.HOUR)
        p.care("play", "2026-12-09")
        p.advance(1.5 * game.HOUR)
        self.assertAlmostEqual(p.happiness, 7.7)

    def test_computer_session_and_thresholds(self):
        p = game.Pet(0, 4, game.DAY, hunger=9, happiness=9)
        self.assertNotIn("snack", p.available_actions)
        self.assertNotIn("play", p.available_actions)
        p.happiness = 8.99
        p.hunger = 6.5
        p.care("play", game_id="123")
        p = game.Pet(**asdict(p))
        p.advance(1799)
        self.assertEqual(p.game_id, "123")
        self.assertNotIn("play", p.available_actions)
        self.assertNotIn("learn", p.available_actions)
        p.care("snack")
        p.care("feed")
        p.advance(1800)
        self.assertIsNone(p.playing_until)
        self.assertIsNone(p.game_id)
        self.assertIn("learn", p.available_actions)
        p.happiness = 7
        p.care("play")
        p.illness("Krank durch Kot")
        self.assertIsNone(p.playing_until)
        self.assertNotIn("play", p.available_actions)

    def test_partial_game_exhaustion_and_legacy_session(self):
        p = game.Pet(0, 4, game.DAY, energy=.375, happiness=4, weight=2)
        p.care("play")
        p.advance(450)
        p = game.Pet(**asdict(p))
        p.advance(900)
        self.assertTrue(p.sleeping)
        self.assertIsNone(p.playing_until)
        self.assertAlmostEqual(p.happiness, 4 + 1 - .075)
        self.assertAlmostEqual(p.weight, 1.95)
        legacy = game.Pet(0, 4, game.DAY, playing_until=1800, happiness=6, weight=2)
        legacy.advance(1800)
        self.assertEqual(legacy.weight, 2)
        self.assertAlmostEqual(legacy.happiness, 5.85)

    def test_feed_boundary_and_rope_timing(self):
        p = game.Pet(0, 4, game.DAY, hunger=8, happiness=4)
        self.assertNotIn("feed", p.available_actions)
        p.hunger = 7.999
        self.assertIn("feed", p.available_actions)
        p.care("rope")
        self.assertNotIn("play", p.available_actions)
        p.advance(p.rope_target)
        p.care("jump")
        self.assertEqual(p.rope_best, 1)
        self.assertAlmostEqual(p.weight, .995)
        p.care("jump")  # Too early.
        self.assertIsNone(p.rope_target)
        p.care("rope")
        p.advance(10)
        self.assertIsNone(p.rope_target)
        self.assertEqual(p.rope_best, 1)

    def test_discipline_rate_crossings_and_dirty_happiness(self):
        p = game.Pet(0, 4, game.DAY, discipline=8.075, dirty=True)
        p.advance(game.HOUR)
        self.assertAlmostEqual(p.discipline, 7.95)
        self.assertAlmostEqual(p.happiness, 9.5)
        p.care("light")
        p.advance(2 * game.HOUR)
        self.assertAlmostEqual(p.discipline, 7.95)
        self.assertAlmostEqual(p.happiness, 9.5)

    def test_rope_rewards_cap_and_energy_exhaustion(self):
        p = game.Pet(0, 4, game.DAY, happiness=4)
        p.care("rope")
        for _ in range(51):
            p.advance(p.rope_target)
            p.care("jump")
        self.assertAlmostEqual(p.happiness, 5 - .3 * p.updated_at / game.HOUR)
        self.assertAlmostEqual(p.weight, 1 - 51 * .005)
        p.energy = .015
        p.advance(p.rope_target)
        p.care("jump")
        self.assertTrue(p.sleeping)
        self.assertIsNone(p.rope_target)
        self.assertEqual(p.rope_best, 52)

    def test_game_pays_once_after_restart_and_keeps_care_separate(self):
        p = game.Pet(0, 4, game.DAY, hunger=5, happiness=4, weight=2)
        p.care("play")
        p.advance(900)
        self.assertEqual(p.weight, 2)
        self.assertAlmostEqual(p.happiness, 4 - .075)
        self.assertEqual(len(p.history), 1)
        p.care("snack")
        p = game.Pet(**asdict(p))
        p.advance(1800)
        self.assertEqual(len(p.history), 3)
        self.assertEqual(p.history[0]["event"], "fängt an, am Computer zu spielen.")
        self.assertEqual(p.history[-1]["event"], "hat am Computer gespielt.")
        for key, delta in {"Glücklich": 2, "Gewicht": -.1, "Energie": -.5}.items():
            self.assertAlmostEqual(p.history[-1]["changes"][key], delta)
        self.assertAlmostEqual(p.weight, 2.2)
        p.advance(1810)
        self.assertAlmostEqual(p.weight, 2.2)

    def test_learning_lock_survives_reload(self):
        p = game.Pet(0, 4, game.DAY, happiness=8, hunger=5)
        p.care("learn")
        p = game.Pet(**asdict(p))
        p.advance(4.99)
        self.assertEqual(p.available_actions, [])
        for action in (*game.CARE_ACTIONS, "rope", "jump"):
            with self.assertRaises(ValueError):
                p.care(action)
        p.advance(5)
        self.assertIn("learn", p.available_actions)
        p.care("learn")
        self.assertTrue(p.learning and p.lesson_warning)
        p.advance(10)
        self.assertTrue(p.lesson_warning and not p.learning)

    def test_time_event_totals(self):
        p = game.Pet(0, 4, game.DAY)
        for minute in range(1, 60):
            p.advance(minute * 60)
            self.assertEqual(p.history, [])
        p.hunger = 7
        p.care("feed")
        p = game.Pet(**asdict(p))
        p.advance(game.HOUR)
        self.assertEqual([e["event"] for e in p.history], ["Gefüttert", "Zeit"])
        event = p.history[-1]
        self.assertAlmostEqual(event["changes"]["Hunger"], -1)
        self.assertAlmostEqual(event["totals"]["Hunger"], 9 - 1 / 60)
        p.advance(3 * game.HOUR)
        self.assertEqual([e["at"] for e in p.history if e["event"] == "Zeit"],
                         [game.HOUR, 2 * game.HOUR, 3 * game.HOUR])

    def test_clean_during_sleep_and_flush_pending_hour(self):
        for bag in (False, True):
            p = game.Pet(0, 4, game.DAY, dirty=not bag, bag=bag, dirty_due=7200)
            p.advance(600)
            p.care("light")
            rest = p.rested_at
            p.care("clean")
            self.assertFalse(p.bag or p.dirty)
            self.assertIsNone(p.dirty_due)
            self.assertTrue(p.sleeping)
            self.assertEqual(rest, p.rested_at)
            p.advance(game.HOUR)
            self.assertAlmostEqual(p.history[-1]["changes"]["Energie"], -.5 / 6)

    def test_rope_logs_only_final_actual_deltas(self):
        p = game.Pet(0, 4, game.DAY, happiness=5, hunger=5)
        p.care("rope")
        for _ in range(3):
            p.advance(p.rope_target)
            p.care("jump")
        self.assertEqual(p.history, [])
        p.care("snack")
        p = game.Pet(**asdict(p))
        p.advance(p.rope_target + 1)
        self.assertEqual([e["event"] for e in p.history], ["Snack", "Seilspringen beendet (3 Sprünge)"])
        entry = p.history[-1]
        for key, delta in {"Glücklich": .06, "Gewicht": -.015, "Energie": -.06}.items():
            self.assertAlmostEqual(entry["changes"][key], delta)
        self.assertEqual(entry["totals"]["Gewicht"], p.weight)

    def test_sleep_bonus_and_cooldown_survive_restart(self):
        p = game.Pet(0, 4, 15 * game.DAY, hunger=5, life=8.5)
        for hour, expected in [(6, 9.5), (12, 9.5), (30, 10)]:
            p.care("light")
            p = game.Pet(**asdict(p))
            p.advance(hour * game.HOUR)
            p.care("light")
            self.assertEqual(p.life, expected)

    def test_sleep_bonus_requirements(self):
        for hours, hunger, life, ill in [(5.99, 5, 8, False), (6, 4.99, 8, False),
                                         (6, 5, 4, False), (6, 5, 8, True)]:
            p = game.Pet(0, 4, 15 * game.DAY, hunger=hunger, life=life, ill=ill)
            p.care("light")
            p.advance(hours * game.HOUR)
            p.care("light")
            self.assertEqual(p.life, life)
            self.assertIsNone(p.last_sleep_heal)

    def test_book_warns_for_rolling_hour(self):
        p = game.Pet(0, 4, 15 * game.DAY)
        p.care("learn")
        p.advance(game.HOUR / 2)
        p.care("learn")
        self.assertTrue(p.lesson_warning)
        p = game.Pet(**asdict(p))
        p.advance(game.HOUR)
        self.assertFalse(p.lesson_warning)
        p.care("learn")
        self.assertFalse(p.ill)
        self.assertTrue(p.lesson_warning)
        p.advance(p.updated_at + 5)
        p.care("learn")
        self.assertTrue(p.ill)
        self.assertFalse(p.lesson_warning)

    def test_exhaustion_clock_counts_down_through_restore(self):
        pet = game.Pet(0, 4, 15 * game.DAY, energy=0.5)
        pet.advance(game.HOUR)
        self.assertEqual(pet.exhaustion_minutes, 120)
        pet.advance(2 * game.HOUR)
        self.assertEqual(game.Pet(**asdict(pet)).exhaustion_minutes, 60)
        pet.advance(3 * game.HOUR)
        self.assertEqual(pet.exhaustion_minutes, 0)
        pet.care("light")
        self.assertEqual(pet.exhaustion_minutes, 0)

    def test_greetings_and_interaction(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        def local(hour, day=8):
            return datetime(2026, 12, day, hour, tzinfo=ZoneInfo("Europe/Berlin"))
        pet = game.Pet(local(5).timestamp(), 4, None)
        for hour, expected in [(4,""), (5,"Moin"), (9,"Moin"), (10,""), (20,""), (21,"gn8"), (0,"")]:
            self.assertEqual(pet.greeting(local(hour), None), expected)
        pet.hunger = 7
        pet.care("feed")
        pet = game.Pet(**asdict(pet))
        self.assertEqual(pet.last_care_at, local(5).timestamp())
        self.assertEqual(pet.greeting(local(9), local(5)), "")
        self.assertEqual(pet.greeting(local(9,9), local(5)), "Moin")
        pet.care("light")
        self.assertEqual(pet.greeting(local(21), None), "")
