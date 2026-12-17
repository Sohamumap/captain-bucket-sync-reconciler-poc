"""Reconcile an object storage bucket with a search/RAG index.

The bucket is the source of truth. The index stores, per document, the object key, the
etag it was built from and the chunk ids. Comparing a fresh bucket listing with the index
gives an idempotent plan: add new objects, re-index changed ones (etag differs), delete
index entries whose object is gone, and skip unchanged ones. Applying the same plan twice
changes nothing, so a crashed sync can simply be re-run."""
import fnmatch


def plan(listing, index, include=("*",), exclude=(), max_bytes=50_000_000):
    """listing: {key: {"etag", "size"}}; index: {key: {"etag", "chunks"}}."""
    def wanted(k, meta):
        return any(fnmatch.fnmatch(k, p) for p in include) and not any(fnmatch.fnmatch(k, p) for p in exclude) and meta["size"] <= max_bytes
    ops = []
    for k, meta in sorted(listing.items()):
        if not wanted(k, meta):
            if k in index:
                ops.append(("delete", k, "now excluded by filters"))
            else:
                ops.append(("skip", k, "excluded" if meta["size"] <= max_bytes else "too large"))
            continue
        if k not in index:
            ops.append(("add", k, "new object"))
        elif index[k]["etag"] != meta["etag"]:
            ops.append(("update", k, "content changed"))
    for k in sorted(set(index) - set(listing)):
        ops.append(("delete", k, "object removed from bucket"))
    return ops


def apply(ops, listing, index, chunker):
    """Mutates index. Returns counts. Safe to re-run."""
    done = {"add": 0, "update": 0, "delete": 0}
    for op, k, _ in ops:
        if op in ("add", "update"):
            if index.get(k, {}).get("etag") == listing[k]["etag"]:
                continue  # already applied
            index[k] = {"etag": listing[k]["etag"], "chunks": chunker(k)}
            done[op] += 1
        elif op == "delete" and k in index:
            del index[k]
            done[op] += 1
    return done
