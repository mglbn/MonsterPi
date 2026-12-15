"""Regression-Test: GUI muss jederzeit der Datenbank entsprechen.

Kernanforderung aus AGENTS.md (Single Source of Truth DB):
1. Admin aendert Bestand in der Lagerverwaltung -> Kaufscreen (soldout /
   BuyButton) wird sofort per Change-Event aktualisiert, ohne Screen-Wechsel.
2. Zurueck auf den Kaufscreen nach Admin-Aenderung -> Refresh-on-Enter laedt
   Items + Balance frisch aus der DB (gemeldeter Bug: BuyButton blieb grau).
3. Externe DB-Aenderung ohne Event -> spaetestens beim Screen-Wechsel sichtbar.
4. Userverwaltung: adjust_balance aktualisiert die Userliste sofort; externe
   Balance-Aenderung wird beim Betreten des BalanceScreens sichtbar.

Nutzt den echten PurchaseService auf in-memory SQLite (kein Postgres noetig).

Ausfuehren: env/Scripts/python.exe tests/test_gui_db_sync.py
"""
import sys
sys.path.insert(0, 'src')

from peewee import SqliteDatabase

import model
from model import User, Item
import services.purchase
from services.purchase import PurchaseService
from viewmodels import SessionViewModel

# --- DB auf in-memory SQLite umlenken ---
test_db = SqliteDatabase(':memory:')
test_db.bind(model.MODELS)
services.purchase.db = test_db
test_db.connect()
test_db.create_tables(model.MODELS, safe=True)


def check(cond, msg):
    if not cond:
        print(f"FAIL: {msg}")
        sys.exit(1)
    print(f"ok  - {msg}")


user_admin = User.create(tag_id='1111', firstname='Admin', lastname='Eins',
                         text='', lastLogon=0, balance=500, dispo=-500, isAdmin=True)
user2 = User.create(tag_id='2222', firstname='Knapp', lastname='Zwei',
                    text='', lastLogon=0, balance=50, dispo=0, isAdmin=False)
item_a = Item.create(brand='Monster', flavor='Original', price=100, inStock=0, png=b'')
item_b = Item.create(brand='Monster', flavor='Mango', price=150, inStock=5, png=b'')

svc = PurchaseService()
session = SessionViewModel(svc, login_timeout=30, login_error_timeout=3)


def items_by_id():
    return {vm.item.id: vm for vm in session.items.items}


def stock_row(item_id):
    return next(r for r in session.stock.items if r['item'].id == item_id)


def user_row(tag_id):
    return next(u for u in session.admin.users if u['user'].tag_id == tag_id)


# 1. Login als Admin -> Kaufscreen zeigt DB-Stand (Original ausverkauft)
session.on_tag('1111')
check(session.active_screen == 'CheckoutScreen', "Login: auf CheckoutScreen")
check(items_by_id()[item_a.id].soldout, "Login: Bestand 0 -> soldout (BuyButton grau)")
check(session.balance == '5,00 €', "Login: Balance aus DB")

# 2. Admin erhoeht Bestand -> Change-Event aktualisiert Kaufscreen sofort
session.enter_admin()
session.show_admin(SessionViewModel.STOCK_SCREEN)
check(len(session.stock.items) == 2, "StockScreen: Liste beim Betreten geladen")
check(stock_row(item_a.id)['soldout'], "StockScreen: Original als ausverkauft markiert")
svc.adjust_stock(item_a, 10)
check(not items_by_id()[item_a.id].soldout, "adjust_stock: soldout sofort aufgehoben (Event)")
check(stock_row(item_a.id)['stock_text'] == '10', "adjust_stock: Stockliste sofort '10'")

# 3. Zurueck auf den Kaufscreen -> Refresh-on-Enter zeigt DB-Stand
session.back_to_admin_menu()
session.leave_admin()
check(session.active_screen == 'CheckoutScreen', "leave_admin: zurueck auf Kaufscreen")
check(not items_by_id()[item_a.id].soldout, "leave_admin: Bestand 10 sichtbar (BuyButton aktiv)")

# 4. Externe DB-Aenderungen ohne Event -> beim Screen-Wechsel sichtbar
Item.update(inStock=0).where(Item.id == item_a.id).execute()
User.update(balance=999).where(User.id == user_admin.id).execute()
session.enter_admin()
session.leave_admin()
check(items_by_id()[item_a.id].soldout, "externer Bestand=0: nach leave_admin wieder grau")
check(session.balance == '9,99 €', "externe Balance: Refresh-on-Enter laedt currentUser frisch")

# 5. Userverwaltung: adjust_balance aktualisiert die Userliste sofort
User.update(balance=500).where(User.id == user_admin.id).execute()
session.show_admin(SessionViewModel.BALANCE_SCREEN)
check(user_row('2222')['balance_text'] == '0,50 €', "BalanceScreen: Userliste beim Betreten geladen")
svc.adjust_balance(user2, 1000)
check(user_row('2222')['balance_text'] == '10,50 €', "adjust_balance: Userliste sofort aktualisiert")

# 6. Externe Balance-Aenderung -> beim Betreten des BalanceScreens sichtbar
User.update(balance=0).where(User.id == user2.id).execute()
session.back_to_admin_menu()
session.show_admin(SessionViewModel.BALANCE_SCREEN)
check(user_row('2222')['balance_text'] == '0,00 €', "externe Balance=0: BalanceScreen frisch geladen")

# 7. Kauf aktualisiert Bestand + Balance + Admin-Listen ueber Events
session.back_to_admin_menu()
session.leave_admin()
check(session.balance == '5,00 €', "leave_admin: Balance nach externem Reset frisch")
vm_b = items_by_id()[item_b.id]
session.select_item(vm_b)
session.on_tag('1111')
check(session.balance == '3,50 €', "Kauf: Balance frisch aus DB (500-150 Cent)")
check(items_by_id()[item_b.id].item.inStock == 4 and not items_by_id()[item_b.id].soldout,
      "Kauf: Bestand 5 -> 4 im Kaufscreen sichtbar")
check(stock_row(item_b.id)['stock_text'] == '4', "Kauf: Stockliste sofort aktualisiert")
check(user_row('1111')['balance_text'] == '3,50 €', "Kauf: Admin-Userliste sofort aktualisiert")

print("\nALLE GUI-DB-SYNC-TESTS BESTANDEN")
