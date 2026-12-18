from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp


class RoundedButton(Button):
    """Dunkler, abgerundeter Button - das Basis-Design für alle Kiosk-Buttons."""

    COLOR_NORMAL = (.05, .05, .05, 1)
    COLOR_PRESSED = (.12, .12, .12, 1)
    COLOR_DISABLED = (.2, .2, .2, 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_color = (0, 0, 0, 0)
        self.background_normal = ''
        self.radius = [dp(12)]

        with self.canvas.before:
            self.bg_color = Color(*self._current_color())
            self.bg_rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=self.radius
            )

        self.bind(
            pos=self._update_canvas,
            size=self._update_canvas,
            state=self._update_color,
            disabled=self._update_color
        )

    def _current_color(self):
        if self.disabled:
            return self.COLOR_DISABLED
        if self.state == 'down':
            return self.COLOR_PRESSED
        return self.COLOR_NORMAL

    def _update_color(self, *_):
        self.bg_color.rgba = self._current_color()

    def _update_canvas(self, *_):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size
