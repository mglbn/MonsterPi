import io

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import CoreImage, Image
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import ObjectProperty
from gui.widgets.BuyButton import BuyButton
from helper.bindings import BindingGroup


class ItemLayout(BoxLayout):

    item_vm = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        self._data_bindings = BindingGroup()
        self._ui_ready = False
        self._disposed = False
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.borderradius = dp(12)
        self.padding = dp(12)

        with self.canvas.before:
            Color(.5, .5, .5, .1)
            self.bg_rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[self.borderradius]
            )

        self.image = Image(size_hint_x=1, size_hint_y=1)
        self.add_widget(self.image)

        self.flavorLabel = Label(text='', size_hint_y=.1)
        self.add_widget(self.flavorLabel)

        self.buyButton = BuyButton(size_hint_y=.1)
        self.add_widget(self.buyButton)

        self.bind(pos=self._update_bg, size=self._update_bg)
        self._ui_ready = True
        self._bind_item_vm()

    def on_item_vm(self, instance, item_vm):
        if self._ui_ready and not self._disposed:
            self._bind_item_vm()

    def _bind_item_vm(self):
        self._data_bindings.clear()
        item_vm = self.item_vm
        self.buyButton.item_vm = item_vm
        if item_vm is None:
            self.flavorLabel.text = ''
            self.buyButton.text = ''
            self.image.texture = None
            return

        self._data_bindings.replace([
            (item_vm, 'flavor', self._update_flavor),
            (item_vm, 'price_text', self._update_price),
            (item_vm, 'image', self._update_image),
        ])
        self._update_flavor()
        self._update_price()
        self._update_image()

    def _update_flavor(self, *_):
        self.flavorLabel.text = self.item_vm.flavor if self.item_vm is not None else ''

    def _update_price(self, *_):
        self.buyButton.text = self.item_vm.price_text if self.item_vm is not None else ''

    def _update_image(self, *_):
        if self.item_vm is None or not self.item_vm.image:
            self.image.texture = None
            return
        raw_image_data = io.BytesIO(self.item_vm.image)
        self.image.texture = CoreImage(raw_image_data, ext='png').texture

    def _update_bg(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def dispose(self):
        self._disposed = True
        self._data_bindings.clear()
        self.buyButton.dispose()
        self.image.texture = None
