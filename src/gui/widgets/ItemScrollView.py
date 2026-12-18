from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.properties import ObjectProperty, NumericProperty
from kivy.metrics import dp
from gui.widgets.ItemLayout import ItemLayout
from helper.bindings import BindingGroup


class ItemScrollView(ScrollView):

    items = ObjectProperty(None, allownone=True)
    item_height = NumericProperty(0)

    def __init__(self, **kwargs):
        self._items_bindings = BindingGroup()
        self._ui_ready = False
        self._disposed = False
        super().__init__(**kwargs)
        self.do_scroll_y = True
        self.do_scroll_x = False
        self.size_hint_min_y = 1

        self.contentGrid = GridLayout(
            cols=4,
            size_hint_x=1,
            size_hint_y=None,
            padding=dp(12),
            spacing=dp(12)
        )
        self.contentGrid.bind(
            minimum_height=self.contentGrid.setter('height')
        )
        self.bind(height=self._update_item_height)
        self.add_widget(self.contentGrid)
        self._ui_ready = True
        self._bind_items()

    def on_items(self, instance, items_vm):
        if self._ui_ready and not self._disposed:
            self._bind_items()

    def _bind_items(self):
        self._items_bindings.clear()
        if self.items is not None:
            self._items_bindings.replace([
                (self.items, 'items', self._rebuild),
            ])
        self._rebuild()

    def _rebuild(self, *_):
        if not self._ui_ready or self._disposed:
            return
        for child in list(self.contentGrid.children):
            child.dispose()
        self.contentGrid.clear_widgets()
        if self.items is None:
            return
        for item_vm in self.items.items:
            self.contentGrid.add_widget(
                ItemLayout(item_vm=item_vm, size_hint_y=None, height=self.item_height)
            )

    def _update_item_height(self, *_):
        self.item_height = self.height * 0.7
        for child in self.contentGrid.children:
            child.height = self.item_height

    def dispose(self):
        self._disposed = True
        self._items_bindings.clear()
        for child in list(self.contentGrid.children):
            child.dispose()
        self.contentGrid.clear_widgets()
