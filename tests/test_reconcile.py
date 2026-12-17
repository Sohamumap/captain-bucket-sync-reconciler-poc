from reconcile import plan, apply
L = {"a": {"etag": "1", "size": 10}, "b": {"etag": "2", "size": 10}, "big": {"etag": "9", "size": 10**9}}
I = {"a": {"etag": "1", "chunks": 1}, "b": {"etag": "old", "chunks": 1}, "gone": {"etag": "x", "chunks": 1}}

def kinds(ops):
    return {k: op for op, k, _ in ops}

def test_plan():
    k = kinds(plan(L, I))
    assert "a" not in k and k["b"] == "update" and k["gone"] == "delete" and k["big"] == "skip"

def test_exclusion_removes_indexed():
    assert kinds(plan(L, I, exclude=("a",)))["a"] == "delete"

def test_apply_idempotent():
    idx = {k: dict(v) for k, v in I.items()}
    ops = plan(L, idx)
    first = apply(ops, L, idx, lambda k: 1)
    second = apply(ops, L, idx, lambda k: 1)
    assert first == {"add": 0, "update": 1, "delete": 1} and second == {"add": 0, "update": 0, "delete": 0}

def test_in_sync_after():
    idx = {k: dict(v) for k, v in I.items()}
    apply(plan(L, idx), L, idx, lambda k: 1)
    assert [o for o in plan(L, idx) if o[0] != "skip"] == []
