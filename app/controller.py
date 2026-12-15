"""One controller is shared by the window and all module frames."""
from collections.abc import Callable

from core.app_state import AppState
from core.contracts import ReferenceServiceInterface
from core.models import Reference


class AppController:
    def __init__(self, references: ReferenceServiceInterface):
        self.references = references
        self.state = AppState()
        self._listeners: list[Callable[[], None]] = []

    def subscribe(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        def unsubscribe() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)
        return unsubscribe

    def _notify(self) -> None:
        for listener in tuple(self._listeners):
            listener()

    def selected_reference(self) -> Reference | None:
        if self.state.selected_reference_id is None:
            return None
        return self.references.get(self.state.selected_reference_id)

    def on_reference_selected(self, reference_id: int | None) -> None:
        if reference_id is not None and self.references.get(reference_id) is None:
            reference_id = None
        self.state.selected_reference_id = reference_id
        self._notify()

    def on_reference_changed(self) -> None:
        if self.selected_reference() is None:
            self.state.selected_reference_id = None
        self._notify()

    def on_library_changed(self) -> None:
        self._notify()
