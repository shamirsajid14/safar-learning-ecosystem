# Activity → signal → skill map

For each activity: the event types it emits, the shape of `payload` for each, and which skill dimension it feeds. This is the contract between the Flutter app, the events API and scoring (PROJECT.md §6 and §9).

**Status: rewritten 2026-10-19 for the adopted week-1 design** (`docs/activity-map-research.md`; decision log rows dated 2026-10-19). The research basis for every choice below is in that report. Every reliability figure, trial count and threshold is a placeholder tagged **[LIT]** (literature estimate from a different population), **[DP]** (design proposal) or **[CALC]** (illustrative calculation), until a test-retest pilot replaces it.

## How a score's confidence is computed

Every extractor uses `app/scoring/common.py`:

```
confidence = min(cap, SpearmanBrown(r0, n / n0)) × product(quality factors)
```

- `r0` is the task's reference reliability at `n0` trials (listed per activity below). `n` pools every run of the task, so a repeat run lengthens the test and raises the score's confidence.
- The quality factors are in [0, 1]:
  - `completion`: n / (n + Σ `trials_remaining` on `quit` events).
  - `fast_responses`: 1 − the share of responses under 200 ms [DP], where reaction times exist.
- Every component is stored in `skill_scores.evidence.confidence_components`.
- The plan engine's `confidence ≥ 0.5` gate therefore means "estimated reliability of at least .5".

When several tasks feed one dimension, `recompute_scores` writes **one** row per dimension. The score is the confidence-weighted mean of the tasks, and the confidence is the confidence-weighted mean of their confidences [DP]. Each task's result is kept in `evidence.components`. No Spearman–Brown gain is claimed across different tasks, because they are not parallel forms.

**Quits and skips** (rule #5): a score uses completed trials only. A quit lowers confidence through `completion` and is never turned into a low score. A `quit` event may carry `{"trials_remaining": int}`.

## Skill model (12 keys)

| Key | Week-1 status | Sources |
|---|---|---|
| `sustained_attention` | scored | watch_the_pond ×2 (clean trials) |
| `impulse_control` | scored | stars_not_clouds ×2 |
| `working_memory` | scored | copy_the_pattern ×2 (`wm_visuospatial`), follow_instructions (`wm_verbal`) |
| `auditory_comprehension` | scored | story_and_questions; follow_instructions only if the vocabulary check passed |
| `reading_comprehension` | scored for readers only | read_and_answer (decoding-gated) |
| `speech_perception` | scored (**new**) | which_word |
| `emotion_recognition` | scored | how_does_she_feel ×2 |
| `social_problem_solving` | scored (**new**) | what_would_you_do (once the reviewer-panel rubric exists) |
| `self_confidence` | scored (provisional composite) | oops_try_again ×3 today; about_me and level_choice once their content exists |
| `articulation` | captured, no week-1 score | name_the_picture audio |
| `expressive_language` | captured, no week-1 score | speak_this_line, name_the_picture, retell_the_story audio |
| `social_communication` | reserved | none in week 1 |

Not dimensions any more:
- `distractibility` is the `distractor_cost` evidence sub-score of `sustained_attention`.
- `sensory_regulation` is a comfort-preferences profile and is never scored.

The authoritative list is `app/scoring/dimensions.py`. `recompute_scores` raises an error if an extractor ever writes a dimension that isn't scored.

## Week-1 schedule

`app/week1/schedule.py`. The order is fixed, and so is each activity's position within its day. Attention tasks come first on the days they appear.

| Day | Activities |
|---|---|
| 1 | sensory_setup → stars_not_clouds → which_word |
| 2 | watch_the_pond (distractor set A) → how_does_she_feel (set A) → story_and_questions (stories 1–2) |
| 3 | copy_the_pattern → follow_instructions → tower mini-game (oops_try_again, level_choice) |
| 4 | stars_not_clouds → speak_this_line → name_the_picture |
| 5 | what_would_you_do → about_me → tower mini-game |
| 6 | watch_the_pond (distractor set B) → how_does_she_feel (set B) → story_and_questions (stories 3–4) |
| 7 | copy_the_pattern → read_and_answer → retell_the_story → tower mini-game |

- **The tower mini-game** is one game that logs two activity keys, each with its own activity run: `oops_try_again`, then `level_choice`.
- **Mood** is session-level. Send it as `mood_before` on `POST /sessions` and `mood_after` on `PATCH /sessions/{id}`.
  - Proposed valence scale [DP]: −2..+2. Ages 5–7 get 2 faces, 8–10 get 5 faces, 11–12 get 5 faces plus an optional arousal choice.
  - Mood is never scored. It is a covariate and a delivery trigger.
- **Not in week 1:**
  - `wait_for_the_bell` and `chat_with_a_character` are deferred. They stay registered, but are not scheduled, scored or catalogued.
  - `distraction_garden` is gone; it is now a condition inside `watch_the_pond`.
  - `mood_check_in` is gone; mood is recorded at session level instead.

---

## `stars_not_clouds` — scored, `app/scoring/stars_not_clouds.py`

Go/no-go, two runs (days 1 and 4).

| event_type | payload | feeds |
|---|---|---|
| `tap` | `{"target": "star"\|"cloud", "reaction_ms": int}` | `impulse_control` |

- **Score:** 100 × (1 − cloud taps / valid taps). Correctness comes from `target` on the server; the client's `correct` flag is ignored.
- **Evidence:** RT coefficient of variation on star taps (`go_rt_cv`). It is a skill signal, never a marker, and is not scored.
- **Confidence:** r₀ .65 at n₀ 80 [LIT Clark et al. 2023, ages 5–6 ω], cap .85. Quality factors: completion and fast responses.
- **Follow-up:** commission rate per no-go *trial* and d′ need per-trial events (withheld no-go trials currently emit nothing). That will be a v2 payload.

## `watch_the_pond` — scored, `app/scoring/watch_the_pond.py`

Rare-target CPT, two runs (days 2 and 6). It hosts the distractor condition.

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"time_bucket": int, "correct": bool, "distractor": bool}` | `sustained_attention` |

- **Distractors:** about 10% of trials [LIT Forster] carry a visual pop-up or novel sound (`distractor: true`). The schedule is fixed and the same for every child, with a different fixed set on each run.
- **Score:** 100 × accuracy on clean trials only.
- **Evidence:**
  - `distractor_cost`: clean accuracy minus distractor accuracy, in points. Provisional; it replaces the old `distractibility` dimension.
  - `exploratory_half_decrement`: first half minus second half, per run. Logged only, because it rests on about 15 targets per half [CALC].
- **Confidence:** r₀ .65 at n₀ 80 [LIT Clark], cap .85.

## `follow_instructions` — scored, `app/scoring/follow_instructions.py`

Gathercole's following-instructions paradigm, day 3.

| event_type | payload | feeds |
|---|---|---|
| `response` (vocabulary pre-check) | `{"phase": "vocab_check", "correct": bool}` | gate for `auditory_comprehension` |
| `response` (trial) | `{"n_steps": int, "steps_followed": int, "reaction_ms": int}` | `working_memory` (`wm_verbal`), `auditory_comprehension` |
| `hint` | `{}` (repeat requested) | evidence only |

- **Score:** partial credit, 100 × steps followed / steps presented. `steps_followed` counts actions in the correct serial position.
- **`auditory_comprehension`** gets the same score only when every vocabulary check passed. A failed check is a language flag in evidence (`vocab_check`), not a score.
- **Repeat requests** are logged separately from errors and are no longer a penalty.
- **Confidence:** r₀ .6 at n₀ 10 [DP], cap .75.

## `copy_the_pattern` — scored, `app/scoring/copy_the_pattern.py`

Corsi block-tapping, two runs (days 3 and 7).

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"sequence_length": int, "correct_order": bool}` | `working_memory` (`wm_visuospatial`) |

- **Score:** the longest correct length in each run (`span_per_run`), averaged across runs and scaled so a span of 10 is 100. The cap is a placeholder until it is checked against per-year Corsi norms.
- **Confidence:** r₀ .5 at n₀ 10 [DP: "at most ~.5 after one run"], cap .75.

## `story_and_questions` — scored, `app/scoring/story_and_questions.py`

Narrative listening comprehension, 4 stories (days 2 and 6).

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"correct": bool, "question_type": "literal"\|"inferential", "social": bool, "after_replay": bool}` | `auditory_comprehension` |
| `hint` | `{}` (the one allowed replay) | evidence |

- **Score:** 100 × proportion correct on first-attempt answers.
- **Evidence:** answers given after a replay are scored separately (`after_replay_score`). Literal, inferential, social and non-social sub-scores are stored too.
- **Confidence:** r₀ .70 at n₀ 30 [LIT Santos et al. 2015], cap .85. That gives about .28 at 5 items and about .66 at 25 [CALC].

## `read_and_answer` — scored for readers only, `app/scoring/read_and_answer.py`

Decoding-gated reading, day 7. Payload v2: this is a breaking change from v1.

| event_type | payload | feeds |
|---|---|---|
| `response` (probe) | `{"phase": "decoding_probe", "level": "none"\|"letter"\|"word"\|"sentence"\|"story"}` | gate |
| `response` (passage) | `{"phase": "passage", "correct": bool, "time_on_task_ms": int}` | `reading_comprehension` |
| `hint` | `{}` (tap-to-hear a word) | evidence |

- **Gate:** the highest probe level must be `sentence` or above. Otherwise **no score is written** ("insufficient evidence"), never a low score. The app should end the task after the roughly 1-minute probe for non-readers.
- **Score:** passage accuracy.
- **Confidence:** r₀ .7 at n₀ 20 [DP], cap .85.
- **Follow-up:** gating and scoring separately per language.

## `which_word` — scored, `app/scoring/which_word.py`

Minimal-pair discrimination, day 1. It feeds `speech_perception`, **not** `articulation`.

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"target": str, "selected": str, "reaction_ms": int}` | `speech_perception` |

- **Score:** chance-corrected, 100 × max(0, (p − .5) / .5). Correctness is `target == selected`, worked out on the server.
- **Confidence:** r₀ .6 at n₀ 20 [DP], cap .85. Quality factors: completion and fast responses.
- **Does not drive the plan:** low `speech_perception` never triggers `speech_need`.

## `how_does_she_feel` — scored, `app/scoring/how_does_she_feel.py`

Emotion labelling with illustrated South Asian faces, two runs (days 2 and 6, sets A and B). Payload v2.

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"target": emotion, "selected": emotion, "reaction_ms": int}` | `emotion_recognition` |

- **Score:** one aggregate accuracy. Correctness is worked out on the server; any client `correct` flag is ignored.
- **Evidence:** per-emotion accuracy only.
- **Confidence:** r₀ .88 at n₀ 114 [LIT PMC8645551], cap .85. That gives about .49 for one 15-trial session and about .66 after both [CALC].

## `what_would_you_do` — built, scores once the rubric exists, `app/scoring/what_would_you_do.py`

SIP vignettes, 6–8 scenes on day 5. It feeds `social_problem_solving`.

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"scene_id": str, "context_type": str, "chosen_function": "assertive_prosocial"\|"help_seeking"\|"withdraw"\|"retaliate", "intent"?: "accident"\|"on_purpose"\|"dont_know"}` | `social_problem_solving` |

- **Score:** 100 × the share of choices that are context-appropriate, among scenes the rubric covers.
- **Rubric:** `SCENE_RUBRIC` maps each scene to its appropriate functions and is set by a Pakistani reviewer panel.
  - It is **empty until the panel meets**, so production writes no score yet.
  - Help-seeking from an elder counts as competent in many scenes.
- **Evidence:** the response profile and intent answers. These are descriptive, never a penalty.
- **Confidence:** r₀ .5 at n₀ 8 [DP], cap .7.

## `oops_try_again` — scored, `app/scoring/oops_try_again.py`

Persistence after a setback, inside the tower mini-game, three setbacks (days 3, 5 and 7).

| event_type | payload | feeds |
|---|---|---|
| `retry` | `{"setback_id": str, "time_to_retry_ms": int}` | `self_confidence` (facet: persistence after difficulty) |
| `quit` / `skip` | `{"setback_id": str}` ("do something else") | `self_confidence` |

- **Score:** the persistence index, 100 × setbacks followed by at least one retry ÷ setbacks. Retries are counted up to 3 per setback.
- **"Do something else"** is a comfort signal and is rewarded the same as a retry. Events without a `setback_id` (v1) each count as their own setback.
- **Confidence:** r₀ .5 at n₀ 3 setbacks [DP], cap .7.
- **Follow-up:** down-weight setbacks that coincide with low mood or calm mode.

## `level_choice` — not built (content pending)

Choice points inside the tower mini-game (days 3, 5 and 7, 2 per day).

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"choice_point": int, "chosen_level": "practice"\|"fun"\|"big_challenge", "door_position": int}` | `self_confidence` (facet: challenge calibration) |

Planned score: a calibration index, chosen level minus the level the child's demonstrated tower success supports. Picking at or slightly above that level scores highest. This needs the tower rounds' success data and the calibration rule; the extractor is a follow-up.

## `about_me` — not built (content pending)

6–8 original two-picture behaviour items, half of them reverse-keyed, on day 5.

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"item_id": str, "choice": "a"\|"b"}` | `self_confidence` (facet: self-perception) |

Planned score: the share of confidence-keyed choices, with confidence capped at .3 / .5 / .7 by age band [DP] and lowered when an acquiescence run is detected. It needs the item set and its keying first.

The `self_confidence` composite weights are planned as 20/40/40 (about_me / oops / level) for ages 5–7 and 33/33/33 for ages 11–12 [DP], once all three facets exist. Today the score is `oops_try_again` alone.

## `speak_this_line` — capture only

Sentence repetition, day 4. Audio is stored only with audio consent (rule #6). Without consent, the child gets a neutral skip.

| event_type | payload | feeds |
|---|---|---|
| `audio_captured` | `{"storage_key": str, "duration_ms": int, "onset_latency_ms": int}` | `expressive_language` (scored later) |
| `skip` | `{}` (no response or no consent) | comfort signal |

No score is written until there is a human rating rubric (Phase B) and then ASR scoring (Phase C).

## `name_the_picture` — capture only

Confrontation naming, 15–20 items with target phonemes, day 4.

| event_type | payload | feeds |
|---|---|---|
| `response` | `{"item_id": str, "reaction_ms": int}` (onset latency) | `expressive_language` (evidence, scored later) |
| `audio_captured` | `{"storage_key": str, "item_id": str}` | `articulation` (scored later) |

The old latency-based `expressive_language` score has been removed. Any latency-only evidence will be capped at confidence ≤ 0.3 when scoring returns.

## `retell_the_story` — capture only

MAIN-style six-picture retell, one story, day 7.

| event_type | payload | feeds |
|---|---|---|
| `audio_captured` | `{"storage_key": str, "duration_ms": int}` | `expressive_language` (scored later) |

## `sensory_setup` — context, never scored

Comfort preferences, set on day 1 and re-offered with one tap at each session start.

| event_type | payload | feeds |
|---|---|---|
| `setting_changed` | `{"setting": str, "value": str, "context": str}` | comfort profile |

Settings drive delivery straight away and are logged as a measurement covariate. A frequent pattern, such as many calm-mode toggles or quits after loud tasks, can become an `app_pattern` support signal for a human to confirm (below).

No detector exists yet. Its thresholds are open, because there is no baseline yet for how often typical children toggle settings out of novelty.

## Deferred (registered, not in week 1)

- **`wait_for_the_bell`:** delay aversion. There is no child reliability data, and early taps are ambiguous.
- **`chat_with_a_character`:** turn-taking. Latency is not a competence proxy, and content needs the speech pipeline. It will feed `social_communication` later.

## Support signals: the non-score inputs to the plan engine

`speech_need` and `sensory_need` can't fire from week-1 scores, so they read **support signals** instead (`support_signals` table). None of these are onboarding questions (rule #10).

| Kind | Origin | Status on arrival | Fires its rule when |
|---|---|---|---|
| `speech_concern` | guardian, teacher | `pending_review` | a human reviewer confirms it (rule #8) |
| `sensory_need` | guardian, therapist | `confirmed` (the input is itself the human action) | on arrival |
| `sensory_need` | app_pattern | `pending_review` | a human reviewer confirms it |

Endpoints:
- `POST /children/{id}/support-signals` takes `{kind, origin, submitted_by?, note?, details?}`.
- `GET /children/{id}/support-signals` lists them.
- `PATCH /support-signals/{id}` takes `{status: confirmed|dismissed, reviewer_id}`. Allowed transitions: pending_review → confirmed or dismissed; confirmed → dismissed. Dismissed is terminal.

The API refuses `app_pattern`; only a server-side detector may create those. The confirmed signal IDs are stored in the plan's `rationale.support_signals` (rule #7).

Auth is still stubbed, so nothing yet checks the caller's role.
