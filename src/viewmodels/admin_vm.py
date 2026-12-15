from kivy.event import EventDispatcher
from kivy.properties import ListProperty
from helper import convertCentsToString


class AdminViewModel(EventDispatcher):
    """Userliste im AdminScreen.

    users hält Snapshots als Dicts - direkt als data für eine
    RecycleView nutzbar (viewclass UserRow). load() wird von der
    SessionViewModel aufgerufen: beim Betreten des BalanceScreens
    (Refresh-on-Enter) und nach jeder DB-Änderung an Usern
    (Service-Events, siehe AGENTS.md).
    """

    users = ListProperty([])

    def __init__(self, service, stepper_vm, **kwargs):
        super().__init__(**kwargs)
        self.service = service
        self.stepper = stepper_vm

    def load(self):
        self.users = [{
            'user': user,
            'name': f"{user.firstname} {user.lastname}".strip() or user.tag_id,
            'balance_text': convertCentsToString(user.balance),
            'balance_negative': user.balance < 0,
        } for user in self.service.all_users()]
