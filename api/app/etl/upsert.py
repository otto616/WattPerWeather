"""Inserció idempotent: si la clau ja existeix, s'actualitza; mai es dupliquen files."""
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

_CHUNK = 500


def upsert(session: Session, model, rows: list[dict], key: list[str]) -> int:
    if not rows:
        return 0
    insert = pg_insert if session.get_bind().dialect.name == "postgresql" else sqlite_insert
    value_columns = [c for c in rows[0] if c not in key]
    for start in range(0, len(rows), _CHUNK):
        stmt = insert(model).values(rows[start:start + _CHUNK])
        if value_columns:
            stmt = stmt.on_conflict_do_update(
                index_elements=key, set_={c: stmt.excluded[c] for c in value_columns}
            )
        else:
            stmt = stmt.on_conflict_do_nothing(index_elements=key)
        session.execute(stmt)
    return len(rows)
