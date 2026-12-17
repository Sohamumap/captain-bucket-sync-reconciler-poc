import json
from reconcile import plan, apply
s = json.load(open("data/state.json"))
listing, index = s["listing"], s["index"]
ops = plan(listing, index, include=("docs/*",), exclude=("*/legal/*",))
for op, k, why in ops:
    print(f"{op.upper():7} {k:30} {why}")
chunker = lambda k: max(1, listing[k]["size"] // 20000)
print("\nFirst run: ", apply(ops, listing, index, chunker))
print("Re-run:    ", apply(ops, listing, index, chunker), "(idempotent)")
print("Plan after:", [o for o in plan(listing, index, include=("docs/*",), exclude=("*/legal/*",)) if o[0] != "skip"] or "in sync")
