"""
Database layer for fastener-selector.

All engineering reference data (standards, materials, thread geometry, corrosion
tables, temperature factors) are stored in a SQLite database and accessed through
the repository module.  The database is seeded automatically on first access.

Public interface
----------------
    from fastener_selector.db import get_connection

Internal modules
----------------
    connection  -- singleton SQLite connection and DB-path resolution
    schema      -- CREATE TABLE statements executed once at startup
    seed        -- INSERT statements that populate all reference tables
    repository  -- query functions consumed by the rest of the application
"""

from fastener_selector.db.connection import get_connection as get_connection

__all__ = ["get_connection"]
