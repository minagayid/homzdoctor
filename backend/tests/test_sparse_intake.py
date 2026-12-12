"""Synthetic, offline regression cases for sparse intake."""
import unittest
from unittest.mock import patch

from services import safety_engine as engine


class SparseIntakeTests(unittest.TestCase):
    def test_emergencies_take_precedence_over_missing_details(self):
        for lang, urgent, ordinary in [
            ("en", "chest pain", "headache"),
            ("ar", "ألم في الصدر", "صداع"),
        ]:
            for symptoms, vitals, expected in [
                ([{"name": urgent}], {}, engine.EMERGENCY_NOW),
                ([], {"spo2": 90}, engine.EMERGENCY_NOW),
                ([{"name": ordinary}], {}, engine.INSUFFICIENT_DATA),
            ]:
                with self.subTest(lang=lang, symptoms=symptoms, vitals=vitals):
                    with patch("socket.socket.connect", side_effect=AssertionError) as connect:
                        result = engine.assess(symptoms, vitals)
                        connect.assert_not_called()
                    self.assertEqual(result.state, expected)

    def test_unremarkable_vital_alone_is_still_incomplete(self):
        self.assertEqual(engine.assess([], {"spo2": 98}).state, engine.INSUFFICIENT_DATA)
