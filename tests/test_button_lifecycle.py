import importlib.util
import sys
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from kivy.event import EventDispatcher
from kivy.properties import BooleanProperty, ListProperty, ObjectProperty, OptionProperty
import kivy.graphics as graphics
import kivy.metrics as metrics


class FakeButton(EventDispatcher):
    disabled = BooleanProperty(False)
    state = OptionProperty('normal', options=('normal', 'down'))
    pos = ListProperty([0, 0])
    size = ListProperty([100, 40])

    def __init__(self, **kwargs):
        self.canvas = SimpleNamespace(before=nullcontext())
        super().__init__(**kwargs)


class FakeColor:
    def __init__(self, *rgba):
        self.rgba = rgba


class FakeRectangle:
    def __init__(self, **kwargs):
        self.pos = kwargs.get('pos')
        self.size = kwargs.get('size')
        self.radius = kwargs.get('radius')


button_module = ModuleType('kivy.uix.button')
button_module.Button = FakeButton
sys.modules['kivy.uix.button'] = button_module
graphics.Color = FakeColor
graphics.RoundedRectangle = FakeRectangle
metrics.dp = lambda value: value


def load_module(name, relative_path):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rounded_module = load_module(
    'rounded_button_under_test',
    'src/gui/widgets/RoundedButton.py',
)

gui_module = ModuleType('gui')
gui_module.__path__ = []
widgets_module = ModuleType('gui.widgets')
widgets_module.__path__ = []
rounded_import = ModuleType('gui.widgets.RoundedButton')
rounded_import.RoundedButton = rounded_module.RoundedButton
sys.modules['gui'] = gui_module
sys.modules['gui.widgets'] = widgets_module
sys.modules['gui.widgets.RoundedButton'] = rounded_import

buy_module = load_module(
    'buy_button_under_test',
    'src/gui/widgets/BuyButton.py',
)

BuyButton = buy_module.BuyButton
RoundedButton = rounded_module.RoundedButton


class FakeCheckout(EventDispatcher):
    is_open = BooleanProperty(False)


class FakeSession(EventDispatcher):
    checkout = ObjectProperty(None)


class FakeItemVM(EventDispatcher):
    soldout = BooleanProperty(False)
    session = ObjectProperty(None)


class CountingBuyButton(BuyButton):
    def __init__(self, **kwargs):
        self.update_count = 0
        super().__init__(**kwargs)

    def _update_disabled(self, *args):
        self.update_count += 1
        super()._update_disabled(*args)


def make_item_vm():
    return FakeItemVM(session=FakeSession(checkout=FakeCheckout()))


def background_color(button):
    color = getattr(button, 'bg_color', None)
    if color is None:
        color = button.Color
    return tuple(color.rgba)


class ButtonLifecycleTest(unittest.TestCase):
    def test_soldout_updates_disabled_and_background_in_both_directions(self):
        item_vm = make_item_vm()
        button = BuyButton(item_vm=item_vm)
        normal = background_color(button)

        item_vm.soldout = True
        self.assertTrue(button.disabled)
        self.assertEqual(background_color(button), (0.2, 0.2, 0.2, 1))

        item_vm.soldout = False
        self.assertFalse(button.disabled)
        self.assertEqual(background_color(button), normal)

    def test_checkout_open_updates_disabled_and_background(self):
        item_vm = make_item_vm()
        button = BuyButton(item_vm=item_vm)
        normal = background_color(button)

        item_vm.session.checkout.is_open = True
        self.assertTrue(button.disabled)
        self.assertEqual(background_color(button), (0.2, 0.2, 0.2, 1))

        item_vm.session.checkout.is_open = False
        self.assertFalse(button.disabled)
        self.assertEqual(background_color(button), normal)

    def test_rebind_unbinds_the_previous_item(self):
        first = make_item_vm()
        second = make_item_vm()
        button = CountingBuyButton(item_vm=first)
        button.item_vm = second
        updates_after_rebind = button.update_count

        first.soldout = True
        self.assertEqual(button.update_count, updates_after_rebind)

        second.soldout = True
        self.assertEqual(button.update_count, updates_after_rebind + 1)
        self.assertTrue(button.disabled)

    def test_none_and_dispose_release_data_bindings(self):
        item_vm = make_item_vm()
        button = CountingBuyButton(item_vm=item_vm)

        button.item_vm = None
        self.assertTrue(button.disabled)

        button.item_vm = item_vm
        button.dispose()
        updates_after_dispose = button.update_count
        item_vm.soldout = True
        item_vm.session.checkout.is_open = True
        self.assertEqual(button.update_count, updates_after_dispose)

    def test_rounded_button_renders_normal_pressed_and_disabled(self):
        button = RoundedButton()
        normal = background_color(button)

        button.state = 'down'
        self.assertNotEqual(background_color(button), normal)

        button.disabled = True
        self.assertEqual(background_color(button), (0.2, 0.2, 0.2, 1))

        button.state = 'normal'
        button.disabled = False
        self.assertEqual(background_color(button), normal)


if __name__ == '__main__':
    unittest.main()
