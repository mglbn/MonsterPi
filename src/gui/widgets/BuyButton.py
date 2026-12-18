from kivy.properties import ObjectProperty
from gui.widgets.RoundedButton import RoundedButton
from helper.bindings import BindingGroup


class BuyButton(RoundedButton):

    COLOR_NORMAL = (.6, .1, .1, 1)
    COLOR_PRESSED = (.3, .1, .1, 1)
    COLOR_DISABLED = (.2, .2, .2, 1)
    COLOR_SOLDOUT = COLOR_DISABLED

    item_vm = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        self._data_bindings = BindingGroup()
        self._ui_ready = False
        self._disposed = False
        super().__init__(**kwargs)
        self._ui_ready = True
        self._bind_item_vm()

    def on_item_vm(self, instance, item_vm):
        if self._ui_ready and not self._disposed:
            self._bind_item_vm()

    def _bind_item_vm(self):
        self._data_bindings.clear()
        item_vm = self.item_vm
        if item_vm is None:
            self.disabled = True
            self._update_color()
            return

        checkout = item_vm.session.checkout
        self._data_bindings.replace([
            (item_vm, 'soldout', self._update_disabled),
            (checkout, 'is_open', self._update_disabled),
        ])
        self._update_disabled()

    def on_release(self):
        if not self.disabled and self.item_vm is not None:
            self.item_vm.select()

    def _update_disabled(self, *_):
        item_vm = self.item_vm
        self.disabled = (
            item_vm is None or
            item_vm.soldout or
            item_vm.session.checkout.is_open
        )
        self._update_color()

    def dispose(self):
        self._disposed = True
        self._data_bindings.clear()
        self.disabled = True
