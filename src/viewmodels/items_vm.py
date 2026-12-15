from kivy.event import EventDispatcher
from kivy.properties import StringProperty, BooleanProperty, ObjectProperty, ListProperty
from helper import convertCentsToString


class ItemViewModel(EventDispatcher):
    """Präsentationszustand eines Artikels im Grid."""

    flavor = StringProperty("")
    price_text = StringProperty("")
    image = ObjectProperty(None)      # PNG-Bytes
    soldout = BooleanProperty(False)
    session = ObjectProperty(None)    # SessionViewModel für Commands

    def __init__(self, item, session_vm, **kwargs):
        super().__init__(**kwargs)
        self.session = session_vm
        self.refresh(item)

    def select(self):
        self.session.select_item(self)

    def refresh(self, item):
        """Alle angezeigten Werte aus dem DB-Item übernehmen (GUI = DB)."""
        self.item = item              # Model-Objekt
        self.flavor = item.flavor
        self.price_text = convertCentsToString(item.price)
        self.image = item.png
        self.soldout = item.inStock < 1


class ItemListViewModel(EventDispatcher):
    """Artikelliste des eingeloggten Users.

    load() liest die Items frisch aus der DB. Bereits vorhandene
    ItemViewModels werden per refresh() aktualisiert (damit BuyButton-
    und Checkout-Bindings stabil bleiben), neue/entfallene Artikel
    werden ergänzt/entfernt. load() wird von der SessionViewModel
    aufgerufen: beim Betreten des CheckoutScreens (Refresh-on-Enter)
    und nach jeder DB-Änderung (Service-Events, siehe AGENTS.md).
    """

    items = ListProperty([])

    def __init__(self, session_vm, **kwargs):
        super().__init__(**kwargs)
        self.session = session_vm

    def load(self, user):
        service = self.session.service
        existing = {vm.item.id: vm for vm in self.items}
        self.items = [
            self._refresh_or_create(item, existing)
            for item in service.items_for_user(user)
        ]

    def _refresh_or_create(self, item, existing):
        vm = existing.pop(item.id, None)
        if vm is None:
            return ItemViewModel(item, self.session)
        vm.refresh(item)
        return vm
