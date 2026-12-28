"""Private, bounded inventory of the full input, including rows later excluded."""
from collections import Counter
import hmac
import json

from .contracts import IntakeError


class Inventory:
    def __init__(self, db, seed):
        self.db = db
        self.seed = hmac.digest(seed, b"clinical-binding-v1", "sha256")
        self.batch = Counter()
        db.execute("""CREATE TABLE binding_inventory (
            role TEXT, code BLOB, binding BLOB, rows INTEGER NOT NULL,
            PRIMARY KEY(role, code, binding)) WITHOUT ROWID""")

    def count(self, role, code, system, label, kind, unit):
        # Bound both count and key size. Only keyed fingerprints survive in the artifact.
        key = role, code, system, label, kind, unit
        if sum(map(len, key)) > 512:
            self._write([(key, 1)])
            return
        self.batch[key] += 1
        if len(self.batch) >= 2048:
            self.flush()

    def _write(self, entries):
        def rows():
            for fields, count in entries:
                role, code = fields[:2]
                binding = hmac.digest(self.seed, json.dumps(fields).encode(), "sha256")
                code_key = hmac.digest(self.seed, code.encode(), "sha256") if code else b""
                yield role, code_key, binding, count
        self.db.executemany(
            "INSERT INTO binding_inventory VALUES (?,?,?,?) "
            "ON CONFLICT(role,code,binding) DO UPDATE SET rows=rows+excluded.rows", rows(),
        )

    def flush(self):
        self._write(self.batch.items())
        self.batch.clear()

    def summary(self, role, expected):
        self.flush()
        total, codes, bindings = self.db.execute(
            "SELECT coalesce(sum(rows),0), count(distinct nullif(code,x'')), count(*) "
            "FROM binding_inventory WHERE role=?", (role,),
        ).fetchone()
        if expected != total:
            raise IntakeError("inventory_reconciliation")
        return {"rows": total, "codes": codes, "bindings": bindings}
