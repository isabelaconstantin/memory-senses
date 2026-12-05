# Memory Senses — Product Spec

> A voice diary that asks you one question a day, turns your answer into an organised memory, and brings it back to you when it matters.
>
> *"One year ago today, Leo wrote his first essay. You said you cried a little reading it."*

---

## 1. Problem

- People live meaningful moments every day and forget almost all of them. Small "firsts" are lost within weeks.
- Writing a journal takes discipline. Most people stop within two weeks because a blank page is hard and typing is slow.
- Photos record what a moment *looked like*, not what it *meant*. Camera rolls are huge, unorganised and never revisited.

## 2. Solution

Memory Senses swaps the blank page for **one question a day, answered by voice in under 2 minutes**. AI does the rest:

1. **Ask:** a personal daily question ("What did Leo do today that surprised you?")
2. **Record:** you talk; the app transcribes
3. **Process:** AI writes a title and summary, tags categories, people, emotions and "firsts"
4. **Resurface:** on the same day in later years (and after 1 month / 6 months), the memory comes back as a notification: **"On this day"**

## 3. Target user (beachhead)

**Parents of young children (0–12).** They have the most "firsts" (first word, first steps, first essay), the strongest fear of forgetting them, and the least time to journal.

Later: anyone who wants a life record (couples, new graduates, people going through big life changes, older adults keeping a legacy for their family).

## 4. Core user flow

```
 Evening push notification ──▶  Today's question  ──▶  Hold to record (voice)
                                                           │
                                                           ▼
   "On this day" card  ◀── Memory library  ◀──  AI post-processing
   (days / months / years later)                (title, summary, tags, people, firsts)
```

1. **Onboarding (60 s):** name, the important people in your life (e.g. "Leo, son, 7"), preferred reminder time.
2. **Daily prompt:** one question per day, shown at the chosen time.
3. **Voice entry:** tap and hold to talk, with an optional "add more" follow-up question.
4. **Memory card:** shown right after recording. Title, short summary, category chips, people, and a ⭐ marker if it's a *first*. The user can edit any of these.
5. **Library:** a timeline of all memories, filterable by category and by person.
6. **On this day:** a card on the home screen plus a push notification when an older memory matches today's date.

## 5. MVP features (hackathon scope)

| # | Feature | Must / Nice |
|---|---------|-------------|
| 1 | Daily question generator (personalised from past entries and people) | Must |
| 2 | Voice recording + transcription | Must |
| 3 | AI post-processing → structured memory | Must |
| 4 | Memory card + library timeline with filters | Must |
| 5 | "On this day" resurfacing (home card + notification) | Must |
| 6 | Seeded demo account with ~1 year of memories | Must (for demo) |
| 7 | Replay the original voice clip on a resurfaced memory | Nice |
| 8 | Follow-up question when an answer is short | Nice |

**Out of scope for the hackathon:** photo upload, sharing with family, the memory Q&A chat, weekly/yearly recaps, printed books, multiple languages.

## 6. Daily question engine

The question should feel personal, not generic. The inputs are:
- People in the user's profile, and which of them haven't been mentioned recently
- Recent entries, to follow up on open threads ("How did Leo's school play go?")
- Day of week and season (weekend → family, Monday → work and goals)

Question types, rotated:
- **Moment:** "What was the best 5 minutes of your day?"
- **Person:** "What did Leo say today that made you laugh?"
- **Follow-up:** "Last week you were nervous about the pitch. How did it go?"
- **Feeling:** "What's been on your mind today?"

Fallback: a hand-written bank of about 50 questions if the AI call fails.

## 7. AI post-processing

**Pipeline:** audio → speech-to-text → LLM extraction (JSON) → save → schedule resurfacing.

**Extraction output:**
```json
{
  "title": "Leo's first essay",
  "summary": "Leo wrote his first full essay at school, about our dog Max. He read it aloud at dinner.",
  "categories": ["kids", "milestone"],
  "people": [{ "name": "Leo", "relation": "son" }],
  "emotions": ["proud", "moved"],
  "is_first": true,
  "first_label": "first essay",
  "event_date": "2026-12-05",
  "importance": 5
}
```

**Category set (fixed for the MVP):**
`kids` · `family` · `partner` · `friends` · `work` · `health` · `travel` · `growth` · `milestone` · `everyday`

**Detecting firsts:** the prompt explicitly asks the model to flag first-time events ("first word", "first day at school", "first job"). Firsts get importance 5 and are always resurfaced.

## 8. Resurfacing logic ("On this day")

Every morning, for each user:
1. Find memories where `event_date` has the same month and day as today, in any earlier year → **"N years ago today"**
2. If there are none, use memories from exactly 1 month or 6 months ago with `importance ≥ 4`
3. Pick the highest-importance match; prefer `is_first` and memories with people in them
4. Send at most **1 resurfacing notification per day** so it stays special

Notification copy is written by the LLM, warm and specific:
> "1 year ago today: Leo's first essay 📝 Tap to hear what you said."

**Demo trick:** a hidden "time travel" date picker on the home screen, so judges can jump to a date and watch memories resurface.

## 9. Data model

```
users       (id, name, reminder_time, created_at)
people      (id, user_id, name, relation, birth_year)
prompts     (id, user_id, date, question, type)
entries     (id, user_id, prompt_id, audio_url, transcript, created_at)
memories    (id, entry_id, user_id, title, summary, event_date,
             categories[], emotions[], is_first, first_label, importance)
memory_people (memory_id, person_id)
resurfacings  (id, memory_id, user_id, shown_on, opened_at)
```

## 10. Suggested tech stack (fastest to demo)

| Layer | Choice | Why |
|-------|--------|-----|
| App | Next.js mobile web app (PWA) | One codebase, runs on any phone, no app-store wait |
| Database + auth + storage | Supabase | Postgres, auth and audio file storage in one place |
| Speech-to-text | Whisper API or Deepgram | Fast and accurate |
| LLM (questions, extraction, notification copy) | Claude (`claude-sonnet-5-5`) | Reliable structured JSON output and warm writing |
| Scheduling | Supabase cron / Vercel cron | Daily prompt and resurfacing jobs |
| Hosting | Vercel | Deploys in one click |

## 11. Hackathon build plan

| Block | Work |
|-------|------|
| 1 | Set up Next.js + Supabase, schema, auth, deploy an empty app |
| 2 | Record voice → upload → transcribe → show the transcript |
| 3 | LLM extraction → memory card → library with filters |
| 4 | Daily question generator + fallback question bank |
| 5 | "On this day" job + home card + time-travel date picker |
| 6 | Seed a demo year of memories (~40 entries for one parent) |
| 7 | Polish, record a backup demo video, rehearse the pitch |

**Suggested split for 3 people:** (A) frontend and recording UX · (B) AI pipeline and prompts · (C) backend, cron, seed data and pitch.

## 12. Demo script (3 minutes)

1. **Hook (20 s):** "What did your child do on this day last year? You don't remember, and neither do I."
2. **Record live (60 s):** the app asks today's question; the presenter answers out loud ("Leo wrote his first essay today…"). The memory card appears with a ⭐ First tag.
3. **Library (30 s):** filter by *Leo*, showing a year of moments.
4. **Time travel (40 s):** jump one year ahead. The notification "1 year ago today: Leo's first essay" appears; tap it to play the original voice clip.
5. **Business (30 s):** market, pricing, what's next.

## 13. Business model

- **Free:** daily question, voice entries, 30-day history
- **Premium (~€5/month):** unlimited history, "On this day", search, voice replay
- **Physical product:** a printed "Year of Leo" memory book, generated automatically (~€40)
- **Why users stay:** the longer you use it, the more valuable your memory archive becomes, and the harder it is to leave

## 14. Privacy and trust

- Diary entries are the most sensitive data a person has, so trust *is* the product
- Encrypt audio and transcripts at rest; never use them to train models
- One-tap export and full deletion
- Children's data belongs to the parent account only; no sharing in the MVP

## 15. Success metrics

- **Activation:** user records their first entry on day 1
- **Habit:** % of users with 4+ entries a week by week 3
- **Magic moment:** "On this day" open rate (target > 50%)
- **Retention:** D30 retention

## 16. Open questions

- Should we lead the pitch with parents only, or as a general life diary?
- Voice only, or also allow typing for quiet places?
- Is the memory book a core part of the business or a later add-on?
- What should the app do if an entry is sad or painful? Resurfacing grief needs care (e.g. ask before resurfacing memories tagged with negative emotions).
