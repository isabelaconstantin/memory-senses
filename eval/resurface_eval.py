#!/usr/bin/env python3
"""Resurface-only MVP eval.

The app does one thing: after a new entry, it shows up to K past entries
(quote + date). No labels, insights, counts, map or photos.

  python resurface_eval.py baseline --out out/resurface/baseline   # lexical floor
  python resurface_eval.py score    --run out/resurface/baseline   # score any run
  python resurface_eval.py show     --run out/resurface/baseline --persona dev --probe friend

A run is one file, resurface.json:
  {persona: {probe: {checkpoint: [entry_id, ...]}}}   # ranked, at most K, may be empty

Only entries dated <= the checkpoint's as_of may appear (load out/banks/... into
the app). Labels come from world.yaml relevance; no per-entry gold is needed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from trace_eval import ROOT, bank, expected_sets, lexical_mentions, load

PROBES = ("friend", "work", "hobby", "sunday", "offtopic")
K = 3


def cmd_baseline(args):
    world, personas = load()
    out = {}
    for pid, d in personas.items():
        out[pid] = {}
        for pr in PROBES:
            probe_ents = set(lexical_mentions(world, d["probes"][pr]))
            out[pid][pr] = {}
            for c in world["checkpoints"]:
                scored = [(len(probe_ents & set(lexical_mentions(world, e["text"]))), e["date"], e["id"])
                          for e in bank(d, c["as_of"])]
                scored = sorted((s for s in scored if s[0] > 0), reverse=True)  # most overlap, then most recent
                out[pid][pr][c["id"]] = [eid for _, _, eid in scored[:K]]
    path = Path(args.out) / "resurface.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2))
    print(f"wrote {path}")


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fmt(x):
    return "  -  " if x is None else f"{x:5.0%}"


def score_cells(world, personas, run):
    cells, leaks = [], []
    for pid, d in personas.items():
        for pr in PROBES:
            for c in world["checkpoints"]:
                got = run.get(pid, {}).get(pr, {}).get(c["id"])
                if got is None:
                    continue
                in_bank = {e["id"] for e in bank(d, c["as_of"])}
                must, nice, best = expected_sets(world, d, pr, c["as_of"])
                leaked = [i for i in got if i not in in_bank]
                leaks += [f"{pid}/{pr}/{c['id']}: {i} is not in the bank as of {c['as_of']}" for i in leaked]
                shown = got[:K]
                relevant = must | nice
                cells.append({
                    "persona": pid, "probe": pr, "checkpoint": c["id"],
                    # something worth seeing made the cut
                    "hit3": float(bool(set(shown) & must)) if must else None,
                    # the first thing shown is the calmer / resolving entry ("how did that one end?")
                    "best1": float(bool(shown) and shown[0] in best) if best else None,
                    # share of what was shown that has nothing to do with the new entry
                    "junk": (sum(i not in relevant for i in shown) / len(shown)) if shown else None,
                    # nothing relevant exists, so show nothing
                    "quiet": float(not shown) if not relevant else None,
                    "leaks": len(leaked),
                })
    return cells, leaks


def cmd_score(args):
    world, personas = load()
    run_dir = Path(args.run)
    cells, leaks = score_cells(world, personas, json.loads((run_dir / "resurface.json").read_text()))
    cols = ("hit3", "best1", "junk", "quiet")
    head = "| {} | Hit@3 | Best@1 | Junk | Quiet |\n|---|---|---|---|---|"
    lines = [f"# Resurface eval: {run_dir.name}\n", "Hit@3, Best@1, Quiet: higher is better. Junk: lower is better. Leaks must be 0.\n",
             "## By checkpoint\n", head.format("checkpoint")]
    for c in world["checkpoints"]:
        cs = [x for x in cells if x["checkpoint"] == c["id"]]
        lines.append(f"| {c['label']} | " + " | ".join(fmt(mean([x[k] for x in cs])) for k in cols) + " |")
    for key, values in (("persona", personas), ("probe", PROBES)):
        lines += [f"\n## By {key}\n", head.format(key)]
        for v in values:
            cs = [x for x in cells if x[key] == v]
            lines.append(f"| {v} | " + " | ".join(fmt(mean([x[k] for x in cs])) for k in cols) + " |")
    lines += ["\n## Leaks (must be zero)\n"] + ([f"- {l}" for l in leaks] or ["- none"])
    md = "\n".join(lines)
    (run_dir / "report.md").write_text(md)
    print(md)


def cmd_show(args):
    """Print what a run resurfaced for one probe across the month: the demo path, for a human 'oh' check."""
    world, personas = load()
    d = personas[args.persona]
    by_id = {e["id"]: e for e in d["entries"]}
    run = json.loads((Path(args.run) / "resurface.json").read_text())
    print(f"PROBE ({args.persona}/{args.probe}): {d['probes'][args.probe]}\n")
    for c in world["checkpoints"]:
        must, nice, best = expected_sets(world, d, args.probe, c["as_of"])
        print(f"--- {c['label']} ({len(bank(d, c['as_of']))} entries in bank)")
        got = run[args.persona][args.probe][c["id"]]
        if not got:
            print("    (nothing resurfaced)")
        for i in got:
            tag = "BEST" if i in best else "must" if i in must else "ok" if i in nice else "JUNK"
            print(f"    [{tag:>4}] {by_id[i]['date']}  {by_id[i]['text'][:110]}...")
        missed = sorted(best - set(got))
        if missed:
            print(f"    missed best: {missed}")
        print()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("baseline"); p.add_argument("--out", default=str(ROOT / "out" / "resurface" / "baseline"))
    p = sub.add_parser("score"); p.add_argument("--run", default=str(ROOT / "out" / "resurface" / "baseline"))
    p = sub.add_parser("show"); p.add_argument("--run", default=str(ROOT / "out" / "resurface" / "baseline"))
    p.add_argument("--persona", default="dev"); p.add_argument("--probe", default="friend")
    args = ap.parse_args()
    {"baseline": cmd_baseline, "score": cmd_score, "show": cmd_show}[args.cmd](args)


if __name__ == "__main__":
    main()
