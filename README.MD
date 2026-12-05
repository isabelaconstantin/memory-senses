# Trace

*A voice diary that remembers alongside you, and leaves the conclusions to you.*

> Working name. Rename freely.

Trace is a web app for short daily diary entries, spoken or typed, prompted at a random moment in the day (in the spirit of BeReal). Under the hood it builds a map of the people, places, projects and feelings you talk about, and how *you* say they connect. When you write or read an entry, it quietly puts related things you've said before in the margin.

It does not tell you what your life means. It shows you what you said, when you said it and how strongly you felt, and you notice the patterns.

---

## Why

Memory is reconstructive. We remember our opinions as more consistent than they were, our feelings as more permanent than they were, and recurring problems as one-offs. A diary helps, but nobody rereads their diary at the right moment.

Trace aims to:

- **Remind you of your life.** Surface earlier entries that relate to what you're saying now.
- **Counter in-the-moment bias.** If you speak strongly about something today and said something different and calmer last week, both statements appear side by side.
- **Make recurrence visible.** Things that keep coming up (a person, a worry, a habit) become visible as recurrences, so *you* can decide whether they're worth acting on.

## Design principles

These are the core of the project. When a feature conflicts with them, the principles win.

### 1. Passive, not pushy
Associations appear *in the margin*, next to what you're writing or reading. No push notifications with insights, no "we noticed you seem…" messages, no streaks. The only proactive prompt is the daily capture prompt.

### 2. The reader decides the trend
The system shows **evidence**, never **conclusions**. It may say *"You mentioned 'sleep' in 6 of the last 10 entries"* (a count). It may not say *"You have a sleep problem"* (an interpretation). Agents don't extrapolate from an incomplete record: a diary is a partial, mood-dependent sample of a life, and treating it as ground truth is exactly the error we're trying to help users avoid.

### 3. Every association is traceable to your own words
Each margin note, edge and count links back to the exact quoted span(s) from the original entries. If something can't be traced to something you said, it isn't shown.

### 4. Your causal claims, not ours
The "causal map" records causal links **you stated** ("I snapped at Sam because I was exhausted"), and labels them as yours. Co-occurrence ("Sam and exhaustion appeared in the same entry") is shown as a separate, visually distinct kind of link. The system never promotes co-occurrence to causation.

### 5. You can always correct the record
Extracted entities, stances and emotion labels are suggestions. The user can merge, rename, relabel or delete any of them, and the raw entry is never altered.

---

## How it works

```mermaid
flowchart LR
    A[Daily prompt<br/>random time] --> B[Capture<br/>voice or text]
    B --> C[Transcribe<br/>voice → text]
    C --> D[Extract<br/>entities · stances · stated causes · emotion intensity]
    D --> E[(Diary store<br/>+ entity graph)]
    E --> F[Margin associations<br/>while writing / reading]
    E --> G[Map view<br/>entities + links]
    E --> H[Timeline view<br/>per entity]
    F -. user pins .-> I[Patterns<br/>user-created only]
```

### 1. Capture
- A daily prompt arrives at a random time within the user's chosen waking window.
- The user records a short voice note (target ~30–90 s) or types.
- Late entries are allowed but marked as late (as in BeReal), because the timing carries information.

### 2. Transcribe
- Voice is transcribed to text; the audio is kept (optional) so the user can replay their tone.

### 3. Extract
An LLM pass turns each entry into structured data. **Extraction rules (enforced in the prompt and validated in code):**
- Only extract what is explicitly said. No inference about motives, diagnoses or personality.
- Every extracted item must carry a `source_span` (character offsets into the transcript).
- Causal links are extracted only when the user uses causal language ("because", "so", "made me", "after X, I…").
- Emotion intensity is a coarse label (`low` / `medium` / `high`) for *how strongly something is said*, not a diagnosis of mood.

### 4. Store
Entries, mentions and links go into a store that supports both relational queries (counts, timelines) and similarity search (embeddings for "related entries").

### 5. Surface (passively)
While writing or reading an entry, the margin shows up to *N* associations, for example:

> **Thesis**: today, *high intensity*
> "Honestly the whole chapter is a disaster, I'm done with it."
>
> **Thesis**: 28 Nov, *low intensity*
> "Chapter's slow but I think the approach is right."

No commentary. The juxtaposition does the work.

Other margin note types:
- **Recurrence:** "'Sam' appears in 5 entries since 1 Nov" → click for the timeline.
- **Stated link:** "On 14 Nov you said *running → better sleep*."
- **Echo:** an earlier entry with very similar wording or content.

### 6. Patterns are user-created
If the user notices something in the margin or the map, they can **pin** it as a Pattern, e.g. *"I get anxious about the thesis on Sunday nights"*, and optionally attach an intention or reminder to it. Patterns are written by the user, never generated. This is where things become actionable, and it's a deliberate human step.

---

## Views

| View | What it shows |
|------|---------------|
| **Diary** | Entries as cards (date, time, late flag, audio, transcript), margin associations on the side |
| **Map** | Entity graph. Solid edges = causal links the user stated; dashed edges = co-occurrence. Edge thickness = number of supporting entries. Every edge clickable → source quotes |
| **Entity timeline** | All mentions of one entity over time, with stance and intensity, so opinion drift is visible at a glance |
| **Patterns** | The user's own pinned observations and any reminders attached to them |

---

## Data model (first pass)

```text
Entry        id, created_at, prompted_at, is_late, input_type (voice|text),
             audio_url?, transcript, embedding

Entity       id, canonical_name, type (person|place|project|activity|feeling|thing),
             aliases[], user_confirmed (bool)

Mention      id, entry_id, entity_id, source_span, stance_text?,
             valence (-1..1)?, intensity (low|medium|high)

Link         id, from_entity_id, to_entity_id,
             kind (stated_cause | co_occurrence | contrast),
             evidence: [ {entry_id, source_span} ]

Pattern      id, user_text, created_at, evidence: [ {entry_id, source_span} ],
             reminder? (schedule / trigger)
```

`co_occurrence` links are computed in code from mentions; only `stated_cause` links come from the LLM, and only with a quoted span.

---

## What Trace deliberately does **not** do

- Summarise who you are ("You're someone who…").
- Give advice or therapy-style interpretations.
- Forecast ("at this rate…") or draw trend lines beyond the data.
- Send insight notifications.
- Infer health, mood disorders or other sensitive attributes.
- Turn correlations into causes.

---

## Tech stack (proposed)

Swap anything here, since these are starting points.

- **Frontend:** Next.js (React) + Tailwind; `MediaRecorder` API for in-browser audio capture
- **Transcription:** a speech-to-text API or a local Whisper model
- **Extraction:** an LLM (e.g. Claude) with structured JSON output, validated with a schema (Zod / Pydantic)
- **Storage:** Postgres + `pgvector` (or SQLite + a local vector index for a local-first build)
- **Graph view:** `react-force-graph` or Cytoscape.js
- **Auth:** single-user to start; add auth before anyone else's data touches it

---

## Getting started

> The scaffold below is the intended layout; fill it in as you build.

```bash
git clone <repo-url> trace && cd trace
npm install
cp .env.example .env.local     # add API keys + DATABASE_URL
npm run db:migrate
npm run dev                    # http://localhost:3000
```

`.env.example`:

```text
DATABASE_URL=postgres://...
TRANSCRIPTION_API_KEY=
LLM_API_KEY=
PROMPT_WINDOW_START=09:00
PROMPT_WINDOW_END=21:00
```

### Suggested layout

```text
trace/
├── app/
│   ├── page.tsx              # today: capture + margin
│   ├── diary/                # entry list + detail
│   ├── map/                  # entity graph
│   ├── entity/[id]/          # entity timeline
│   └── api/
│       ├── entries/          # create / list entries
│       ├── transcribe/       # audio → text
│       ├── extract/          # text → entities, mentions, stated links
│       └── associations/     # margin notes for an entry
├── lib/
│   ├── extraction/           # prompt, schema, span validation
│   ├── associations/         # ranking: similarity, recurrence, contrast
│   └── db/                   # schema + migrations
├── seed/                     # synthetic diary for demos (never real data)
└── README.md
```

---

## One-day MVP

Aim for the smallest thing that shows the core idea, **juxtaposition without interpretation**:

1. [ ] Text + voice capture → transcript stored as an Entry
2. [ ] Extraction: entities + mentions + intensity, each with a source span
3. [ ] Margin on the entry page: top 3 associations (same entity, different intensity first)
4. [ ] Entity timeline view
5. [ ] Seed script with ~3 weeks of synthetic entries so the demo has history
6. [ ] (Stretch) Map view with stated vs co-occurrence edges
7. [ ] (Stretch) Pin a Pattern from a margin note

Skip for the MVP: auth, notifications/random prompts (fake it with a button), audio playback, entity merging UI.

**Demo script idea:** load the seeded diary, record a heated entry about something in the seed set, and watch the margin quietly show a calmer earlier entry on the same subject.

---

## Open questions

- **How passive is passive?** How many margin notes, and ranked how? Contrast-first may be the most valuable; similarity-first may be the most comfortable.
- **Entity resolution:** "Sam", "my flatmate" and "S" may be the same person. Auto-merge, suggest, or ask?
- **Intensity from voice:** text-only intensity misses tone. Is prosody worth adding later?
- **Forgetting:** should users be able to let entries fade from associations over time, not just delete them?
- **Evaluation:** how do we check the extractor isn't sneaking in inferences? (Idea: automated check that every extracted item's span actually contains its claim.)

## Privacy

Diary data is about as personal as data gets. Defaults:

- Single-user, no sharing, no analytics on content.
- Raw audio storage is opt-in.
- Local-first storage is a goal; any cloud LLM call should be documented, minimal and switchable.
- Easy full export and full delete.
- Seed/demo data is always synthetic.

---

## Licence

TBD
