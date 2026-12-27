"""SQLite-backed event store with idempotent ingest and queries."""

from .store import OpsStore

__all__ = ["OpsStore"]
