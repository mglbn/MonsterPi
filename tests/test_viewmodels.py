"""Headless-Tests für die ViewModels (kein Fenster, keine DB nötig).

Ausführen: env/Scripts/python.exe tests/test_viewmodels.py
"""
import sys
import time

sys.path.insert(0, 'src')

from kivy.event import EventDispatcher

from viewmodels import SessionViewModel
from viewmodels.checkout_vm import CheckoutViewModel


class FakeItem:
    def __init__(self, i, price=100, inStock=5):
        self.id = i
        self.brand = 'b'
        self.flavor = f'F{i}'
        self.price = price
        self.inStock = inStock
        self.png = b'png'
    def __repr__(self):
        return f'FakeItem({self.id})'


class FakeUser:
    def __init__(self, tid, balance=500, dispo=-500, isAdmin=False):
        self.id = int(tid)
        self.tag_id = tid
        self.firstname = 'User' + tid
        self.lastname = 'l'
        self.text = ''
        self.lastLogon = 0
        self.balance = balance
        self.dispo = dispo
        self.isAdmin = isAdmin
    def __repr__(self):
        return f'FakeUser({self.tag_id})'


class FakeService(EventDispatcher):
    """In-Memory-Fassade der PurchaseService-API (inkl. Change-Events)."""
    __events__ = ('on_items_changed', 'on_users_changed')
    def on_items_changed(self):
        pass

    def on_users_changed(self):
        pass

    def __init__(self):
        super().__init__()
        self.users = {'1111': FakeUser('1111', isAdmin=True), '2222': FakeUser('2222', balance=50)}
        self.items = [FakeItem(1), FakeItem(2, inStock=1)]
        self.currentUser = None
        self.selectedItem = None

    def login(self, tag_id):
        self.currentUser = None
        self.selectedItem = None
        self.currentUser = self.users.get(tag_id)
        if self.currentUser:
            self.currentUser.lastLogon = time.time()
        return self.currentUser

    def logout(self):
        self.currentUser = None
        self.selectedItem = None

    def select_item(self, item):
        ok = (self.currentUser.balance - item.price) >= self.currentUser.dispo
        self.selectedItem = item if ok else None
        return ok

    def pay(self, tag_id):
        item = self.selectedItem
        if item is None or item.inStock <= 0:
            return False
        ok = (self.currentUser.balance - item.price) >= self.currentUser.dispo
        if not ok:
            return False
        self.currentUser.balance -= item.price
        item.inStock -= 1
        self.selectedItem = None
        self.dispatch('on_items_changed')
        self.dispatch('on_users_changed')
        return True

    def reload_current_user(self):
        return self.currentUser

    def items_for_user(self, user):
        return list(self.items)

    def all_items(self):
        return list(self.items)

    def all_users(self):
        return list(self.users.values())


def check(cond, msg):
    if not cond:
        print(f"FAIL: {msg}")
        sys.exit(1)
    print(f"ok  - {msg}")


svc = FakeService()
session = SessionViewModel(svc, login_timeout=30, login_error_timeout=3)
checkout = session.checkout
items = session.items

# 1. Unbekannter Chip -> Fehleranzeige auf dem LoginScreen
session.on_tag('9999')
check(session.active_screen == 'LoginScreen', "unbekannter Tag: bleibt auf LoginScreen")
check(session.greet == 'Fehler bei Chip: 9999', "unbekannter Tag: Fehleranzeige")
check(tuple(session.greet_color) == (1, 0, 0, 1), "unbekannter Tag: Fehlerfarbe rot")

# 2. Login bekannter Chip -> CheckoutScreen, Daten und Items geladen
session.on_tag('1111')
check(session.active_screen == 'CheckoutScreen', "Login: Screenwechsel zu CheckoutScreen")
check(session.user_logged_in, "Login: user_logged_in gesetzt")
check(session.username == 'User1111', "Login: Username angezeigt")
check(svc.users['1111'].lastLogon > 0, "Login: lastLogon festgehalten")
check(session.user_is_admin, "Login: Admin-Flag übernommen")
session.enter_admin()
check(session.active_screen == 'AdminScreen', "Admin: Wechsel auf AdminScreen")
session.leave_admin()
check(session.active_screen == 'CheckoutScreen', "Admin: zurück zum CheckoutScreen")
check(session.balance == '5,00 €', "Login: Balance formatiert")
check(len(items.items) == 2, "Login: Items geladen")
check(checkout.state == 'hidden' and not checkout.is_open, "Login: Checkout-Dialog zu")

# 3. Artikel ohne Betätigung: Balance negativ -> no_funds
session.on_tag('2222')
check(session.username == 'User2222', "Tag-Wechsel: neuer User eingeloggt")
check(not session.user_is_admin, "Tag-Wechsel: Nicht-Admin ohne Admin-Flag")
session.enter_admin()
check(session.active_screen == 'CheckoutScreen', "Nicht-Admin: kein Wechsel auf AdminScreen")
item2 = items.items[1]
item2.item.price = 100
svc.currentUser.dispo = 0
session.select_item(item2)
check(checkout.state == 'no_funds', "Auswahl: no_funds bei zu wenig Guthaben")
check(checkout.is_open, "Auswahl: Dialog offen")
session.on_tag('2222')
check(checkout.state == 'no_funds', "Bezahlversuch ohne Auswahl ändert nichts")
checkout.close()
check(checkout.state == 'hidden' and not checkout.is_open, "close: Dialog wieder zu")
svc.currentUser.dispo = -500

# 4. Normaler Kauf -> thanks, Balance aktualisiert
session.on_tag('1111')
item1 = items.items[0]
session.select_item(item1)
check(checkout.state == 'confirm', "Auswahl: confirm bei ausreichendem Guthaben")
check(checkout.title == 'F1 - 1,00 €', "Auswahl: Titel mit Preis")
session.on_tag('1111')
check(checkout.state == 'thanks', "Bezahlung: thanks nach Kauf")
check(session.balance == '4,00 €', "Bezahlung: Balance aktualisiert")
check(not item1.soldout, "Bezahlung: Bestand 5 -> 4, nicht ausverkauft")

# Kauf des letzten Stücks -> soldout
item2 = items.items[1]
session.select_item(item2)
session.on_tag('1111')
check(item2.soldout, "Bezahlung: soldout nach letztem Stück (Bestand 1 -> 0)")

# 5. Anderer Chip während 'thanks' -> Logout + neuer Login, Dialog zu
session.on_tag('2222')
check(checkout.state == 'hidden', "Tag-Wechsel: Checkout-Dialog geschlossen")
check(session.username == 'User2222', "Tag-Wechsel: zweiter User aktiv")
check(svc.currentUser.tag_id == '2222', "Tag-Wechsel: Service-User gewechselt")

# 6. Expliziter Logout -> LoginScreen, Service leer
session.logout()
check(session.active_screen == 'LoginScreen', "Logout: zurück auf LoginScreen")
check(not session.user_logged_in, "Logout: user_logged_in gelöscht")
check(not session.user_is_admin, "Logout: Admin-Flag gelöscht")
check(svc.currentUser is None, "Logout: Service-User entfernt")
check(session.username == 'UNBEKANNT', "Logout: Anzeige zurückgesetzt")
check(session.balance == '0,00 €', "Logout: Balance zurückgesetzt")

session.on_tag('1111')
session.select_item(items.items[0])
check(svc.selectedItem is not None, "Vor Dialogabbruch: Artikel ist ausgewählt")
session.checkout.close()
check(svc.selectedItem is None, "Dialogabbruch: Artikelauswahl wird verworfen")
session.enter_admin()
load_count = 0
original_admin_load = session._screen_loaders[SessionViewModel.BALANCE_SCREEN]

def counted_admin_load():
    global load_count
    load_count += 1
    original_admin_load()

session._screen_loaders[SessionViewModel.BALANCE_SCREEN] = counted_admin_load
session.show_admin(SessionViewModel.BALANCE_SCREEN)
session.show_admin(SessionViewModel.BALANCE_SCREEN)
check(load_count == 2, "Navigation: auch erneutes Betreten desselben Screens lädt frisch")
session.show_admin(SessionViewModel.STOCK_SCREEN)
check(len(items.items) > 0 and len(session.admin.users) > 0 and len(session.stock.items) > 0,
      "Vor Logout: Listen sind befüllt")
session.logout()
check(len(items.items) == 0, "Logout: Artikelliste wird freigegeben")
check(len(session.admin.users) == 0, "Logout: Userliste wird freigegeben")
check(len(session.stock.items) == 0, "Logout: Lagerliste wird freigegeben")

print("\nALLE VM-TESTS BESTANDEN")
