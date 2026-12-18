"""Pytest fixtures with an in-memory async MongoDB stub for isolated API tests."""

from datetime import datetime, timezone
from typing import Any
import httpx
import pytest

from app.db import mongodb
from app.main import app


class _InsertResult:
    def __init__(self, inserted_id: Any = "id"):
        self.inserted_id = inserted_id


class _DeleteResult:
    def __init__(self, deleted_count: int):
        self.deleted_count = deleted_count


class _Cursor:
    def __init__(self, docs: list[dict]):
        self._docs = list(docs)

    def sort(self, field: str, direction: int):
        self._docs.sort(key=lambda d: d.get(field) or "", reverse=(direction < 0))
        return self

    def limit(self, n: int):
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length: int = 100) -> list[dict]:
        return [dict(d) for d in self._docs[:length]]


def _match(doc: dict, query: dict) -> bool:
    for k, v in query.items():
        if k == "$or":
            if not any(_match(doc, sub) for sub in v):
                return False
            continue
        val = doc.get(k)
        if isinstance(v, dict):
            if "$in" in v and val not in v["$in"]:
                return False
            if "$ne" in v and val == v["$ne"]:
                return False
            if "$regex" in v:
                import re

                flags = re.IGNORECASE if "i" in v.get("$options", "") else 0
                if not val or not re.search(v["$regex"], str(val), flags):
                    return False
        else:
            if val != v:
                return False
    return True


class FakeCollection:
    def __init__(self):
        self.docs: list[dict] = []

    async def create_index(self, *args, **kwargs):
        return "idx"

    async def find_one(self, query: dict, sort=None) -> dict | None:
        matches = [d for d in self.docs if _match(d, query)]
        if sort:
            field, direction = sort[0]
            matches.sort(key=lambda d: d.get(field) or "", reverse=(direction < 0))
        return dict(matches[0]) if matches else None

    def find(self, query: dict) -> _Cursor:
        return _Cursor([d for d in self.docs if _match(d, query)])

    async def count_documents(self, query: dict) -> int:
        return sum(1 for d in self.docs if _match(d, query))

    async def insert_one(self, doc: dict) -> _InsertResult:
        self.docs.append(dict(doc))
        return _InsertResult()

    async def update_one(self, query: dict, update: dict, upsert: bool = False):
        for d in self.docs:
            if _match(d, query):
                if "$set" in update:
                    d.update(update["$set"])
                if "$push" in update:
                    for pk, pv in update["$push"].items():
                        d.setdefault(pk, []).append(pv)
                return
        if upsert:
            new_doc = dict(query)
            if "$setOnInsert" in update:
                new_doc.update(update["$setOnInsert"])
            if "$set" in update:
                new_doc.update(update["$set"])
            if "$push" in update:
                for pk, pv in update["$push"].items():
                    new_doc.setdefault(pk, []).append(pv)
            self.docs.append(new_doc)

    async def find_one_and_update(
        self, query: dict, update: dict, return_document: bool = True
    ) -> dict | None:
        for d in self.docs:
            if _match(d, query):
                if "$set" in update:
                    d.update(update["$set"])
                return dict(d)
        return None

    async def delete_one(self, query: dict) -> _DeleteResult:
        for i, d in enumerate(self.docs):
            if _match(d, query):
                self.docs.pop(i)
                return _DeleteResult(1)
        return _DeleteResult(0)

    async def delete_many(self, query: dict) -> _DeleteResult:
        before = len(self.docs)
        self.docs = [d for d in self.docs if not _match(d, query)]
        return _DeleteResult(before - len(self.docs))

    def aggregate(self, pipeline: list[dict]) -> _Cursor:
        # Minimal aggregation support for analytics tests
        match_stage = next((p["$match"] for p in pipeline if "$match" in p), {})
        matched = [d for d in self.docs if _match(d, match_stage)]
        group_stage = next((p["$group"] for p in pipeline if "$group" in p), None)
        if not group_stage:
            return _Cursor(matched)
        id_expr = group_stage["_id"]
        buckets: dict[str, dict] = {}
        for d in matched:
            if isinstance(id_expr, str) and id_expr.startswith("$"):
                key = str(d.get(id_expr[1:], "Unknown"))
            elif isinstance(id_expr, dict) and "$dateToString" in id_expr:
                dt = d.get("reported_at")
                key = dt.strftime("%Y-%m") if isinstance(dt, datetime) else "2026-01"
            else:
                key = "all"
            b = buckets.setdefault(
                key,
                {
                    "_id": key,
                    "count": 0,
                    "resolved": 0,
                    "incidents": 0,
                    "repeats": 0,
                    "incidents_handled": 0,
                    "verified_fixes": 0,
                },
            )
            b["count"] += 1
            b["incidents"] += 1
            b["incidents_handled"] += 1
            if d.get("status") == "Resolved":
                b["resolved"] += 1
            if d.get("is_repeat_incident"):
                b["repeats"] += 1
            if d.get("outcome_succeeded") is True:
                b["verified_fixes"] += 1
        return _Cursor(list(buckets.values()))


class FakeDatabase:
    def __init__(self):
        self.users = FakeCollection()
        self.organizations = FakeCollection()
        self.equipment = FakeCollection()
        self.incidents = FakeCollection()
        self.memory_audit_logs = FakeCollection()
        self.learning_loops = FakeCollection()
        self.agent_sessions = FakeCollection()


@pytest.fixture()
def fake_db(monkeypatch):
    db = FakeDatabase()
    mongodb.mongo_manager.db = db
    mongodb.mongo_manager.client = None
    yield db
    mongodb.mongo_manager.db = None


@pytest.fixture()
async def client(fake_db):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        yield ac
