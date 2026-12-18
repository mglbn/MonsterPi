class BindingGroup:
    def __init__(self):
        self._bindings = []

    def replace(self, bindings):
        self.clear()
        for source, property_name, callback in bindings:
            if source is None:
                continue
            source.bind(**{property_name: callback})
            self._bindings.append((source, property_name, callback))

    def clear(self):
        bindings = self._bindings
        self._bindings = []
        for source, property_name, callback in reversed(bindings):
            source.unbind(**{property_name: callback})
