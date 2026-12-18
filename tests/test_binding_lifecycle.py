import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from kivy.event import EventDispatcher
from kivy.properties import NumericProperty
from helper.bindings import BindingGroup


class FakeSource(EventDispatcher):
    value = NumericProperty(0)


class BindingGroupTest(unittest.TestCase):
    def test_replace_unbinds_old_source_and_binds_new_source(self):
        first = FakeSource()
        second = FakeSource()
        group = BindingGroup()
        calls = []
        group.replace([(first, 'value', lambda *args: calls.append('first'))])

        first.value = 1
        self.assertEqual(calls, ['first'])

        group.replace([(second, 'value', lambda *args: calls.append('second'))])
        first.value = 2
        self.assertEqual(calls, ['first'])

        second.value = 1
        self.assertEqual(calls, ['first', 'second'])

    def test_clear_is_idempotent_and_ignores_none_sources(self):
        source = FakeSource()
        group = BindingGroup()
        calls = []
        group.replace([
            (None, 'value', lambda *args: calls.append('none')),
            (source, 'value', lambda *args: calls.append('source')),
        ])

        group.clear()
        group.clear()
        source.value = 1

        self.assertEqual(calls, [])


if __name__ == '__main__':
    unittest.main()
