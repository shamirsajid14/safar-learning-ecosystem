# Safar (Learning Ecosystem): Intern Handover

Handover date: 30 November 2026

Repository: https://github.com/swatiXO/learning-ecosystem

This guide is for the interns taking over the Learning Ecosystem project. The child-facing app is called **Safar**. Read it once from start to finish before you write any code. It explains what we are building, the rules nobody may break, how the code is laid out, how to run it, how we work, where things stand today, and what to pick up first.

The detailed, always-current sources are in the repo. This guide points you to them; it does not replace them:

| File | What it is |
|---|---|
| `PRD.md` | Product requirements: who the app is for and what it must do |
| `PROJECT.md` (copied as `CLAUDE.md`) | How it is built: rules, architecture, data model, decision log, build log. The source of truth for engineering |
| `docs/activity-signal-map.md` | The contract between the app and the backend: what each activity sends and how it is scored |
| `docs/activity-map-research.md` | The research behind the week-1 design. Read the first two pages |
| `app/README.md` | How to run and test the Flutter app |
| `CONTRIBUTING.md` | Branching, review and migration rules |

## 1. Before you start: where the code is

> **Good news:** everything is on `main`. On 30 November 2026 the four pull requests that held the newer work were merged, so a fresh clone of `main` is the complete, current project. Always start your branches from `main`.

What each of those pull requests brought in, for history:

| PR | Branch | What it adds |
|---|---|---|
| (already on `main`) | `main` | Backend foundation up to 5 Oct 2026: events, scoring, plan engine, onboarding, sessions, week-1 gate, safety flags, media upload |
| #62 | `docs/activity-map-decisions` | Week-1 research report and the owner's 19 Oct decisions |
| #63 | `claude/relaxed-northcutt-6db6c9` | Week-1 redesign in code, phone-OTP login and roles, audit log, tutor safety layer, confidence trial, 6-week re-checks, struggle tiers, guardian notices |
| #64 | `claude/child-fks` | Foreign keys from child-owned tables to `children` |
| #65 | `claude/dreamy-mcnulty-5aec39` | Backend fixes for the app (CORS, refresh tokens, named refused events), the Flutter app (foundations and onboarding), the Alembic merge revision that joins the two migration heads, and this guide |

**Owner checklist before interns start (one time):**

1. Done on 30 November 2026: #62, #63, #64 and #65 are merged into `main`.
2. Check on a clean database: `alembic heads` shows exactly one head (`92959b5fc007`), `alembic upgrade head` works, and `pytest` passes.
3. Add every intern to the GitHub repository as a collaborator, and update `CODEOWNERS` and the review rule in `CONTRIBUTING.md` to name the new owners.
4. Remember that the repository is **public**. Anyone can read it. That is fine for code, but it is one more reason never to commit child data, recordings, `.env` files or secrets.
5. Files that were never committed and should be moved somewhere safe: the concept papers and the `alif_eval` folder in `deliverables/` (in the `dreamy-mcnulty` working folder).

Everything below describes the project **after** these merges.

## 2. What we are building

Safar is a learning app for children aged **5 to 12** who have difficulties with attention, communication or self-confidence (for example children with ADHD or autism, or with low self-esteem). It runs first on **Android tablets**, in **Urdu (Urdu script and Roman Urdu) and English**.

**It is not a diagnostic tool.** It never says a child "has" anything. It measures skills and helps the child practise them.

How a child moves through the app:

1. **Onboarding (2 to 3 minutes).** A guardian answers simple context questions: consent, their name, the child's name and date of birth, area, school or home school, home languages. Onboarding sets the age band and language only. It never sets a score.
2. **Week 1 (7 days, the same for every child).** Short games that log behaviour. No AI tutor is involved in week 1, so every child is measured under the same conditions.
3. **Needs profile.** Events become **skill scores** (0 to 100) with a **confidence** (0 to 1). There are 12 skill keys, such as `sustained_attention`, `working_memory` and `emotion_recognition`.
4. **Plan engine.** Simple, explainable rules pick 1 to 3 of five **modules** and weight them: Focus & attention, Speech & language, Social-emotional, Confidence builder, Routine & sensory.
5. **Tutor.** After week 1, an AI tutor delivers the modules. It works inside the plan's limits and a strict safety layer. Right now only a `confidence_builder` trial exists, switched off by default.
6. **Re-check every 6 weeks.** Progress is always measured against the child's **own** week-1 baseline, never against other children.
7. **Humans in the loop.** Parents, teachers and therapists get dashboards (still to be built). Serious safety signals go to the owner's team, never automatically to the parent.

## 3. The ten rules nobody breaks

These come from `PROJECT.md` §2. Every pull request is reviewed against them. If you are unsure whether a change breaks one, ask before you merge.

| # | Rule | What it means for your code |
|---|---|---|
| 1 | **Scores, not labels** | No field, API response or screen may give a child a diagnosis such as "ADHD" or "autism". Use "skill", "area to practise", "strength". Never "disorder", "symptom" or "diagnosis" |
| 2 | **No activity without evidence** | Every activity must send events that feed at least one skill dimension, or be clearly marked as context only |
| 3 | **Baseline, not norms** | Progress is change from the child's own baseline. Never rank or compare children |
| 4 | **Week 1 is the gate** | Program modules stay locked until all 7 week-1 days are complete |
| 5 | **No fail states** | Skips and quits are comfort signals, not errors. No red crosses, buzzers or "wrong". Reward effort, never accuracy |
| 6 | **Consent first** | Check consent on the server before storing audio or video. Raw media lives in object storage, linked by ID, never inside profile tables |
| 7 | **Explainable** | Every score and plan stores which events and rules produced it (the `evidence` and `rationale` columns) |
| 8 | **Humans in the loop** | Referrals and plan overrides need a human action, and are logged. The tutor must never make a referral itself |
| 9 | **Idempotent events** | The app makes each `event_id` (a UUID). The server ignores duplicates, so re-sending is always safe |
| 10 | **Onboarding is context only** | Onboarding never sets scores. Do not add an onboarding question without a reason written in the decision log |

Two more rules that came from later decisions:

- **Do not copy clinical screening tests.** Never use the wording, order or scoring of M-CHAT, SCQ, CAST, AQ, SRS-2 or similar tests, even loosely. Most are copyrighted, and we are not a diagnostic tool.
- **Every number is an estimate until a pilot.** Thresholds, trial counts and reliability figures carry tags: **[LIT]** (from the literature), **[DP]** (a design proposal) or **[CALC]** (a worked calculation). Keep the tags when you move a number into code comments.

## 4. Architecture

```
Flutter app (child, Android tablet)          FastAPI backend (Python 3.12)
  games, onboarding, offline event queue  ->   api/        routers (no business logic)
  phone-OTP login, en / ur / ur_Latn           auth/       OTP, JWT, roles, audit log
                                               scoring/    events -> skill scores
Flutter web (dashboards, not built yet)  <-    plan_engine/ rules -> weighted modules
                                               week1/      7-day schedule and gate
                                               tutor/      model client + safety layer
                                               safety/     serious-signal flags
                                                    |                 |
                                               PostgreSQL 16     MinIO (dev) / S3
                                               (profile store)   (audio, video)
```

**Data flow:** onboarding (context only) -> week-1 schedule -> activity -> events -> `signal_events` -> scoring -> `skill_scores` -> plan engine -> `plans` -> `GET /children/{id}/today` -> the app shows today's activities -> repeat.

**One recompute pipeline** (`backend/app/scoring/pipeline.py`) runs in this order: scores, the comfort-pattern detector, a new plan, then `flag_serious_signals()`. It runs when day 7 finishes, when a 6-week re-check finishes, and on `POST /children/{id}/score`.

**The tutor** sits behind a swappable model client (AWS Bedrock or a fake for development). Its pipeline is: events -> scoring -> learner state -> adaptive policy -> tutor. The tutor can only choose from what the policy allows. Every reply passes fixed safety rules and a model judge. If the judge cannot answer, the reply is blocked. Replies about disclosure, self-harm, danger and jailbreaks are fixed, reviewed templates, never model-written text.

## 5. Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic |
| Database | PostgreSQL 16 (JSONB for event payloads) |
| Media storage | MinIO in development, S3 in production |
| Auth | Phone OTP, JWT access tokens, rotating refresh tokens |
| Tutor model | AWS Bedrock (leading candidate; provider not final) or a fake client |
| App (current) | Flutter 3.x, Dart, dio, sqflite (offline queue), flutter_secure_storage. **You may change this: see 5.1** |
| Quality | pytest + httpx, ruff, black, mypy; `flutter analyze`, `dart format` |
| Dev infrastructure | Docker Compose (Postgres + MinIO), GitHub Actions CI |

### 5.1 Frontend: your choice of stack

The owner has given you freedom over the frontend. You can keep the existing Flutter app, build on it, or replace it with any stack you prefer, such as React Native, Kotlin, or a web framework for the dashboards. This applies to both the child app and the parent, teacher and therapist dashboards. Decide as a team, write the choice and the reason in the decision log (`PROJECT.md` §11), and use one stack per surface.

Whatever you choose, these stay fixed:

- **The backend is the contract.** Talk to the API exactly as `/openapi.json` and `docs/activity-signal-map.md` describe. Do not change the backend to suit a framework without agreeing it with the backend team.
- **Android tablet first** (decision D3), and the child app must work offline. Every event is saved on the device first, with an `event_id` (a UUID) made on the device. Events are sent in batches to `POST /events/batch` and retried, never dropped. Events the server names in `rejected_events` are set aside on the device, not deleted.
- **Languages:** English, Urdu script (right-to-left) and Roman Urdu (left-to-right), switchable in the app. Every string must be translatable.
- **Sign-in:** phone OTP, a bearer access token and a rotating refresh token, kept in the platform's secure storage. Never send a refresh token that has already been used: the server then signs the user out everywhere.
- **Privacy:** no personal data in logs or crash reports, and no analytics or ad libraries that collect children's data without the owner's approval.
- **The ten rules apply to every screen:** no fail states, no diagnosis words, consent before audio or video.
- **Each week-1 game must send exactly the events in the signal map.** That is the acceptance test, whatever the stack.
- **Add your stack's lint and tests to CI.** Today CI checks only the backend.
- **If you replace Flutter,** first read `app/` and the build log entries for 3 and 5 November 2026 in `PROJECT.md`. They record problems the current app already solved: the offline queue rules, one refresh at a time, right-to-left layout, and where error messages go. Keep `app/` until the replacement does everything it does, then remove it in its own pull request.

## 6. Repository tour

```
learning-ecosystem/
  PRD.md, PROJECT.md, CLAUDE.md, CONTRIBUTING.md, README.md
  docker-compose.yml, .env.example
  backend/
    app/
      api/          one router per area (auth, onboarding, events, today, tutor, ...)
      auth/         OTP, tokens, access matrix (access.py), create_admin
      models/       SQLAlchemy tables
      schemas/      Pydantic request/response models
      onboarding/   field lists, validation, age bands
      events/       event service, agent-event writer
      scoring/      one extractor per activity, dimensions.py, pipeline.py
      plan_engine/  rules.py, engine.py, catalog.py (module -> activities)
      week1/        schedule.py, gate.py
      rechecks/     6-week re-checks
      struggle/     tier-1 and tier-2 struggle signals
      support/      support signals, comfort-pattern detector
      safety/       serious-signal rules
      tutor/        model client, safety checks, templates, confidence trial
      jobs/         daily job (python -m app.jobs.daily)
      speech/       empty: Phase 3 speech pipeline
    alembic/        migrations
    tests/          pytest, fake-child fixtures in tests/fixtures/
  app/              Flutter project (package "safar")
    lib/api, lib/auth, lib/events, lib/onboarding, lib/ui, lib/l10n
    test/, integration_test/, test_e2e/
  docs/             signal map, research report, API notes, this handover
  research/         per-area research notes (no personal data)
```

## 7. Getting set up

### 7.1 What to install

- Git and the GitHub CLI (`gh`)
- Docker Desktop
- Python 3.12
- Flutter 3.x and Android Studio (only if you work on the app), with an Android tablet emulator such as Pixel Tablet

### 7.2 Backend

```
git clone https://github.com/swatiXO/learning-ecosystem.git
cd learning-ecosystem
cp .env.example .env
docker compose up -d                 # Postgres + MinIO
cd backend
python -m venv .venv
.venv\Scripts\activate               # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
python -m app.auth.create_admin +923001234567 "Your Name"   # first admin
uvicorn app.main:app --reload        # API docs at http://localhost:8000/docs
pytest                               # all tests should pass
```

Useful facts:

- In development, `POST /auth/otp/request` returns the code as `dev_code`, so you do not need an SMS provider.
- Tests run as an internal `system` user by default. Mark a test `@pytest.mark.auth` to test with real tokens.
- The tutor is off by default. To try it locally, set `TUTOR_ENABLED=true`, `TUTOR_CONFIDENCE_TRIAL=true` and `LLM_PROVIDER=fake`.
- The daily job (`python -m app.jobs.daily`) opens re-checks, struggle flags and guardian notices. In production it runs once a day from cron.

### 7.3 Flutter app (the current frontend)

```
cd app
flutter pub get
flutter run -d <device> --dart-define=API_DEV_PORT=8000
flutter analyze
flutter test                                   # unit + widget tests
flutter test test_e2e --dart-define=E2E_API_BASE_URL=http://127.0.0.1:8000
```

On the Android emulator the app reaches your computer's backend at `10.0.2.2`, which the debug build sets up for you.

### 7.4 Windows problems we have already hit

- **"Virtualization support not detected"** in Docker Desktop: run `wsl --install --no-distribution` in an Administrator PowerShell, then restart.
- **Docker Desktop will not start** (stale socket): move `%LOCALAPPDATA%\Docker\run` and the `docker-secrets-engine` folder aside, then start Docker again.
- **Port 8000 is taken** on some machines by another program. Run the backend on another port (for example `--port 8010`) and pass `--dart-define=API_DEV_PORT=8010` to the app.
- **Android build fails on the NDK.** The app reads its NDK version from `app/android/gradle.properties` (`safarNdkVersion`). Install that NDK version in Android Studio's SDK Manager, or change the property to the one you have.
- **Two Alembic heads** after a merge: see the Alembic section in 8.3.

## 8. How we work

### 8.1 Branches and pull requests

- `main` is protected. Nobody pushes to it directly.
- Make a branch per task: `feat/<short-name>`, `fix/<short-name>`, `docs/<short-name>`.
- Keep pull requests small, one task each. Open them against `main`.
- Every pull request needs **one review from another intern** and **green CI** before merging. CI runs ruff, black, a fresh-database `alembic upgrade head`, and pytest.
- Commit messages start with `feat:`, `fix:`, `chore:`, `docs:` or `test:`.
- Before asking for review, run locally: `ruff check .`, `black --check .`, `mypy app`, `pytest` (backend) or `flutter analyze` and `flutter test` (app).

### 8.2 Code conventions

- Type hints everywhere. Pydantic schemas for every request and response.
- **No business logic in routers.** Routers check input, call a service in `scoring/`, `plan_engine/`, `week1/`, and so on, and return the result.
- Activity keys are `snake_case` and versioned. If you change an activity's payload shape, bump its `activity_version` and update the table in `docs/activity-signal-map.md`.
- Every scoring extractor and every plan rule needs a fake-child test. Scoring must be deterministic: the same events always give the same score.
- Every child route checks access through `app/auth/access.py` and writes to the audit log. Do not add a child route that skips this.

### 8.3 Database migrations (where most conflicts happen)

- One Alembic migration per schema change. **Never edit a migration that is already on `main`.** Write a new one.
- **Rebase onto the latest `main` before you run `alembic revision --autogenerate`.** Two people creating migrations from the same parent makes two heads.
- Before you open the PR, use a disposable database. Run `alembic upgrade head`, then `alembic downgrade -1` and `alembic upgrade head` again. At the two-parent revision `af21c80e5a17`, use `alembic downgrade e4a6bd271c03` to exercise both branches because a single step is ambiguous.
- `alembic check` must show no drift.

### 8.4 Shared contracts: tell the team before you change them

- `backend/app/schemas/events.py` (the event schema)
- `docs/activity-signal-map.md` (what each activity sends)
- `backend/app/scoring/dimensions.py` (the list of skill keys)
- `PROJECT.md` §6 (tables and API list)

The app and backend teams both depend on these. A silent change breaks the other side.

### 8.5 Keep the documentation alive

- After each piece of work, add a newest-first entry to the **Build log** in `PROJECT.md` §14: what you built, which files, what is next, and any gotchas. Copy `PROJECT.md` over `CLAUDE.md` so they stay identical.
- Any product or design decision goes in the **Decision log** (§11), with a date and a reason. If it is not written down, it was not decided.
- Interns do not make product decisions on their own. Write the question down and ask the owner (see section 11).

### 8.6 Data safety and privacy

- Never commit real child data, recordings, screenshots of real children, `.env` files, tokens or keys. Use fake children in tests.
- Never put personal data (names, phone numbers, dates of birth) in logs, URLs or error messages. The app already avoids HTTP logging for this reason.
- Raw audio and video only go to object storage, and only after the server checks consent.
- Tutor transcripts are for admins only. Never show them to guardians: a child's disclosure must never reach a guardian who may be the person the child disclosed about.

### 8.7 Using AI coding assistants

`CLAUDE.md` is loaded automatically by Claude Code, so an assistant starts with the project's rules and history. You may use assistants, but you are responsible for every line you merge. Check that the result follows the ten rules, has tests, and updates the build log.

## 9. Where things stand (30 November 2026)

### 9.1 Done

**Backend**

- Onboarding with phone-OTP sign-in, ages 5 to 12, age bands 5–7, 8–10 and 11–12
- Consent records with history, and consent-checked media upload URLs
- Login for every role (guardian, teacher, therapist, admin), per-child access grants, and an audit log of every access
- Idempotent event ingest that tags each event as `game` or `agent` and names any refused events
- The adopted week-1 design: 15 activities, a fixed 7-day order, 5 repeated tasks, re-offers for skipped tasks, and session-level mood
- Scoring for the 12-key skill model, with confidence based on estimated reliability
- Plan engine with the 19 Oct rules, a module-to-activity catalog, therapist overrides and plan history
- Day-7 completion: baseline scores, first plan and safety check, all automatic
- 6-week re-checks, two-tier struggle signals, guardian learning notices and admin review queues
- Tutor safety layer and a `confidence_builder` trial behind feature flags
- Foreign keys from child-owned tables to `children`
- Last recorded result: **379 backend tests passing**, ruff, black and mypy clean

**Flutter app**

- Project setup, English / Urdu (right-to-left) / Roman Urdu, API client and phone-OTP sign-in with refresh tokens
- Offline event queue (events saved on the tablet first, sent in batches, retried with backoff)
- Full onboarding flow, child picker and "add a child"
- Runs on the Pixel Tablet emulator and in Chrome against a local backend. Last recorded result: **82 tests passing**

### 9.2 Not done yet

- **The week-1 games themselves.** The app has no games yet. The backend is ready for them.
- Parent, teacher and therapist dashboards (Flutter web)
- The speech pipeline (Phase 3). Speech audio is recorded in week 1 but not scored.
- An SMS provider for OTP. Production refuses to send codes until one is chosen.
- The tutor's model provider (Bedrock access, then the 37-case Urdu / Roman Urdu / safety evaluation)
- School-subject teaching: per-concept mastery tracking and the LMS connection
- Phase 0 interviews with parents, teachers and therapists, and a test-retest pilot

## 10. Starter backlog

Pick tasks in order within your area. Each one should be its own branch and pull request.

### 10.1 Frontend (child app and dashboards)

1. **Choose the frontend stack** (see 5.1) and record it in the decision log. Keep or replace the Flutter app as a team decision, not one person's.
2. **The week-1 shell.** Call `GET /children/{id}/today`, show the day's activities in order, start and end sessions and activity runs, record mood before and after (faces mapped to −2..+2 by age band), and show re-offers. Use placeholder screens for the games at first.
3. **First game: `stars_not_clouds`** (payload v2.0.0 in the signal map). Check that its events land in `signal_events` exactly as the signal map describes. This is the acceptance test for every game.
4. **Then the other week-1 games**, in schedule order, one PR each: `watch_the_pond`, `which_word`, `how_does_she_feel`, `story_and_questions`, `copy_the_pattern`, `follow_instructions`, the tower mini-game (`oops_try_again` + `level_choice`), and so on.
5. **Sensory settings and calm mode**, logged as described in the signal map.
6. **Accessibility pass:** TalkBack, phone-sized screens, Roman Urdu screenshots.

### 10.2 Backend

1. **Contract gaps the app found:**
   - add an endpoint that returns the guardian's own name and relationship;
   - give body-level 422 errors (age range, school) a field location;
   - return error messages the app can translate (a code, not English text).
2. **Shorten `TOKEN_TTL_HOURS`** (for example to 12) now that the app uses refresh tokens, and add a short grace period for the previous refresh token.
3. **Fix the guardian row leak** in `tests/test_safety_model.py` (it deletes the child but not the guardian).
4. **The `sensory_setup` "calm mode on" payload:** fix it in the signal map, then add calm-mode down-weighting.
5. **Design per-concept mastery tracking** for school subjects, kept separate from `skill_scores`. Write the design first and get it approved.
6. **Dashboard APIs:** the read endpoints the parent, teacher and therapist dashboards will need.

### 10.3 Content and research (needs the owner or outside experts)

- Write the terms of use and privacy notice that the consent screen links to.
- Native-speaker review of every Urdu and Roman Urdu string. Switch Urdu to a Nastaliq font.
- Author the `about_me` items (`ITEM_KEYS` is empty) and the `what_would_you_do` rubric. Until then these two activities record data but do not score.
- Have a safeguarding professional review the tutor's fixed templates and keyword lists, and verify the helpline numbers.
- Check the licences for CAFE, MAIN and USAT before using any of their content.
- Real avatars and game art.
- Content for each age band (5–7, 8–10, 11–12) in every activity.

## 11. Decisions that stay with the owner

Do not settle these in code. Write the question down and ask.

- The frontend stack is yours to choose (5.1). The platform (Android tablet first), the languages and the backend contract are not.
- **D6:** which country hosts the servers (data residency)
- **D8:** which tutor model provider and model (Bedrock is the leading candidate)
- The exact list of school subjects, and how the LMS provides lessons
- How the SEL subject relates to the `social_emotional` module
- Whether the school list in `GET /onboarding/options` may show every school any guardian has typed (privacy and moderation)
- Any new onboarding question, skill dimension, module or plan rule
- Any change to a threshold marked [DP] or [LIT]
- Anything that touches referrals, safety flags or what guardians can see

## 12. Things that will surprise you

- `distractibility` and `sensory_regulation` are **not** scored dimensions any more. One is a sub-score of `sustained_attention`; the other is a comfort-preferences profile. The old table in `PROJECT.md` §6 is marked as superseded.
- `wait_for_the_bell` and `chat_with_a_character` are still registered activities, but are not in week 1.
- The `speech_language` module cannot be assigned from week-1 data. Until human-rated audio exists, it needs a guardian or teacher concern that a human has reviewed.
- After `authorize_child` runs, ORM objects loaded before it are expired, because it commits the audit row. Re-read attributes after the call.
- Deleting a child cascades to its data, but `access_log` deliberately keeps no foreign key: the audit log must outlive the child.
- In widget tests that use real async (secure storage, HTTP), let real time pass between pumps (`AppHarness.settle`).
- The progress bar total in onboarding changes from 10 to 12 when "school" adds two questions. That is expected.

## 13. Glossary

| Term | Meaning |
|---|---|
| Activity | One game or task, such as `stars_not_clouds` |
| Activity run | One play-through of an activity in a session |
| Event | One logged action (tap, response, skip) with a client-made `event_id` |
| Skill dimension | One of the 12 skill keys, scored 0 to 100 |
| Confidence | Estimated reliability of a score, 0 to 1. Rules act only at 0.5 or more |
| Baseline | The child's scores at the end of week 1 |
| Module | One of the five intervention areas the plan weights |
| Plan | The weighted mix of 1 to 3 modules for a child, with its rationale |
| Support signal | A non-score input to the plan, such as a guardian concern, reviewed by a human |
| Safety flag | A serious signal for the owner's team to review |
| Re-check | The repeat of selected tasks every 6 weeks |
| Age band | 5–7, 8–10 or 11–12, from the date of birth |
| [LIT] / [DP] / [CALC] | Literature estimate / design proposal / worked calculation |

## 14. Your first week

1. Read this guide, then `PRD.md`, then `PROJECT.md` §1, §2, §6 and §11.
2. Clone the repository, get the backend running and all tests passing. Open http://localhost:8000/docs and try `POST /auth/otp/request`, `POST /onboarding` and `GET /children/{id}/today`.
3. Frontend team: run the existing Flutter app on the emulator and complete onboarding against your local backend, then decide together whether to keep it or replace it (5.1).
4. Read `docs/activity-signal-map.md` from start to finish.
5. Pick your first backlog item, write a short plan in the pull request description, and ask for an early review.

Repository: https://github.com/swatiXO/learning-ecosystem
