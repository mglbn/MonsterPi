import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from viewmodels.checkout_vm import CheckoutViewModel


class FakeItemVM:
    flavor = 'F1'
    price_text = '1,00 €'
    image = b''


class CheckoutLifecycleTest(unittest.TestCase):
    def test_is_open_is_derived_from_state(self):
        checkout = CheckoutViewModel()
        self.assertFalse(checkout.is_open)

        checkout.open(FakeItemVM(), funds=True)
        self.assertTrue(checkout.is_open)

        checkout.state = CheckoutViewModel.HIDDEN
        self.assertFalse(checkout.is_open)

    def test_reset_notifies_before_releasing_display_data(self):
        checkout = CheckoutViewModel()
        checkout.open(FakeItemVM(), funds=True)
        hidden_snapshots = []
        checkout.bind(
            state=lambda vm, state: hidden_snapshots.append((vm.item, vm.title))
            if state == CheckoutViewModel.HIDDEN else None
        )

        checkout.reset()

        self.assertEqual(len(hidden_snapshots), 1)
        self.assertIsNotNone(hidden_snapshots[0][0])
        self.assertNotEqual(hidden_snapshots[0][1], '')
        self.assertIsNone(checkout.item)
        self.assertEqual(checkout.title, '')
        self.assertEqual(checkout.hint, '')


if __name__ == '__main__':
    unittest.main()
