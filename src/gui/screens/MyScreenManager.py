from kivy.uix.screenmanager import ScreenManager
from kivy.properties import ObjectProperty
from helper.bindings import BindingGroup


def _dispose_widget(widget):
    dispose = getattr(widget, 'dispose', None)
    if dispose is not None:
        dispose()
    for child in list(widget.children):
        _dispose_widget(child)


class MyScreenManager(ScreenManager):

    session = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        self._session_bindings = BindingGroup()
        self._ui_ready = False
        self._disposed = False
        self._pending_screen = None
        super().__init__(**kwargs)
        self._ui_ready = True
        self._bind_session()

    def on_session(self, instance, session):
        if self._ui_ready and not self._disposed:
            self._bind_session()

    def _bind_session(self):
        self._session_bindings.clear()
        session = self.session
        if session is None:
            self._pending_screen = None
            return
        self._session_bindings.replace([
            (session, 'active_screen', self._on_screen),
        ])
        self._on_screen(session, session.active_screen)

    def _on_screen(self, session, screen):
        if self._disposed or session is not self.session:
            return
        self.transition.direction = 'left' if screen in (
            'CheckoutScreen', 'AdminScreen', 'BalanceScreen', 'StockScreen'
        ) else 'right'
        if screen in self.screen_names:
            self.current = screen
            self._pending_screen = None
        else:
            self._pending_screen = screen

    def add_widget(self, widget):
        super().add_widget(widget)
        self._show_pending_screen()

    def _show_pending_screen(self):
        if self._pending_screen in self.screen_names:
            self.current = self._pending_screen
            self._pending_screen = None

    def dispose(self):
        self._disposed = True
        self._session_bindings.clear()
        for screen in list(self.screens):
            _dispose_widget(screen)
