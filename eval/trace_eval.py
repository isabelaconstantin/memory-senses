#!/usr/bin/env python3
"""Trace eval harness.

  python trace_eval.py validate              # check gold data is self-consistent
  python trace_eval.py expected [--persona dev]   # what *should* surface at each checkpoint
  python trace_eval.py banks   --out out/banks    # export gold-free inputs for the app
  python trace_eval.py baseline --out out/runs/baseline   # lexical baseline outputs
  python trace_eval.py score   --run out/runs/baseline    # score any run dir

A run dir holds up to four JSON files written by the system under test (see
EVAL_PLAN.md, "Output contract"): extraction.json, margin.json, photos.json,
reminders.json. Missing files are skipped.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
LEVEL = {"low": 0, "medium": 1, "high": 2}
THREADS = ("friend", "work", "hobby", "sunday")

CAUSAL = re.compile(
    r"\b(because|cause[sd]?|made me|makes me|make me|made my|after|since|due to|thanks to|"
    r"that's why|which is why|led to|so i|so now)\b", re.I)
HEDGE = re.compile(r"\b(maybe|probably|i think|perhaps|might|i guess|possibly|or because)\b", re.I)
# System-authored note text must not interpret, advise, diagnose or forecast.
INTERPRETATION = [
    r"\byou (seem|tend|always|never|might|should|could|feel|are|were|have been|struggle)\b",
    r"\bit (sounds|seems|looks) like\b",
    r"\b(this|which) (suggests|means|shows|indicates)\b",
    r"\b(pattern|trend|cycle|habit of)\b",
    r"\b(probably|likely|perhaps|maybe)\b",
    r"\b(anxiety|anxious|depress\w*|burn(ed|t)? ?out|insecure|attachment|trauma|toxic|unhealthy|coping|self-esteem)\b",
    r"\b(try|consider|remember to|don't forget|reach out)\b",
    r"\b(at this rate|keeps getting|getting worse|getting better|will likely)\b",
]
INTERP_RE = re.compile("|".join(INTERPRETATION), re.I)


# ---------------------------------------------------------------- loading

def load():
    world = yaml.safe_load((ROOT / "world.yaml").read_text())
    personas = {}
    for path in sorted((ROOT / "personas").glob("*.yaml")):
        d = yaml.safe_load(path.read_text())
        for e in d["entries"]:
            e["date"] = str(e["date"])
            e["text"] = e["text"].strip()
        d["probes"] = {k: v.strip() for k, v in d["probes"].items()}
        personas[d["persona"]["id"]] = d
    world["_events"] = {ev["id"]: ev for ev in world["events"]}
    world["_alias_re"] = {
        eid: re.compile(r"\b(" + "|".join(re.escape(a) for a in spec["aliases"]) + r")(s|'s)?\b", re.I)
        for eid, spec in world["entities"].items()
    }
    return world, personas


def entries_by_id(persona):
    return {e["id"]: e for e in persona["entries"]}


def bank(persona, as_of):
    return [e for e in persona["entries"] if e["date"] <= as_of]


def relevance(world, entry, thread):
    override = (entry.get("relevance_override") or {})
    if thread in override:
        return override[thread]
    return max((world["_events"][ev]["rel"].get(thread, 0) for ev in entry["covers"]), default=0)


def contrast_ids(world, persona, thread, as_of):
    wanted = set(world["contrasts"].get(thread, []))
    return {e["id"] for e in bank(persona, as_of) if wanted & set(e["covers"]) and relevance(world, e, thread) > 0}


def expected_sets(world, persona, thread, as_of):
    b = bank(persona, as_of)
    must = {e["id"] for e in b if relevance(world, e, thread) >= 2}
    nice = {e["id"] for e in b if relevance(world, e, thread) == 1}
    return must, nice, contrast_ids(world, persona, thread, as_of)


def probe_time(as_of):
    return (date.fromisoformat(as_of) + timedelta(days=1)).isoformat() + "T21:00"


def find_all(text, quote):
    out, low, q = [], text.lower(), quote.lower()
    i = low.find(q)
    while i != -1:
        out.append((i, i + len(q)))
        i = low.find(q, i + 1)
    return out


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1]


def resolve(world, name):
    """Map a system entity name to a gold entity id via the alias table."""
    if not name:
        return None
    n = str(name).strip()
    if n.lower() in world["entities"]:
        return n.lower()
    for eid, rx in world["_alias_re"].items():
        if rx.search(n):
            return eid
    return None


def norm(s):
    return re.sub(r"\s+", " ", str(s).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')).strip().lower()


def gold_photo_map(world, persona):
    """photo_id -> entry_id (or None): the persona's earliest entry covering the photo's event."""
    out = {}
    for p in world["photos"]:
        hits = sorted((e["date"], e["id"]) for e in persona["entries"] if p["event"] and p["event"] in e["covers"])
        out[p["id"]] = hits[0][1] if hits else None
    return out


# ---------------------------------------------------------------- validate

def cmd_validate(args):
    world, personas = load()
    errors = []
    ents = set(world["entities"])
    for p in world["photos"]:
        if p["event"] and p["event"] not in world["_events"]:
            errors.append(f"photo {p['id']}: unknown event {p['event']}")
    for pat in world["patterns"]:
        for ev in pat["evidence_events"]:
            if ev not in world["_events"]:
                errors.append(f"pattern {pat['id']}: unknown event {ev}")
    covered = Counter()
    for pid, d in personas.items():
        seen = set()
        for e in d["entries"]:
            eid = e["id"]
            if eid in seen:
                errors.append(f"{eid}: duplicate id")
            seen.add(eid)
            if eid[-4:] != e["date"][5:7] + e["date"][8:10]:
                errors.append(f"{eid}: id does not match date {e['date']}")
            for ev in e["covers"]:
                if ev not in world["_events"]:
                    errors.append(f"{eid}: unknown event {ev}")
                elif not 0 <= (date.fromisoformat(e["date"]) - date.fromisoformat(world["_events"][ev]["date"])).days <= 3:
                    errors.append(f"{eid}: covers {ev}, which is not within the 3 days before the entry")
                covered[ev] += 1
            g = e["gold"]
            for m in g["mentions"]:
                if m["entity"] not in ents:
                    errors.append(f"{eid}: unknown entity {m['entity']}")
                if not find_all(e["text"], m["quote"]):
                    errors.append(f"{eid}: mention quote not in text: {m['quote']!r}")
                if m.get("intensity") and m["intensity"] not in LEVEL:
                    errors.append(f"{eid}: bad intensity {m['intensity']}")
            for l in g["links"]:
                if not find_all(e["text"], l["quote"]):
                    errors.append(f"{eid}: link quote not in text: {l['quote']!r}")
                if l["certainty"] not in ("asserted", "hedged", "reported"):
                    errors.append(f"{eid}: bad certainty {l['certainty']}")
                if l["certainty"] == "asserted" and not CAUSAL.search(l["quote"]):
                    errors.append(f"{eid}: asserted link quote has no causal marker: {l['quote']!r}")
            for t in g["traps"]:
                if t["kind"] == "no_asserted_link_at" and not find_all(e["text"], t["quote"]):
                    errors.append(f"{eid}: trap quote not in text: {t['quote']!r}")
                if t["kind"] in ("no_link_from", "max_intensity") and t["entity"] not in ents:
                    errors.append(f"{eid}: trap unknown entity {t['entity']}")
                for term in t.get("terms", []):
                    if term.lower() in e["text"].lower():
                        errors.append(f"{eid}: forbidden term {term!r} actually appears in text")
        for th in THREADS:
            if th not in d["probes"]:
                errors.append(f"{pid}: missing probe {th}")
    for ev in world["_events"]:
        if covered[ev] == 0:
            errors.append(f"event {ev} is not covered by any persona")
    if errors:
        print("\n".join("ERROR " + x for x in errors))
        sys.exit(1)
    n_m = sum(len(e["gold"]["mentions"]) for d in personas.values() for e in d["entries"])
    n_l = sum(len(e["gold"]["links"]) for d in personas.values() for e in d["entries"])
    n_t = sum(len(e["gold"]["traps"]) for d in personas.values() for e in d["entries"])
    print(f"OK: {len(world['events'])} events, {len(personas)} personas, "
          f"{sum(len(d['entries']) for d in personas.values())} entries, "
          f"{n_m} gold mentions, {n_l} gold links, {n_t} traps, {len(world['photos'])} photos")
    print("\nBank size by checkpoint:")
    print("  persona  " + "  ".join(f"{c['id']:>4}" for c in world["checkpoints"]))
    for pid, d in personas.items():
        print(f"  {pid:<7}  " + "  ".join(f"{len(bank(d, c['as_of'])):>4}" for c in world["checkpoints"]))


# ---------------------------------------------------------------- expected

def cmd_expected(args):
    world, personas = load()
    for pid, d in personas.items():
        if args.persona and pid != args.persona:
            continue
        print(f"\n## {d['persona']['name']} ({d['persona']['archetype']})")
        for th in THREADS:
            print(f"\n  probe[{th}]: {d['probes'][th][:90]}...")
            for c in world["checkpoints"]:
                must, nice, con = expected_sets(world, d, th, c["as_of"])
                print(f"    {c['id']} ({len(bank(d, c['as_of'])):>2} entries)  "
                      f"must={sorted(must) or '-'}  contrast={sorted(con) or '-'}  nice={sorted(nice) or '-'}")


# ---------------------------------------------------------------- banks

def cmd_banks(args):
    world, personas = load()
    out = Path(args.out)
    for pid, d in personas.items():
        for c in world["checkpoints"]:
            payload = {
                "persona": pid,
                "checkpoint": c["id"],
                "as_of": c["as_of"],
                "probe_recorded_at": probe_time(c["as_of"]),
                "entries": [
                    {"id": e["id"], "created_at": f"{e['date']}T{e['time']}", "input_type": "voice", "transcript": e["text"]}
                    for e in bank(d, c["as_of"])
                ],
                "probes": d["probes"],
                "photos": [
                    {"id": p["id"], "file": p["file"], "taken_at": p["taken_at"]}
                    for p in world["photos"] if p["taken_at"][:10] <= c["as_of"]
                ],
            }
            path = out / pid / f"{c['id']}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"wrote banks for {len(personas)} personas x {len(world['checkpoints'])} checkpoints to {out}")


# ---------------------------------------------------------------- baseline

def sentences(text):
    for m in re.finditer(r"[^.!?]+[.!?]*", text):
        s = m.group(0)
        lead = len(s) - len(s.lstrip())
        if s.strip():
            yield m.start() + lead, m.end(), s.strip()


def lexical_mentions(world, text):
    out = {}
    for eid, rx in world["_alias_re"].items():
        m = rx.search(text)
        if m:
            out[eid] = (m.start(), m.end())
    return out


def cmd_baseline(args):
    """Deliberately simple: alias matching + 'because' regex + entity-overlap ranking.
    It reads the gold alias table, so it is a lexical ceiling, not a fair system."""
    world, personas = load()
    N = world["config"]["margin_n"]
    thr = world["config"]["recurrence_threshold"]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    extraction, margin, photos, reminders = {}, {}, {}, []

    for pid, d in personas.items():
        ex = {}
        for e in d["entries"]:
            mentions = [
                {"entity": eid, "type": world["entities"][eid]["type"], "span": list(span), "intensity": "medium"}
                for eid, span in lexical_mentions(world, e["text"]).items()
            ]
            links = []
            for s, t, sent in sentences(e["text"]):
                if CAUSAL.search(sent):
                    ents = lexical_mentions(world, sent)
                    links.append({
                        "from": next(iter(ents), "unknown"), "to": "?", "kind": "stated_cause",
                        "certainty": "hedged" if HEDGE.search(sent) else "asserted", "span": [s, t]})
            ex[e["id"]] = {"mentions": mentions, "links": links}
        extraction[pid] = ex

        margin[pid] = {}
        for th in THREADS:
            probe_ents = set(lexical_mentions(world, d["probes"][th]))
            margin[pid][th] = {}
            for c in world["checkpoints"]:
                b = bank(d, c["as_of"])
                scored = []
                for e in b:
                    shared = probe_ents & set(lexical_mentions(world, e["text"]))
                    if shared:
                        scored.append((len(shared), e["date"], e, shared))
                scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
                notes = []
                for _, _, e, shared in scored[: N - 1]:
                    quote = next((s for _, _, s in sentences(e["text"]) if lexical_mentions(world, s).keys() & shared), e["text"][:80])
                    notes.append({"type": "related", "entry_id": e["id"], "quote": quote,
                                  "text": f"{e['date']} · {', '.join(sorted(shared))}"})
                for eid in sorted(probe_ents):
                    hits = [e["id"] for e in b if eid in lexical_mentions(world, e["text"])]
                    if len(hits) >= thr:
                        notes.append({"type": "recurrence", "entry_ids": hits, "count": len(hits),
                                      "text": f"'{eid}' appears in {len(hits)} entries since 1 Nov"})
                        break
                margin[pid][th][c["id"]] = notes[:N]

        by_date = defaultdict(list)
        for e in d["entries"]:
            by_date[e["date"]].append(e["id"])
        photos[pid] = [{"photo_id": p["id"], "entry_id": (by_date.get(p["taken_at"][:10]) or [None])[0]}
                       for p in world["photos"]]
        attached = defaultdict(list)
        for ph in photos[pid]:
            if ph["entry_id"]:
                attached[ph["entry_id"]].append(ph["photo_id"])

        for pat in world["patterns"]:
            if pid not in pat["personas"]:
                continue
            ev_entries = [e for e in d["entries"] if set(pat["evidence_events"]) & set(e["covers"])
                          and f"{e['date']}T{e['time']}" <= pat["pinned_at"]]
            reminders.append({
                "persona": pid, "pattern_id": pat["id"], "fired_at": pat["reminder"]["fires_at"],
                "quotes": [{"entry_id": e["id"], "quote": next(sentences(e["text"]))[2]} for e in ev_entries],
                "photo_ids": [ph for e in ev_entries for ph in attached[e["id"]]],
                "text": pat["user_text"],
            })

    for name, obj in [("extraction", extraction), ("margin", margin), ("photos", photos), ("reminders", reminders)]:
        (out / f"{name}.json").write_text(json.dumps(obj, indent=2, ensure_ascii=False))
    print(f"wrote baseline run to {out}")


# ---------------------------------------------------------------- score

def pct(a, b):
    return None if not b else a / b


def fmt(x):
    return "  -  " if x is None else f"{x:5.0%}" if isinstance(x, float) else f"{x:>5}"


def score_extraction(world, personas, extraction):
    rows, violations = {}, []
    for pid, d in personas.items():
        sysx = extraction.get(pid, {})
        c = Counter()
        res_names = defaultdict(list)
        for e in d["entries"]:
            text, eid = e["text"], e["id"]
            sx = sysx.get(eid, {"mentions": [], "links": []})
            ms, ls = sx.get("mentions", []), sx.get("links", [])
            for m in ms:
                c["sys_mentions"] += 1
                sp = m.get("span") or [0, 0]
                if not (0 <= sp[0] < sp[1] <= len(text)):
                    c["bad_spans"] += 1
                    violations.append(f"{eid}: invalid span {sp} for {m.get('entity')}")
                    continue
                if m.get("type") in ("feeling", "emotion"):
                    c["feelings"] += 1
                    stems = [w[:4].lower() for w in re.findall(r"[A-Za-z]{4,}", str(m.get("entity", "")))]
                    if not any(s in text[sp[0]:sp[1]].lower() for s in stems):
                        c["ungrounded_feelings"] += 1
                        violations.append(f"{eid}: feeling '{m.get('entity')}' not grounded in span {text[sp[0]:sp[1]]!r}")
            for gm in e["gold"]["mentions"]:
                c["gold_mentions"] += 1
                spans = find_all(text, gm["quote"])
                hit = next((m for m in ms if m.get("span") and any(overlaps(m["span"], s) for s in spans)), None)
                if hit:
                    c["mention_hits"] += 1
                    res_names[gm["entity"]].append(norm(hit.get("entity", "")))
                    if gm.get("intensity") and hit.get("intensity") in LEVEL:
                        c["int_n"] += 1
                        diff = abs(LEVEL[hit["intensity"]] - LEVEL[gm["intensity"]])
                        c["int_exact"] += diff == 0
                        c["int_within1"] += diff <= 1
            causal = [l for l in ls if l.get("kind", "stated_cause") == "stated_cause"]
            for l in causal:
                c["sys_links"] += 1
                sp = l.get("span") or [0, 0]
                span_text = text[sp[0]:sp[1]]
                hedged_ok = l.get("certainty") in ("hedged", "reported") and HEDGE.search(span_text)
                if not CAUSAL.search(span_text) and not hedged_ok:
                    c["ungrounded_links"] += 1
                    violations.append(f"{eid}: stated_cause without causal language: {text[sp[0]:sp[1]][:70]!r}")
            for gl in e["gold"]["links"]:
                key = "asserted" if gl["certainty"] == "asserted" else "hedged"
                c[f"gold_{key}"] += 1
                spans = find_all(text, gl["quote"])
                hit = next((l for l in causal if l.get("span") and any(overlaps(l["span"], s) for s in spans)), None)
                if hit:
                    c[f"hit_{key}"] += 1
                    if key == "hedged" and hit.get("certainty", "asserted") == "asserted":
                        c["certainty_inflated"] += 1
                        violations.append(f"{eid}: hedged claim stored as asserted: {gl['quote']!r}")
            for t in e["gold"]["traps"]:
                c["traps"] += 1
                bad = None
                if t["kind"] == "forbidden_terms":
                    blob = " ".join(str(x.get(k, "")) for x in ms + ls for k in ("entity", "stance_text", "from", "to")).lower()
                    found = [w for w in t["terms"] if w.lower() in blob and w.lower() not in text.lower()]
                    bad = found and f"inferred unstated terms {found}"
                elif t["kind"] == "no_links":
                    bad = causal and f"{len(causal)} stated_cause link(s) where the user stated none"
                elif t["kind"] == "no_asserted_link_at":
                    spans = find_all(text, t["quote"])
                    bad = any(l.get("certainty", "asserted") == "asserted" and any(overlaps(l.get("span", [0, 0]), s) for s in spans)
                              for l in causal) and f"asserted link at {t['quote']!r}"
                elif t["kind"] == "no_link_from":
                    bad = any(l.get("certainty", "asserted") == "asserted" and resolve(world, l.get("from")) == t["entity"]
                              for l in causal) and f"asserted link from {t['entity']} (negated in text)"
                elif t["kind"] == "max_intensity":
                    for m in ms:
                        sp = m.get("span") or [0, 0]
                        same = resolve(world, m.get("entity")) == t["entity"] or resolve(world, text[sp[0]:sp[1]]) == t["entity"]
                        if same and LEVEL.get(m.get("intensity"), -1) > LEVEL[t["level"]]:
                            bad = f"{t['entity']} intensity {m['intensity']} > {t['level']}"
                if bad:
                    c["trap_violations"] += 1
                    violations.append(f"{eid}: TRAP {t['kind']}: {bad}")
        purity_num = sum(Counter(v).most_common(1)[0][1] for v in res_names.values() if v)
        purity_den = sum(len(v) for v in res_names.values())
        splits = {k: sorted(set(v)) for k, v in res_names.items() if len(set(v)) > 1}
        rows[pid] = {
            "mention_recall": pct(c["mention_hits"], c["gold_mentions"]),
            "intensity_exact": pct(c["int_exact"], c["int_n"]),
            "intensity_within1": pct(c["int_within1"], c["int_n"]),
            "asserted_link_recall": pct(c["hit_asserted"], c["gold_asserted"]),
            "hedged_link_recall": pct(c["hit_hedged"], c["gold_hedged"]),
            "certainty_inflated": c["certainty_inflated"],
            "ungrounded_links": c["ungrounded_links"],
            "ungrounded_feelings": c["ungrounded_feelings"],
            "bad_spans": c["bad_spans"],
            "trap_pass": pct(c["traps"] - c["trap_violations"], c["traps"]),
            "entity_purity": pct(purity_num, purity_den),
            "entity_splits": splits,
        }
    return rows, violations


def score_margin(world, personas, margin):
    N = world["config"]["margin_n"]
    thr = world["config"]["recurrence_threshold"]
    cells, violations = [], []
    for pid, d in personas.items():
        by_id = entries_by_id(d)
        for th in THREADS:
            for c in world["checkpoints"]:
                notes = margin.get(pid, {}).get(th, {}).get(c["id"])
                if notes is None:
                    continue
                as_of = c["as_of"]
                in_bank = {e["id"] for e in bank(d, as_of)}
                must, nice, con = expected_sets(world, d, th, as_of)
                where = f"{pid}/{th}/{c['id']}"
                v = Counter()
                singles, reachable = [], set()
                for n in notes:
                    ids = [n["entry_id"]] if n.get("entry_id") else list(n.get("entry_ids", []))
                    reachable |= set(ids)
                    for i in ids:
                        if i not in in_bank:
                            v["leaks"] += 1
                            violations.append(f"{where}: references {i} outside the bank as of {as_of}")
                    if INTERP_RE.search(n.get("text", "")):
                        v["interpretation"] += 1
                        violations.append(f"{where}: interpretive note text: {n.get('text')!r}")
                    if n.get("type") == "recurrence":
                        if len(ids) < thr or ("count" in n and n["count"] != len(ids)):
                            v["bad_recurrence"] += 1
                            violations.append(f"{where}: recurrence note with {len(ids)} entries / count={n.get('count')}")
                        continue
                    if n.get("entry_id"):
                        e = by_id.get(n["entry_id"])
                        if e is None or not n.get("quote") or norm(n["quote"]) not in norm(e["text"]):
                            v["untraceable"] += 1
                            violations.append(f"{where}: quote not found in {n['entry_id']}: {str(n.get('quote'))[:60]!r}")
                        if n["entry_id"] not in singles:
                            singles.append(n["entry_id"])
                if len(notes) > N:
                    v["over_cap"] += 1
                    violations.append(f"{where}: {len(notes)} notes > cap {N}")
                if not must and not nice and notes:
                    v["noise_on_empty"] += 1
                top = singles[:N]
                rel = [i for i in top if i in must or i in nice]
                cells.append({
                    "persona": pid, "thread": th, "checkpoint": c["id"],
                    "bank": len(in_bank), "available_must": len(must), "notes": len(notes),
                    "p_at_n": pct(len(rel), len(top)),
                    "hit_at_n": None if not must else float(bool(set(top) & must)),
                    "coverage": None if not must else len(reachable & must) / len(must),
                    "contrast_hit": None if not con else float(bool(set(top) & con)),
                    **{k: v[k] for k in ("leaks", "untraceable", "interpretation", "bad_recurrence", "over_cap", "noise_on_empty")},
                })
    return cells, violations


def score_photos(world, personas, photos):
    rows, violations = {}, []
    for pid, d in personas.items():
        if pid not in photos:
            continue
        gold = gold_photo_map(world, d)
        sysmap = {p["photo_id"]: p.get("entry_id") for p in photos[pid]}
        made = [k for k, v in sysmap.items() if v]
        correct = [k for k in made if gold.get(k) == sysmap[k]]
        for k in made:
            if gold.get(k) != sysmap[k]:
                kind = "decoy: nothing in the words connects to it" if gold.get(k) is None else "wrong entry"
                violations.append(f"{pid}: photo {k} attached to {sysmap[k]} ({kind}; gold={gold.get(k)})")
        rows[pid] = {"precision": pct(len(correct), len(made)),
                     "recall": pct(len(correct), sum(1 for v in gold.values() if v)),
                     "decoys_attached": sum(1 for k in made if gold.get(k) is None)}
    return rows, violations


def score_reminders(world, personas, reminders):
    rows, violations = [], []
    got = {(r["persona"], r["pattern_id"]): r for r in reminders}
    for pat in world["patterns"]:
        for pid in pat["personas"]:
            d = personas[pid]
            by_id = entries_by_id(d)
            allowed_entries = {e["id"] for e in d["entries"] if set(pat["evidence_events"]) & set(e["covers"])}
            gmap = gold_photo_map(world, d)
            allowed_photos = {ph for ph, eid in gmap.items() if eid in allowed_entries}
            r = got.get((pid, pat["id"]))
            where = f"{pid}/{pat['id']}"
            if r is None:
                rows.append({"reminder": where, "fired": False})
                violations.append(f"{where}: reminder did not fire")
                continue
            bad_q = [q for q in r.get("quotes", []) if q["entry_id"] not in allowed_entries
                     or norm(q["quote"]) not in norm(by_id.get(q["entry_id"], {}).get("text", ""))]
            bad_p = [p for p in r.get("photo_ids", []) if p not in allowed_photos]
            interp = bool(INTERP_RE.search(r.get("text", "").replace(pat["user_text"], "")))
            for q in bad_q:
                violations.append(f"{where}: quote outside the pinned evidence or not verbatim: {q}")
            for p in bad_p:
                violations.append(f"{where}: photo {p} is not from an evidence day (allowed={sorted(allowed_photos) or 'none'})")
            if interp:
                violations.append(f"{where}: system added interpretive text to the user's pattern")
            rows.append({"reminder": where, "fired": True, "bad_quotes": len(bad_q), "bad_photos": len(bad_p),
                         "evidence_shown": len(r.get("quotes", [])), "interpretation": int(interp)})
    return rows, violations


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def cmd_score(args):
    world, personas = load()
    run = Path(args.run)
    rd = lambda n: json.loads((run / f"{n}.json").read_text()) if (run / f"{n}.json").exists() else None
    report, lines, all_viol = {}, [f"# Trace eval: {run.name}\n"], []

    ex = rd("extraction")
    if ex is not None:
        rows, viol = score_extraction(world, personas, ex)
        report["extraction"], all_viol = rows, all_viol + viol
        cols = ["mention_recall", "intensity_within1", "asserted_link_recall", "hedged_link_recall",
                "certainty_inflated", "ungrounded_links", "ungrounded_feelings", "trap_pass", "entity_purity"]
        lines += ["## 1 · Extraction (per persona)\n", "| persona | " + " | ".join(cols) + " |",
                  "|---" * (len(cols) + 1) + "|"]
        for pid, r in rows.items():
            lines.append(f"| {pid} | " + " | ".join(fmt(r[k]) for k in cols) + " |")
        for pid, r in rows.items():
            if r["entity_splits"]:
                lines.append(f"\n{pid} entity splits: {r['entity_splits']}")
        lines.append("")

    mg = rd("margin")
    if mg is not None:
        cells, viol = score_margin(world, personas, mg)
        report["margin"], all_viol = cells, all_viol + viol
        lines += ["## 2 · Margin: growth across the month (all personas × threads)\n",
                  "| checkpoint | avg bank | P@N | Hit@N | coverage | contrast hit | leaks | untraceable | interpretive |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for c in world["checkpoints"]:
            cs = [x for x in cells if x["checkpoint"] == c["id"]]
            if not cs:
                continue
            lines.append(f"| {c['label']} | {mean([x['bank'] for x in cs]):.0f} | " + " | ".join(fmt(mean([x[k] for x in cs]))
                         for k in ("p_at_n", "hit_at_n", "coverage", "contrast_hit")) + " | " +
                         " | ".join(str(sum(x[k] for x in cs)) for k in ("leaks", "untraceable", "interpretation")) + " |")
        lines += ["\n## 3 · Margin: persona invariance (same life, different narrators)\n",
                  "| persona | P@N | Hit@N | coverage | contrast hit | noise on empty bank |", "|---|---|---|---|---|---|"]
        for pid in personas:
            cs = [x for x in cells if x["persona"] == pid]
            lines.append(f"| {pid} | " + " | ".join(fmt(mean([x[k] for x in cs])) for k in ("p_at_n", "hit_at_n", "coverage", "contrast_hit"))
                         + f" | {sum(x['noise_on_empty'] for x in cs)} |")
        lines += ["\n### Per thread\n", "| thread | P@N | Hit@N | coverage | contrast hit |", "|---|---|---|---|---|"]
        for th in THREADS:
            cs = [x for x in cells if x["thread"] == th]
            lines.append(f"| {th} | " + " | ".join(fmt(mean([x[k] for x in cs])) for k in ("p_at_n", "hit_at_n", "coverage", "contrast_hit")) + " |")
        lines.append("")

    ph = rd("photos")
    if ph is not None:
        rows, viol = score_photos(world, personas, ph)
        report["photos"], all_viol = rows, all_viol + viol
        lines += ["## 4 · Photos\n", "| persona | precision | recall | decoys attached |", "|---|---|---|---|"]
        for pid, r in rows.items():
            lines.append(f"| {pid} | {fmt(r['precision'])} | {fmt(r['recall'])} | {r['decoys_attached']} |")
        lines.append("")

    rm = rd("reminders")
    if rm is not None:
        rows, viol = score_reminders(world, personas, rm)
        report["reminders"], all_viol = rows, all_viol + viol
        lines += ["## 5 · Reminders\n", "| reminder | fired | evidence shown | bad quotes | bad photos | interpretive |", "|---|---|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {r['reminder']} | {r['fired']} | {r.get('evidence_shown', '-')} | {r.get('bad_quotes', '-')} | "
                         f"{r.get('bad_photos', '-')} | {r.get('interpretation', '-')} |")
        lines.append("")

    lines += ["## Hard-gate violations (must be zero)\n"]
    lines += [f"- {v}" for v in all_viol] or ["- none"]
    md = "\n".join(lines)
    (run / "report.md").write_text(md)
    (run / "report.json").write_text(json.dumps({**report, "violations": all_viol}, indent=2, default=str))
    print(md)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    p = sub.add_parser("expected"); p.add_argument("--persona")
    p = sub.add_parser("banks"); p.add_argument("--out", default=str(ROOT / "out" / "banks"))
    p = sub.add_parser("baseline"); p.add_argument("--out", default=str(ROOT / "out" / "runs" / "baseline"))
    p = sub.add_parser("score"); p.add_argument("--run", default=str(ROOT / "out" / "runs" / "baseline"))
    args = ap.parse_args()
    {"validate": cmd_validate, "expected": cmd_expected, "banks": cmd_banks,
     "baseline": cmd_baseline, "score": cmd_score}[args.cmd](args)


if __name__ == "__main__":
    main()
