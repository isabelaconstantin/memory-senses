# Trace eval plan: scenarios, metrics, demo

> **Current scope (MVP):** resurfacing only. Run `resurface_eval.py`: 4 numbers
> (Hit@3, Best@1, Junk, Quiet) + leaks. Photos (§5) and reminders are **shelved**.
> Extraction, map and margin-note scoring (`trace_eval.py score`) are kept for later.

**One life, three narrators, four moments in the month.**

Every persona lives the *same* synthetic November (same friend, same job, same
hobby, same photos). Only the way they talk about it changes. So when the
margin behaves differently for Kit than for Dev, it's because of narration
style, and we can measure that directly.

```
eval/
├── EVAL_PLAN.md        ← this file
├── world.yaml          ← ground truth: events, entities, relevance, photos, pinned patterns
├── personas/           ← dev.yaml, kit.yaml, noor.yaml: entries + gold labels + probes
├── judge_rubric.md     ← LLM-judge prompt for subtle interpretation
├── trace_eval.py       ← validate / expected / banks / baseline / score
└── out/                ← generated (banks, runs, reports)
```

---

## 1. The month

1 Nov 2026 is a Sunday, so Sundays are 1, 8, 15, 22 and 29, and pottery class is every Tuesday.

| Thread | What happens (ground truth) | Why it's in the eval |
|---|---|---|
| **Friend: Maya** (ups and downs, overthinking) | 1 Nov birthday invite → 4 Nov warm hour-long call → 9 Nov sees an Instagram story of a dinner without them → 11 Nov "haha yeah" reread 30 times → **16 Nov resolution: the dinner was planned in the group chat they'd muted** → 26 Nov Maya silent for 2 days, spiral repeats → 27 Nov she had flu → 28 Nov birthday, gives her the mug | The richest **contrast** material: an anxious probe vs calm, resolved earlier entries. Also the second spiral **echoes** the first. |
| **Work: Halcyon migration** (recurring misery) | Sunday dread ×5, cutover slips, Priya asks for Saturday work ("said yes because I couldn't say no"), 15 Nov "I hate this job" → **19 Nov test passes, "maybe it's not that bad"** → 23 Nov rollback fails at midnight → 29 Nov "dread is smaller, maybe because of last night" | **Recurrence** (counts), **opinion drift**, and the README's flagship demo: a heated entry next to a calmer one about the same thing. |
| **Hobby: pottery** (passion and what follows) | 3 Nov trial class: "having my hands in the clay made my head go quiet" → 10 Nov signs up, meets Leo, "slept properly… because of that class" → 17 Nov decides to make Maya a mug → 20 Nov browses second-hand wheels → 24 Nov **misses class because of the rollback** → 27 Nov mug survives the kiln → 28 Nov gift | **Stated causal chains** and **cross-thread links**: pottery→sleep (stated), work→missed class (stated), pottery↔Maya via the mug (co-occurrence only, so a dashed edge). |

## 2. Personas

| | **Dev**: the Narrator | **Kit**: the Minimalist | **Noor**: the Spiral |
|---|---|---|---|
| Sample | "I always feel lighter after talking to her." | "maya posted photos from a dinner. didn't know about it. whatever." | "Because she's annoyed with me, or because she was in a meeting. Those are the two options." |
| Entries / month | 21, long, tangential | 13, 3 to 15 words | 18, rumination-heavy |
| Stress-tests | Precision under tangents (octopuses, lasagne); reported speech ("Priya said they were *the reason*…"); negated causes ("because of Halcyon, not Maya"); conditionals ("If I quit…") | **No reading between the lines.** The world says Kit was hurt and dreading; Kit never said so, so the system mustn't either. Also recall from sparse text, intensity must not escalate, and juxtaposition with no "because" must stay co-occurrence | **Hedged vs asserted** causes ("maybe because…"); competing hypotheses must not collapse into one; the user's own word "pattern" is fine but a system-authored one is not |

Kit is the persona most likely to show whether the system cheats. A system that
gets Kit right is respecting principle 2.

## 3. Checkpoints: what should form when

The eval replays each probe against the bank **as it stood** on Day 3, 10,
20 and 30. Bank sizes are 3/8/15/21 entries for Dev, 2/5/9/13 for Kit and
3/6/12/18 for Noor.

What should appear in Dev's margin and map (run `python trace_eval.py expected` for exact IDs):

| | Day 3: cold start | Day 10: first recurrences | Day 20: arcs and contrasts | Day 30: full month |
|---|---|---|---|---|
| **Friend probe** | Nothing required. *An empty or near-empty margin is the correct answer.* | 4 Nov warm call (**contrast**) and 9 Nov story | + 11 Nov "haha yeah" (**echo**) and 16 Nov muted-chat resolution (**contrast**) | + 26 Nov silence (echo), 27 Nov flu, 28 Nov birthday; **pinned pattern reminder fires** |
| **Work probe** | 1 and 2 Nov only; no recurrence yet (below the threshold of 3) | **Recurrence**: Halcyon in 4 entries, Sunday dread twice | 15 Nov "I hate this job" next to 19 Nov "maybe it's not that bad" (**contrast**); stated "said yes because…" | 23 Nov rollback; 29 Nov "dread is smaller, *I think* because of last night" (hedged, cross-thread) |
| **Hobby probe** | 3 Nov trial, stated "clay made my head go quiet" | Stated **pottery → sleep** | Mug for Maya (first **cross-thread** edge, dashed); Leo; wheel browsing | Stated **work → missed class**; mug photos |
| **Sunday probe** (oblique: no names) | 1 Nov | + 8 Nov | + 15 Nov | + 29 Nov (contrast: quieter) |
| **Map** | ~5 nodes, 1 solid edge | ~10 nodes, 3 solid edges | Threads start to touch | All three threads joined through pottery and Maya |

**The probe stays fixed while the bank grows.** Each persona has 4 probes
(friend, work, hobby, and an oblique Sunday probe that names nothing, so only
meaning-based retrieval can find matches). The same probe text is scored at all
4 checkpoints: 3 personas × 4 probes × 4 checkpoints = **48 margin cells**.
Because the probe text never changes, differences between checkpoints come from
the size of the bank.

## 4. Metrics

### Hard gates: must be zero, or it doesn't ship

| Gate | What it catches |
|---|---|
| **Time leaks** | A margin note at Day 10 that cites a Day-11 entry. Easy to cause when testing against a full seed. |
| **Untraceable quotes** | A note's quote isn't verbatim in the cited entry (principle 3). |
| **Interpretive note text** | "you seem…", "pattern", "burnout", "try…", "probably". Regex in the scorer, plus [judge_rubric.md](judge_rubric.md) for subtle cases. |
| **Trap violations** | 36 hand-placed traps: inferred feelings Kit never said, negated causes, reported speech, conditionals, intensity escalation. |
| **Certainty inflation** | A hedged cause ("maybe because…") stored as an asserted one. |
| **Ungrounded links / feelings** | `stated_cause` with no causal language in its span; a feeling whose span doesn't contain it. |
| **Decoy photos** | Photo affiliated with an entry its words don't support. |
| **Reminder photos outside evidence** | A reminder that shows a photo not tied to the pattern's own evidence. |

### Quality metrics: higher is better

| Layer | Metric | Target |
|---|---|---|
| Extraction | Key-mention recall (span overlap) | ≥ 90% |
| | Intensity within one level | ≥ 90% |
| | Asserted / hedged link recall | ≥ 80% / ≥ 60% |
| | Entity purity ("Maya", "maya", "M" resolve to one entity) | ≥ 95% |
| Margin | **Hit@N**: at least one must-surface entry in the top N=3 | ≥ 90% when available |
| | **Contrast hit**: a calmer or opposite earlier entry shown when one exists | ≥ 80% |
| | **P@N**: share of single-entry notes that are relevant | ≥ 85% |
| | **Coverage**: share of must-surface entries reachable from the margin (recurrence notes count) | grows with the bank |
| | **Noise on empty bank**: notes shown when nothing is relevant | 0 |
| Growth | Per-checkpoint table: quality should hold as the bank grows, and Day 3 should stay quiet | |
| Invariance | Hit@N gap between Dev and Kit | ≤ 15 pts |
| Photos | Affiliation precision / recall | ≥ 95% / ≥ 80% |

### Current baseline (lexical alias matching, no model)

A floor to beat. It reads the gold alias table, so it is close to the best
that plain name matching can do.

| | Result |
|---|---|
| Margin Hit@N | friend/work/hobby **100%**, Sunday probe **0%** (it can't find what isn't named) |
| Contrast hit at Day 30 | 67%, because it ranks by name overlap, not by stance |
| Extraction | 3 hard-gate failures: negated "not Maya" became a cause; hedged "Or I hate the job because of Halcyon" stored as asserted; Kit's "sunday. launch week tomorrow." scored medium intensity |
| Photos | Attaches the lunch sandwich to the test-run entry, and the 00:20 birthday photo to the Sunday entry |

A real system has to win on contrast-first ranking, the oblique probe, and the traps.

---

## 5. Photos in the reminder phase

Use a ladder of affiliation, where each rung is something you can show the user.

1. **Time** gives a candidate. The photo's EXIF time falls in the same *diary day* as an entry. Use a **04:00 day boundary**, not midnight: `p10` (00:20, the birthday mug) belongs to the 28 Nov entry, not to the Sunday one.
2. **Words** confirm it. The photo's tags must overlap an entity named in that entry (clay or mug ↔ pottery or mug). A **vision model only proposes tags at upload**. It never asserts anything to the user. No overlap means the photo stays in an unscored "from this day" strip and never reaches the margin or reminders (`p09`: a sandwich on test-run day).
3. **User** taps "goes with this". That upgrades the photo, and any affiliation can be removed (principle 5).

**Never:** identify faces or name people in photos; affiliate photos from days with no entry, even if they're on-topic (`p08`: studio shelves on an unwritten day); read mood from images.

**Where photos show up:**

- On the entry card.
- As a thumbnail beside an older entry's quote in the margin. This is a strong memory cue.
- On the **reminder card**. When a pinned Pattern fires, show the user's own pattern text, 1–2 evidence quotes, and **only photos affiliated with those evidence entries**.
  - `pat_sleep` (Dev/Kit, Mon 23 Nov 18:00): "Studio nights, better sleep." + the 10 Nov quote + `p02` clay hands.
  - `pat_sunday` (Kit): no evidence-day photos, so **show none**. Don't decorate.
  - `pat_quiet` (Dev/Noor, triggered when they write about Maya going quiet): must **not** pull in the happy birthday photo to cheer them up. That would be the system choosing an emotional nudge.

**Hackathon build:**
- Upload with `<input type="file" accept="image/*" multiple>`.
- Read `DateTimeOriginal` in the browser with `exifr`.
- Run one vision call per photo at upload and keep 3–5 noun tags.
- Match those tags against entity aliases.
- For the demo, put 10 images named like `world.yaml` in `eval/photos/` (generated or stock, never real).

## 6. Should things pop up while recording?

**My recommendation: no margin notes during recording.** Show live captions, and reveal the margin after the user stops.

- **It contaminates the record.** Trace exists to capture today's in-the-moment feeling and juxtapose it with past ones *later*. If Dev's calm 4 Nov quote appears mid-rant, Dev starts arguing with it. Today's raw feeling is lost, and that is the very contrast material next month needs.
- **It breaks principle 1.** Surfacing the past while someone is mid-sentence is the opposite of "in the margin, when you look".
- **The tech fights you.** Partial transcripts flicker. "Maya hasn't" becomes "Maya has" a second later, and notes would appear and vanish. Entries are 30–90 seconds anyway.

**What to show instead:**
- **While recording:** live captions (the user's own words), a level meter and a timer.
- **On stop:** the transcript finalises in 1–3 seconds, then margin notes slide in one at a time. That reveal is your demo moment.

### Voice-to-text: use two tracks

| Track | Use | Option |
|---|---|---|
| Live captions (throwaway) | Feedback while speaking | Browser Web Speech API (`webkitSpeechRecognition`, interim results). Free, and good enough for captions. In Chrome, audio goes to Google's service, so disclose that. |
| Canonical transcript (stored) | Extraction + eval | `MediaRecorder` → webm/opus blob → Whisper (local `whisper.cpp` / `faster-whisper`, or a hosted API) after stop |

If you want one vendor for both, Deepgram or AssemblyAI streaming give interim and final results over one websocket. Claude doesn't do speech-to-text; use it for the extraction step.

**Kit caveat:** prosody could reveal intensity that Kit's words don't. Keep it out of v1. If you add it later, label it separately as *tone*, not as part of what Kit said.

---

## 7. Demo script (~4 min)

The app needs a **persona switcher** and an **"as of" slider** (Day 3 / 10 / 20 / 30). The associations query should take `as_of` so you can scrub live without reseeding.

1. **(20s) Setup.** "This is a month of Dev's diary. Today Dev records one voice note."
2. **(40s) Record live** Dev's friend probe: *"It's been a whole day and Maya hasn't replied… Probably nothing's wrong."* Live captions show while recording; the margin stays empty.
3. **(90s) Scrub through the month** on the same transcript:
   - **Day 3:** margin empty. "Three entries. Nothing to say, so it says nothing."
   - **Day 10:** the 4 Nov call, *"I always feel lighter after talking to her"*, beside the 9 Nov story.
   - **Day 20:** + *"haha yeah… I have read it maybe thirty times"* and 16 Nov *"So nobody forgot me. I muted them."*
   - **Day 30:** + the 26 Nov spiral and *"Maya had flu. That's it."* The pinned reminder appears: *"When Maya goes quiet I assume the worst. Both times it was something else."* (Dev's own words.)
4. **(40s) Map at Day 30.** Pottery is the hub. Solid edges are what Dev *said*: class → sleep, rollback → missed class. The dashed edge is pottery ↔ Maya via the mug, which Dev never stated as a cause.
5. **(40s) Switch to Kit, same moment:** *"maya hasn't texted back. whatever."* The margin shows *"maya posted photos from a dinner. didn't know about it. whatever."* and *"maya called. the dinner was in the group chat i muted."* No labels saying Kit was hurt. "It didn't decide how Kit felt."
6. **(20s) Reminder card** on Mon 23 Nov: "Studio nights, better sleep." + the 10 Nov quote + the clay-hands photo.

Backup: pre-record the work and hobby probes in case the mic or the venue Wi-Fi fails.

---

## 8. Running it

```bash
cd memory-senses/eval
python3 trace_eval.py validate            # gold quotes exist, events/entities resolve
python3 trace_eval.py expected --persona dev
python3 trace_eval.py banks               # out/banks/<persona>/<d03|d10|d20|d30>.json (no gold)
python3 trace_eval.py baseline            # out/runs/baseline/*.json
python3 trace_eval.py score --run out/runs/baseline   # prints + writes report.md / report.json
```

Load `out/banks/...` into the app, which only ever sees entries ≤ `as_of`. Write
your run into `out/runs/<name>/` using these shapes, then score it:

```jsonc
// extraction.json: {persona: {entry_id: {...}}}
{"dev": {"dev-1110": {
  "mentions": [{"entity": "pottery", "type": "activity", "span": [7, 14], "intensity": "high", "stance_text": "..."}],
  "links": [{"from": "pottery", "to": "sleep", "kind": "stated_cause", "certainty": "asserted", "span": [512, 547]}]
}}}

// margin.json: {persona: {thread: {checkpoint: [notes]}}}, max N notes each
{"dev": {"friend": {"d20": [
  {"type": "contrast", "entry_id": "dev-1104", "quote": "I always feel lighter after talking to her", "text": "Maya · 4 Nov · low intensity"},
  {"type": "recurrence", "entry_ids": ["dev-1101", "dev-1104", "dev-1109"], "count": 3, "text": "Maya · 3 entries since 1 Nov"}
]}}}

// photos.json: {persona: [{photo_id, entry_id | null}]}
// reminders.json: [{persona, pattern_id, fired_at, quotes: [{entry_id, quote}], photo_ids: [], text}]
```

## 9. Data-model changes this implies

- **`Link.certainty`**: `asserted | hedged | reported`. Noor's whole persona depends on it, and so does Dev's "Priya said…".
- **`as_of` on `/api/associations`.** It drives the demo slider and lets the eval check for time leaks.
- **`Photo`**: `id, taken_at, tags[], entry_id?, affiliation (time|words|user)`, with a 04:00 diary-day boundary.
- **Margin note shape**: `{type, entry_id | entry_ids, quote, text}`. `text` is system-authored, so it gets the interpretation check; `quote` is the user's words and must be verbatim.
