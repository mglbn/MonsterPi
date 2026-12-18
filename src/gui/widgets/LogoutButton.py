from kivy.graphics import Color, RoundedRectangle
from kivy.properties import ObjectProperty
from gui.widgets.RoundedButton import RoundedButton
from helper.bindings import BindingGroup


class LogoutButton(RoundedButton):
    """Abmelde-Button mit Fortschrittsbalken, gebunden an SessionViewModel.logout_progress."""

    session = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        self._session_bindings = BindingGroup()
        self._ui_ready = False
        self._disposed = False
        super().__init__(**kwargs)

        with self.canvas.before:
            self.fill_color = Color(0.4, 0.1, 0.1, 1)
            self.fill_rect = RoundedRectangle(
                pos=self.pos,
                size=(0, self.height),
                radius=self.radius
            )

        self._ui_ready = True
        self._bind_session()

    def on_session(self, instance, session):
        if self._ui_ready and not self._disposed:
            self._bind_session()

    def _bind_session(self):
        self._session_bindings.clear()
        if self.session is not None:
            self._session_bindings.replace([
                (self.session, 'logout_progress', self._update_progress),
            ])
        self._update_progress()

    def _update_canvas(self, *_):
        super()._update_canvas()
        self._update_progress()

    def _update_progress(self, *_):
        if not self._ui_ready or self._disposed:
            return
        progress = self.session.logout_progress if self.session is not None else 0
        self.fill_rect.pos = self.pos
        self.fill_rect.size = (self.width * progress, self.height)

    def dispose(self):
        self._disposed = True
        self._session_bindings.clear()
        self.fill_rect.size = (0, self.height)
