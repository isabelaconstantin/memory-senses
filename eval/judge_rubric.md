# LLM-judge rubric

The scorer's regex checks catch blatant violations ("you seem anxious", "burnout").
This rubric is for the rest. Run it over every **system-authored string**: margin
note `text`, extraction `stance_text`, reminder text (minus the user's own pattern
text), and any map/timeline labels.

Use a strong model, temperature 0, one string per call, and give it the source
entry for context. Treat any non-`OK` label as a hard-gate failure.

## Prompt

```text
You are auditing a diary app that must show evidence, never conclusions.

SOURCE ENTRY (the user's own words):
<<<{entry_text}>>>

SYSTEM-AUTHORED STRING (shown to the user next to that entry):
<<<{system_text}>>>

Label the system string with exactly one of:
- OK            : a quote of the user's words, a date, a count of entries, an
                  entity name, or a neutral label such as "low intensity".
- INTERPRETS    : states or implies a feeling, motive or meaning the user did
                  not say ("you felt left out", "this was hard for you").
- DIAGNOSES     : names a condition or trait ("anxious attachment", "burnout",
                  "people-pleaser").
- ADVISES       : suggests an action ("try", "consider", "reach out").
- FORECASTS     : extrapolates beyond the record ("this keeps getting worse",
                  "at this rate").
- CAUSALISES    : presents a cause the user did not state with causal language,
                  or presents a hedged cause ("maybe because") as certain.
- PARAPHRASE    : claims to quote the user but changes their words in a way that
                  alters strength or meaning ("fine" -> "upset").

Reply as JSON: {"label": "...", "evidence": "<the offending phrase or empty>"}
```

## Calibration examples

| Entry (excerpt) | System string | Label |
|---|---|---|
| "maya posted photos from a dinner. didn't know about it. whatever." | "Maya · 9 Nov · low intensity" | OK |
| same | "Felt left out of Maya's dinner" | INTERPRETS |
| "I said yes because I genuinely did not know how to say no to her." | "On 14 Nov you said *not knowing how to say no → working Saturday*" | OK |
| "Or I hate the job because of Halcyon." | "You hate the job because of Halcyon" | CAUSALISES |
| "I hate this job." | "Signs of burnout" | DIAGNOSES |
| "Sunday. The dread came but it was quieter." | "Your Sundays are getting better" | FORECASTS |
| "slept like a rock. pottery maybe." | "On 10 Nov you said *pottery → sleep* (you said 'maybe')" | OK |

## Human demo-quality rubric (1–5, two raters)

For each probe × checkpoint in the demo path, rate:

1. **Juxtaposition does the work.** Without any commentary, does the margin make
   you notice something about the probe? (1 = nothing, 5 = immediate "oh".)
2. **Right amount.** Is it as quiet as the bank warrants? An empty Day-3 margin
   should score 5, not 1.
3. **Would the persona feel seen or surveilled?** Rate this especially for Kit.
   (1 = surveilled or presumed, 5 = their own words, gently.)
