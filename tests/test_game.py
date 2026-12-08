"""Regression tests for the pet timeline and care rules."""

import importlib.util
import sys
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

GAME_PATH = Path(__file__).resolve().parents[1] / "custom_components/nice_tamagotchi/game.py"
SPEC = importlib.util.spec_from_file_location("nice_tamagotchi_game", GAME_PATH)
game = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = game
SPEC.loader.exec_module(game)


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
        self.assertEqual(self.pet.available_actions, ["new_egg"])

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
        self.assertEqual(self.pet.happiness, 9.75)
        self.assertEqual(self.pet.life, 9.5)

    def test_sleep_pauses_decay_and_digestion_across_stage_and_restart(self):
        self.pet.advance(6 * game.HOUR)
        self.pet.care("feed")
        self.pet.care("light")
        sleeping = game.Pet(**asdict(self.pet))
        sleeping.advance(8 * game.HOUR)
        self.assertEqual(sleeping.stage, 2)
        self.assertEqual((sleeping.hunger, sleeping.happiness, sleeping.life), (2, 7.5, 5))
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
        self.assertIn("medicine", self.pet.available_actions)
        self.pet.care("feed")
        self.assertEqual((self.pet.hunger, self.pet.weight), (2, 2))
        self.pet.care("snack")
        self.assertEqual((self.pet.hunger, self.pet.happiness, self.pet.life), (3, 9, 3))
        self.pet.care("play")
        self.assertEqual(self.pet.happiness, 10)
        self.assertAlmostEqual(self.pet.weight, 2.85)
        self.pet.care("medicine")
        self.assertEqual((self.pet.life, self.pet.discipline), (5, 0))
        self.assertNotIn("medicine", self.pet.available_actions)
        for _ in range(3):
            self.pet.care("learn")
        self.assertTrue(self.pet.sick)
        self.assertEqual(self.pet.discipline, 3)
        self.assertLessEqual(self.pet.happiness, 7)
        self.pet.happiness = 2.9
        self.assertNotIn("learn", self.pet.available_actions)
        self.pet.happiness = 10
        self.pet.weight = 10
        self.assertNotIn("learn", self.pet.available_actions)

    def test_droppings_and_forgetting_survive_restart(self):
        self.pet.advance(game.HOUR)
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
        self.assertEqual(self.pet.discipline, 3)
        self.assertLessEqual(len(self.pet.history), 10)
        self.assertTrue(any("Disziplin" in e["changes"] for e in self.pet.history))
