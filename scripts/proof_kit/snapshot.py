from collections.abc import Sequence
from typing import Any, Literal

Row = dict[str, Any]
Table = Literal["personal_library", "proposals"]

PRIMARY_KEYS: dict[Table, tuple[str, ...]] = {
    "personal_library": ("listener_id", "album_id"),
    "proposals": ("id",),
}


def snapshot_query(table: Table) -> str:
    """La tabla entera, de todos los Oyentes. `xmin` cambia con cada escritura, aunque los valores queden iguales."""
    return f"SELECT xmin::text AS row_version, {table}.* FROM {table}"


def changed_rows(table: Table, before: Sequence[Row], after: Sequence[Row]) -> int:
    """Cuántas filas se agregaron, se modificaron o se borraron."""
    old, new = by_primary_key(table, before), by_primary_key(table, after)
    return sum(old.get(key) != new.get(key) for key in old.keys() | new.keys())


def by_primary_key(table: Table, rows: Sequence[Row]) -> dict[tuple[Any, ...], Row]:
    return {tuple(row[column] for column in PRIMARY_KEYS[table]): row for row in rows}
