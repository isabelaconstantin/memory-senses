# Trace

*A voice diary that remembers alongside you, and leaves the conclusions to you.*

> Working name. Rename freely.

Trace is a web app for short daily diary entries, spoken or typed. Once a day it prompts you on a schedule you choose during onboarding: either at a set time when you're free, or at a random moment inside a window you pick (in the spirit of BeReal). You can also open the app and record whenever you like.

Each entry is split into separate **memories**, one per event, and each memory is labelled **positive**, **negative** or **neutral**. At random moments, or at times you choose, Trace brings one of your good memories back, and each one only ever comes back once:

> *"3 weeks ago, you had a coffee with your high school friend."*

It does not tell you what your life means. It shows you what you said and when you said it, and you notice the patterns.

---

## Why

Memory is reconstructive. We remember our opinions as more consistent than they were, our feelings as more permanent than they were, and good small moments not at all. A diary helps, but nobody rereads their diary at the right moment.

**MVP:** bring back good moments you'd otherwise forget, at a moment you didn't expect.

**Later (future lane, parked):** connect related memories so you can see what keeps coming up (a person, a place, a worry, a habit) and decide for yourself whether it matters.

## Design principles

These are the core of the project. When a feature conflicts with them, the principles win.

### 1. Calm, not pushy
Trace sends only two kinds of notification, both on the user's own schedule: the **daily prompt** and the **good-memory activation**. No streaks, no guilt, no "we noticed you seem…" messages.

### 2. The reader decides the trend
The system shows **evidence**, never **conclusions**. It may say *"You mentioned 'sleep' in 6 of the last 10 entries"* (a count). It may not say *"You have a sleep problem"* (an interpretation). A diary is a partial, mood-dependent sample of a life, and treating it as ground truth is exactly the error we're trying to help users avoid.

### 3. Everything is traceable to your own words
Every memory keeps the exact words from the entry it came from. If something can't be traced to something you said, it isn't shown.

### 4. Your causal claims, not ours *(future lane)*
When insights arrive, causal links are only ones **you stated** ("I snapped at Sam because I was exhausted"). Things that merely appear together are shown as such, and never promoted to causes.

### 5. You can always correct the record
How an entry was split and how each memory was labelled are suggestions. The user can change a memory's label or delete a memory, and the raw entry is never altered.

---

## How it works

```mermaid
flowchart TD
    subgraph ONB["Onboarding (first visit only)"]
        W[Welcome] --> FW[When are you free?<br/>pick a time window]
        FW --> M[Daily prompt<br/>set time or random moment]
        M --> AM[Good-memory reminders<br/>surprise me + how often, or pick a time]
        AM --> SU[Create your account<br/>Apple · Google]
        SU --> N[Turn on notifications<br/>iPhone: Add to Home Screen first]
        N --> DN[Done<br/>shows next prompt time]
    end

    W -. I already have an account .-> SI[Sign in]
    SU --> S[(Schedules saved<br/>prompt + activation)]
    DN --> T[Today screen]
    SI --> T

    subgraph CAP["Capture (every day)"]
        S --> P[Daily prompt<br/>start of window, or random inside it]
        P --> B[Capture<br/>voice or text]
        T -->|Record any time| B
        B -->|voice| C[Transcribe<br/>voice → text]
    end

    subgraph PROC["Process each entry (MVP)"]
        B -->|text| PA
        C --> PA[Split into memories<br/>one memory = one event]
        PA --> LB[Label each memory<br/>date · type · positive / negative / neutral]
        LB --> MB[(Memory bank<br/>one record per memory)]
    end

    subgraph ACT["Activation (MVP)"]
        S --> AT[Activation time<br/>random, or the user's set time]
        AT --> PK[Pick a random positive memory<br/>never shown before]
        MB --> PK
        PK --> AN["Notification<br/>“3 weeks ago, you had a coffee<br/>with your high school friend”"]
        AN --> MC[Memory card<br/>with your original words]
        MC --> SH[Marked as shown<br/>never comes back again]
    end

    subgraph FUT["Future lane (parked, not in the MVP)"]
        MB -.-> RL[Find related memories<br/>same people · places · activities]
        RL -.-> IN[Insights from related memories<br/>evidence in your own words]
        IN -.-> RA[Richer activations<br/>and in-app views]
    end

    classDef future stroke-dasharray: 5 5
    class RL,IN,RA future
```

### 1. Capture
There are two ways an entry starts:
- **Prompted:** the daily prompt arrives on the schedule the user chose in onboarding (see [Onboarding](#onboarding-sign-up-and-schedule)): at a **set time**, or at a **random moment** inside their window. Tapping the notification opens the recorder.
- **Self-started:** the user opens the app at any time and records. No prompt is needed, and there's no limit on how many entries a day.

If today's prompt has arrived and hasn't been answered yet, the Today screen shows it, and the next entry the user makes counts as the answer to it (prompted). Every other entry is self-started.

Either way, the user records a short voice note (target ~30–90 s) or types.

**On time or late (prompted entries only):** an answer is **on time** if it's made within **60 minutes** of the prompt arriving, or before the user's window ends, whichever is later. After that it is still accepted but marked **late**. Examples: window 20:30–21:00, prompt at 20:30 → on time until 21:30. Window 09:00–21:00, random prompt at 14:10 → on time until 21:00. This gives everyone at least an hour to find a quiet minute, while the late flag still means something. Self-started entries are never marked late.

### 2. Transcribe
- Voice is transcribed to text; the audio is kept (optional) so the user can replay their tone.
- Typed entries skip this step.

### 3. Split into memories
One entry can hold several memories. An LLM reads the whole entry and splits it into **one memory per event**. Each memory is saved as its own record.

**One memory = one event:** something that happened at one time, roughly in one place or with the same people.

| Entry | Memories |
|-------|----------|
| "I had a walk in the park and I had a coffee with my high school friend." | **2:** walk in the park · coffee with high school friend |
| "Had coffee with Ana. She told me about her new job and we laughed about school for an hour." | **1:** the details all belong to the same coffee |
| "Rough morning at work, the demo crashed. Then dinner with mum, which was lovely." | **2:** demo crashing at work · dinner with mum |

Splitting rules:
- **Split** when the entry describes separate events.
- **Keep together** when the details (who said what, how it felt, what happened next) belong to the same event. When in doubt, keep together.
- A thought, feeling or plan that isn't an event that happened ("I keep worrying about the exam", "I'm going to Paris next week") becomes one memory of type `reflection`, dated the day of the entry.
- Only use what the user said. Don't add people, places or details.

### 4. Label each memory
For each memory, the same LLM call returns:

| Field | What it holds |
|-------|---------------|
| `event_date` | When it happened. "Yesterday" or "on Saturday" is resolved against the entry's date in the user's time zone; otherwise it's the entry's date. Never later than the entry's date |
| `event_type` | One from a fixed list: `social` · `family` · `outdoors` · `food_drink` · `work_study` · `health_fitness` · `travel` · `hobby` · `reflection` · `other` |
| `recap` | A short line in the second person and past tense, used in the activation: "you had a coffee with your high school friend" |
| `source_text` | The exact words from the entry this memory came from |
| `emotion` | `positive` · `negative` · `neutral`: how the *user* described it, not how it "should" feel |

Example output for *"I had a walk in the park and I had a coffee with my high school friend."*:

```json
[
  {
    "event_date": "2026-12-05",
    "event_type": "outdoors",
    "recap": "you had a walk in the park",
    "source_text": "I had a walk in the park",
    "emotion": "neutral"
  },
  {
    "event_date": "2026-12-05",
    "event_type": "social",
    "recap": "you had a coffee with your high school friend",
    "source_text": "I had a coffee with my high school friend",
    "emotion": "positive"
  }
]
```

Labelling rules:
- Mixed or unclear feelings → `neutral`. Only clearly good memories are labelled `positive`, because those are the ones that get resurfaced, and a painful memory must never come back as a "good" one.
- The output is validated in code: valid JSON that matches the schema, and every `source_text` must appear word-for-word in the entry. If validation fails, retry once. If it fails again, save the whole entry as one memory: `event_type` `other`, `emotion` `neutral`, `source_text` the whole entry, no `recap`.
- The user can change a memory's label or delete it from the memory card. A label the user set is never overwritten.

### 5. Memory bank
Every memory is one row in the database, linked to the entry it came from. Activations draw from it. The parked future lane would build on it too.

### 6. Activation
Trace brings back one good memory at a time.

**When** (chosen in onboarding, changeable any time in Settings):
- **Surprise me** (default): on random days, at a random moment inside the user's free window. The user sets **how often**: once a week, twice a week (default), three times a week, or every day.
- **Pick a time:** the user chooses the day(s) of the week and a time, e.g. Sunday 10:00.

If an activation would arrive within 15 minutes of the daily prompt, it's sent 15 minutes after the prompt instead, so they never land together.

**Which memory:**
1. Only `positive` memories that have a `recap`.
2. Only memories that have **never been shown**. Each memory comes back **once**; after that it's marked as shown and is never picked again.
3. No minimum age: any memory can come back, from earlier today to years ago.
4. Pick **at random** among those.
5. If no memory qualifies (none recorded yet, or all have been shown), send nothing and wait for the next scheduled time.

**The message:** `{how long ago}, {recap}.`, where *how long ago* is counted from the memory's `event_date` to today:

| Age | Wording |
|-----|---------|
| Same day | Earlier today |
| 1 day | Yesterday |
| 2–6 days | 3 days ago |
| 7–29 days | A week ago · 3 weeks ago |
| 30–364 days | A month ago · 5 months ago |
| 365+ days | A year ago · 2 years ago |

> **3 weeks ago, you had a coffee with your high school friend.**

Tapping it opens the memory card: the date, the recap and the user's own words from the entry.

**Shown once:** a memory counts as shown when its activation is **sent**, whether or not the user taps it. Its `activated_at` is set at that moment and never cleared, so it can't be picked again.

---

## Future lane (parked)

**Not in the MVP. Nothing here is being built now.** Ideas kept for after the MVP:

- **Related memories:** connect memories that share people, places or activities (e.g. every coffee with the same friend).
- **Insights from related memories:** evidence, not verdicts. "You've had coffee with Ana 5 times since September" is allowed; "Ana makes you happy" is not (principle 2). Every insight links back to the memories and words it comes from (principle 3).
- **Richer activations:** bring back a small set of related memories instead of one.
- **In-app views:** a map of people, places and things; a timeline per person or topic; **Patterns** the user pins themselves.
- **Splitting accuracy test set:** hand-split entries to measure how well the parser splits and labels.

---

## Onboarding: sign up and schedule

Onboarding has two jobs: **create the user's account** and **set up when Trace contacts them**: the daily prompt and the good-memory activation. The app can't be used without an account. Onboarding should feel effortless and take under a minute. Everything else is learned from entries, not asked up front.

### Flow

1. **Welcome.** One sentence on what Trace does ("Talk for a minute a day. Trace remembers what you said and brings the good moments back.") and a **Start** button. Returning users tap **I already have an account** and go straight to sign-in.
2. **When are you free?** The user picks a time window (start–end, e.g. 20:30–21:00 or 09:00–21:00).
3. **How should we remind you to write?** The user chooses one:
   - **At a set time:** the prompt arrives at the start of their window, every day. Predictable, good for routines.
   - **At a random moment:** the prompt arrives at a random time inside their window, different every day. Catches days as they are, in the spirit of BeReal.
4. **Bringing back good memories.** "Now and then, Trace will remind you of a good moment you recorded." The user chooses one:
   - **Surprise me** (pre-selected): random days, at a random moment in their window. Below it, **How often?** once a week · twice a week (pre-selected) · three times a week · every day.
   - **Pick a time:** choose day(s) of the week and a time.
5. **Create your account: "Save your schedule".** One tap with **Continue with Apple** or **Continue with Google**. No passwords, and nothing else is asked. The choices from steps 2–4 are kept on the device until this step, then saved to the new account. Links to the privacy policy and terms sit under the buttons.
6. **Turn on notifications.** Explain why first ("so your prompts and memories reach you"), then show the browser's permission request.
7. **Done.** Confirm the schedule ("Your next prompt: tomorrow at 20:30" or "Tomorrow, sometime between 09:00 and 21:00"), plus a reminder that the user can **record any time** from the Today screen, and a **Record now** button for a first entry.

Optional and collapsed by default in step 2: different hours on weekends, and days with no prompt.

### Rules

- **No account, no app.** Diary entries, schedules and notifications all belong to an account. There is no guest mode. Sign-up comes *after* the schedule so the user has already set something up worth saving, and *before* notifications because a push subscription has to be attached to an account.
- **Sign in with Google or Apple only.** No passwords, no email codes, and no name, age or profile questions.
- Both schedules can be changed any time in **Settings**, and each can be **paused** (holiday, bad week).
- The time zone is detected automatically and updated when the user travels, so nothing arrives at 3 a.m.
- Notifications are neutral and guilt-free: no streaks, no "you missed 3 days".
- **iPhone:** web push only works once the web app is added to the Home Screen, so onboarding shows an "Add to Home Screen" step to iPhone users before step 6.

---

## Views (MVP)

| View | What it shows |
|------|---------------|
| **Today** | Today's prompt if unanswered, the record button (voice or text), and the memories from today's entries |
| **Diary** | Entries by date; each entry shows the memory cards it was split into, with their labels |
| **Memory card** | Date, recap, emotion label (tap to change), the user's own words, link to the full entry, delete. Activations open here |
| **Settings** | Daily prompt schedule; activation schedule and how often; pause either one; sign out; export; delete account |

---

## Data model (MVP)

```text
User         id, email, auth_provider (apple|google), created_at

Schedule     id, user_id, kind (daily_prompt|activation), mode (set_time|random),
             window_start?, window_end?, time?, days[], per_week?, timezone,
             paused_until?, next_run_at

Entry        id, user_id, created_at, source (prompted|self_started), prompted_at?,
             is_late, input_type (voice|text), audio_url?, transcript

Memory       id, user_id, entry_id, event_date, event_type, recap?, source_text,
             emotion (positive|negative|neutral), emotion_set_by (ai|user),
             created_at, activated_at?

Activation   id, user_id, memory_id, sent_at, opened_at?, message
```

Which `Schedule` fields each case uses:

| `kind` | `mode` | Fields used |
|--------|--------|-------------|
| `daily_prompt` | `set_time` | `window_start` (send time), `window_end` (for the late rule) |
| `daily_prompt` | `random` | `window_start`, `window_end` |
| `activation` | `random` | `window_start`, `window_end`, `per_week` (1, 2, 3 or 7; default 2) |
| `activation` | `set_time` | `time`, `days[]` |

- `days[]`: the weekdays a schedule may run (all seven by default).
- `Memory.activated_at`: empty until the memory is sent as an activation, then set once and never cleared. Only memories where it's empty can be picked.
- `Memory.emotion_set_by`: whether the label came from the model or the user changed it, so the user's choice is never overwritten.
- `Memory.recap` is empty only for the fallback memory when parsing fails; those are never activated.

---

## What Trace deliberately does **not** do

- Summarise who you are ("You're someone who…").
- Give advice or therapy-style interpretations.
- Send interpretations as notifications ("you seem stressed lately"). Activations show your own memories, in your own words.
- Resurface negative or neutral memories.
- Show the same memory twice.
- Forecast ("at this rate…") or draw trend lines beyond the data.
- Infer health, mood disorders or other sensitive attributes.
- Turn correlations into causes.

---

## Tech stack (proposed)

Swap anything here, since these are starting points.

- **Frontend:** Next.js (React) + Tailwind; `MediaRecorder` API for in-browser audio capture
- **Transcription:** a speech-to-text API or a local Whisper model
- **Memory parser:** an LLM (e.g. Claude) with structured JSON output, one call per entry, validated with a schema (Zod)
- **Storage:** Postgres (e.g. Supabase)
- **Scheduling:** a cron job (e.g. Vercel Cron or Supabase cron) every few minutes sends any prompt or activation whose `next_run_at` has passed, then computes the next one
- **Notifications:** Web Push (`web-push` library + VAPID keys)
- **Auth:** required. A hosted auth provider with Google and Apple sign-in (e.g. Supabase Auth, Clerk or Auth.js). Sign in with Apple needs a paid Apple Developer Program membership, so set that up early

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
AUTH_SECRET=                   # plus your auth provider's keys
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
APPLE_CLIENT_ID=               # Services ID from the Apple Developer account
APPLE_CLIENT_SECRET=
VAPID_PUBLIC_KEY=              # web push
VAPID_PRIVATE_KEY=
PROMPT_WINDOW_START=09:00      # default window shown in onboarding
PROMPT_WINDOW_END=21:00
ACTIVATIONS_PER_WEEK=2         # default "how often" for Surprise me
LATE_GRACE_MINUTES=60          # on time within 60 min of the prompt, or until the window ends
```

### Suggested layout

```text
trace/
├── app/
│   ├── page.tsx              # today: prompt, record, today's memories
│   ├── onboarding/           # welcome → window → prompt mode → activation mode → sign up → notifications
│   ├── sign-in/              # returning users (Google / Apple)
│   ├── settings/             # both schedules, how often, pause, export, delete
│   ├── diary/                # entries and the memories they were split into
│   ├── memory/[id]/          # memory card (activations open here)
│   └── api/
│       ├── entries/          # create / list entries
│       ├── transcribe/       # audio → text
│       ├── memories/         # split + label an entry; change label; delete
│       ├── schedule/         # save schedules, compute next_run_at
│       ├── activations/      # pick a memory, send, mark shown, mark opened
│       └── cron/             # runs every few minutes: due prompts + activations
├── lib/
│   ├── memory-parser/        # prompt, Zod schema, source_text check, fallback
│   ├── activation/           # eligibility, random pick, "how long ago" wording
│   ├── scheduler/            # next_run_at for prompts and activations
│   ├── push/                 # web push subscriptions + sending
│   └── db/                   # schema + migrations
├── seed/                     # synthetic diary for demos (never real data)
└── README.md
```

---

## MVP: first testable version

The goal is a version the team can install on their own phones and use for real: **you talk, Trace splits it into memories, and good ones come back at random.**

1. [ ] Onboarding: window → prompt mode → activation mode and how often → sign in with Google or Apple → schedules saved
2. [ ] Capture (prompted or self-started), voice or text → Entry, with the late rule
3. [ ] Memory parser: split each entry into memories with date, type, recap and source text
4. [ ] Emotion label (positive / negative / neutral) per memory, which the user can change
5. [ ] Today, Diary and Memory card views
6. [ ] Activation: random never-shown positive memory → message → memory card → marked as shown
7. [ ] Real web push for the daily prompt and activations, sent by the cron job
8. [ ] Settings: change both schedules, how often, pause
9. [ ] Seed script with ~4 weeks of synthetic entries, for demos and for testing activations without waiting weeks

**Testing shortcuts** (visible only in development builds): **Prompt me now** and **Surprise me now** buttons trigger a prompt or an activation immediately, using the same code as the scheduled ones.

Not in this version: audio playback, editing how an entry was split, and everything in the parked future lane.

### How to test it

| Check | Expected result |
|-------|-----------------|
| New user completes onboarding | Under a minute; lands on Today; both schedules saved; next prompt time shown |
| Returning user taps "I already have an account" | Signs in with the same Google or Apple account and sees their diary |
| Entry: "I had a walk in the park and I had a coffee with my high school friend." | 2 memories: walk (neutral or positive), coffee (positive) |
| Entry: "Had coffee with Ana. She told me about her new job and we laughed about school." | 1 memory |
| Entry mentioning "yesterday" | That memory's date is the day before the entry |
| Change a memory's label, then reload | The user's label stays |
| Tap **Surprise me now** repeatedly | Each tap shows a different positive memory; none repeats; neutral and negative never appear |
| Tap **Surprise me now** after every positive memory has been shown | Nothing is sent; the button says there are no new good memories yet |
| Answer a prompt 30 min after it arrives (window 20:30–21:00) | On time |
| Answer a prompt 2 hours after it arrives (window 20:30–21:00) | Marked late |
| Record from Today with no prompt pending | Self-started, never late |
| Set "Surprise me" to every day and leave it for 3 days | One activation a day, at random times inside the window |
| Pause activations in Settings | No activations until unpaused |

**Demo script idea:** load the seeded diary. Record "I had a walk in the park and I had a coffee with my high school friend" and show it become two memory cards with their labels. Then tap **Surprise me now** a few times: each tap brings back a different good memory, such as *"3 weeks ago, you had a coffee with your high school friend"*, and none repeats.

---

## Decisions

| Topic | Decision |
|-------|----------|
| Prompt timing | User's choice in onboarding: set time, or random moment in their window |
| Recording | Any time from the Today screen, as well as when prompted |
| Sign-in | Required. Google or Apple only. No guest mode |
| Splitting | One memory per event; keep together when in doubt |
| Labels | Positive / negative / neutral; mixed or unclear → neutral |
| Activation timing | Surprise me (default, user sets how often) or a time the user picks |
| Activation content | Positive memories only, picked at random, no minimum age |
| Repeats | None. Each memory is shown once, then never again |
| Late rule | On time within 60 minutes of the prompt or until the window ends, whichever is later |
| Future lane | Parked |

## Privacy

Diary data is about as personal as data gets. Defaults:

- Every user sees only their own diary. No sharing, no analytics on content.
- Raw audio storage is opt-in.
- Any cloud LLM call is documented, minimal and switchable; local-first storage is a goal.
- Easy full export and full delete.
- Seed/demo data is always synthetic.

---

## Licence

TBD
