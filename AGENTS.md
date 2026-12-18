# MonsterPi – verbindliche Architektur-Regeln

## Kernanforderung: Die Datenbank ist die einzige Wahrheit (Single Source of Truth)

Die GUI darf keinen eigenen persistierten Zustand halten. Jeder Screen muss
jederzeit den aktuellen Stand der Datenbank zeigen. Das wird erzwungen durch:

1. **Alle Schreibzugriffe** laufen ausschließlich über `src/services/purchase.py`
   (`PurchaseService`). Nach jedem erfolgreichen Commit feuert der Service ein
   Change-Event (`on_items_changed` / `on_users_changed`).
2. **SessionViewModel ist der einzige Listener** auf diese Events (Datenfluss:
   Service -> Events -> SessionViewModel -> `load()` der Child-VMs -> Properties
   -> Views). Sie lädt die betroffenen ViewModels vollständig aus der Datenbank
   neu, niemals über Property-Patching einzelner Einträge. Ausnahme:
   `ItemListViewModel` aktualisiert bestehende `ItemViewModel`-Objekte per
   `refresh(item)` (damit BuyButton-/Checkout-Bindings stabil bleiben), liest
   die Werte aber ebenfalls frisch aus der DB.
3. **Refresh-on-Enter**: Beim Navigieren über `SessionViewModel.navigate_to()`
   lädt die Session die Daten des Ziel-Screens frisch aus der DB (deklaratives
   Mapping `_screen_loaders`: CheckoutScreen -> Items + Balance des aktuellen
   Users, StockScreen -> Lagerliste, BalanceScreen -> Userliste). Das gilt auch
   beim erneuten Betreten des bereits aktiven Screens. Dadurch werden externe
   DB-Änderungen (z. B. direkt per SQL) spätestens beim nächsten Screen-Wechsel
   sichtbar.

Verboten: GUI-seitiges Caching von DB-Werten über Screen-Wechsel oder
Änderungen hinaus (z. B. `soldout` nur einmalig beim Login setzen und nie
aktualisieren — das war der ursprüngliche Bug: grauer BuyButton nach
Admin-Bestandsänderung).

## GUI-Lebenszyklen

Views besitzen keinen eigenen Fachzustand. Beim initialen Binden und bei jedem
Rebind rendern sie sofort vollständig aus dem aktuellen ViewModel. Manuelle
Bindings werden über `helper.bindings.BindingGroup` gebündelt und mit
`dispose()` wieder gelöst. Beim Neuaufbau einer Liste werden alte Zeilen vor
dem Entfernen disposet. `CheckoutViewModel.is_open` wird aus `state` abgeleitet;
`logout()` setzt Checkout und Listen zurück.

## Threading

DB-Zugriffe und Event-Dispatchs immer im Kivy-Main-Thread ausführen.
RFID-Callbacks kommen aus einem Nebenthread (siehe `src/rfid/`) und müssen
via `Clock.schedule_once` in den Main-Thread marshallt werden (siehe `App.py`).

## Tests

Headless, ohne Fenster und ohne Postgres:
`env/Scripts/python.exe tests/<testdatei>.py` vom Repo-Root. Stepper-/Sync-Tests
binden die peewee-Modelle auf in-memory SQLite um (`test_db.bind(model.MODELS)`).
