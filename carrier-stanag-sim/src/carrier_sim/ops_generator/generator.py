from __future__ import annotations

import random
import threading
from typing import Any, Callable

from ..ops_director import SortieDirector
from ..ops_store import OpsStore


class FakeEventGenerator:
    """Synthetic feed backed by coherent per-aircraft sortie cycles."""

    def __init__(self, store: OpsStore, seed: int = 7, rate: float = 2.0,
                 on_event: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.store = store
        self._rng = random.Random(seed)
        self.rate = max(0.1, min(20.0, float(rate)))
        self._on_event = on_event
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._director: SortieDirector | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, rate: float | None = None) -> None:
        if rate is not None:
            self.rate = max(0.1, min(20.0, float(rate)))
        if self.running:
            return
        self._director = SortieDirector(self.store, self._rng)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="fake-events", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None

    def director(self) -> SortieDirector:
        if self._director is None:
            self._director = SortieDirector(self.store, self._rng)
        return self._director

    def generate(self) -> dict[str, Any]:
        return self.director().next_event()

    def snapshot_entities(self) -> list[dict[str, Any]]:
        return self.director().snapshot_entities()

    def _run(self) -> None:
        while not self._stop.is_set():
            event = self.generate()
            processed = self.store.ingest(event)
            if self._on_event is not None:
                self._on_event(processed)
            self._stop.wait(1.0 / self.rate)
