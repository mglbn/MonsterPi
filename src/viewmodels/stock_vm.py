from kivy.event import EventDispatcher
from kivy.properties import ListProperty
from helper import convertCentsToString


class StockViewModel(EventDispatcher):
    """Artikelliste der Lagerverwaltung.

    items hält Snapshots als Dicts - direkt als data für eine
    RecycleView nutzbar (viewclass ItemRow). load() wird von der
    SessionViewModel aufgerufen: beim Betreten des StockScreens
    (Refresh-on-Enter) und nach jeder DB-Änderung am Bestand
    (Service-Events, siehe AGENTS.md).
    """

    items = ListProperty([])

    def __init__(self, service, stepper_vm, **kwargs):
        super().__init__(**kwargs)
        self.service = service
        self.stepper = stepper_vm

    def load(self):
        self.items = [{
            'item': item,
            'name': f"{item.brand} {item.flavor}".strip(),
            'price_text': convertCentsToString(item.price),
            'stock_text': str(item.inStock),
            'soldout': item.inStock < 1,
        } for item in self.service.all_items()]
