# Idempotent bucket-to-index sync reconciler

**An independent proof of concept for Captain, built by Soham Umap ([Narrator Systems](https://narrator.systems)).**

> I am not affiliated with Captain. I read your public site and launch post, worked out a problem I think you are likely to face as you grow, and built a small working answer to it. Everything here runs on made-up sample data. Nothing comes from your systems.

## What I understand you do

Captain connects a company's files in cloud storage to AI search and retrieval, keeping the index in step with the source files.

## The problem I think you face

Keeping a RAG index in sync with a bucket sounds simple until files get renamed, overwritten, deleted, or excluded by a new rule. Event-based sync misses events and drifts: deleted pricing PDFs keep showing up in answers, changed handbooks keep their old text, and a sync that crashes halfway leaves the index in an unknown state.

## What this proof of concept does

- Compares a fresh bucket listing (key, etag, size) with what the index holds for each document.
- Builds a plan: add new objects, update ones whose etag changed, delete entries whose object is gone or is now excluded, skip the rest.
- Applies include and exclude patterns and a size limit, so a 400 MB video or a legal folder never reaches the index.
- Applies the plan idempotently, so a crashed or repeated sync can simply run again and ends in the same state.

## How it works

```mermaid
flowchart TD
    LS[List bucket: key, etag, size] --> C{For each object}
    IX[(Index: key, etag, chunks)] --> C
    C --> W{Matches filters and size limit?}
    W -->|no, but indexed| D[DELETE from index]
    W -->|no| S[SKIP]
    W -->|yes| N{In index?}
    N -->|no| A[ADD]
    N -->|yes| E{Same etag?}
    E -->|no| U[UPDATE: re-chunk and re-embed]
    E -->|yes| OK[Unchanged]
    IX --> G{Indexed key missing from bucket?}
    G -->|yes| D
    A --> AP[Apply plan, idempotent]
    U --> AP
    D --> AP
```

## Architecture

```mermaid
flowchart LR
    BKT[(S3 / GCS bucket)] --> LIST[Listing]
    LIST --> REC[reconcile.plan]
    IDX[(Vector index metadata)] --> REC
    REC --> APP[reconcile.apply]
    APP --> EMB[Chunk + embed]
    EMB --> IDX
```

## Run it

Needs Python 3.10 or newer. No other packages are needed except `pytest` for the tests.

```bash
python3 demo.py          # runs the end-to-end demo on the sample data
python3 -m pytest -q     # runs the tests (4 passed)
```

## Demo output

```text
SKIP    docs/legal/nda-template.docx   excluded
UPDATE  docs/onboarding.md             content changed
ADD     docs/pricing-2026.pdf          new object
SKIP    media/launch-video.mp4         too large
SKIP    tmp/export-123.csv             excluded
DELETE  docs/pricing-2025.pdf          object removed from bucket
DELETE  tmp/export-099.csv             object removed from bucket

First run:  {'add': 1, 'update': 1, 'delete': 2}
Re-run:     {'add': 0, 'update': 0, 'delete': 0} (idempotent)
Plan after: in sync
```

## What's in the repo

| File | What it does |
|---|---|
| `reconcile.py` | Plan and idempotent apply |
| `data/state.json` | A mock bucket listing and index |
| `demo.py` | Plans, applies twice and confirms the index is in sync |
| `tests/` | Tests for planning, filters and idempotency |

## What I inferred, and the limits

I inferred this from Captain's public description of connecting cloud storage to AI retrieval. I don't know your index schema; etag comparison assumes single-part uploads or a stable checksum, and chunking is a stub.

This is a starting point, sized to show the approach in an afternoon's read, not a finished product. In a real engagement I would build it against your actual stack, data and edge cases.

## Work with me

I'm Soham Umap, founder of [Narrator Systems](https://narrator.systems). I build practical AI agents and automation, and I'd be glad to take this further with your team, whether that means hardening this idea, building something adjacent, or a written review of where your product could improve.

- Website: [narrator.systems](https://narrator.systems)
- GitHub: [@Sohamumap](https://github.com/Sohamumap)
