# Week 1 final QA checklist

Status: Chrome final QA on 2026-12-17 completed all 25 scheduled slots and
verified the Day 7 guardian report. Android is outside this pass.

The consented Chrome run completed seven days, saved all expected events and
17 synthetic audio attachments, and generated one active plan. All eight
displayed skill scores and evidence counts matched the local database. The plan
stayed locked when the last run finished offline and opened after reconnect.

**Tower skip fix verified in Chrome.** The original skip-only fixture reported
a confidence score of 0/100. A fresh fixture skipped Try Again from Today on
Days 3, 5, and 7 and now shows **No score available**, with no saved confidence
baseline. A second fixture retried after one actual setback, chose to move on
after another, and skipped the third from Today. It scored **50/100 from two
evidence items**, with both actual choices preserved.

The supplemental Chrome checks confirmed zero stored recordings with guardian
consent off, an unscored reading passage when the decoding gate was unmet,
storybook and Tower recovery, naming skip and recovery, one deliberately
rejected Day 7 event shown as missing evidence, and baseline isolation after a
Tower re-offer and a Mango Harvest response. The guardian report loaded in Urdu
and Roman Urdu at 430 px. Device-level microphone denial and a large-text pass
remain open.

Use a local Safar backend at the current migration head and a build with
`--dart-define=WEEK1_PILOT_ACTIVITIES=true`. Use fictional learners and synthetic
or adult test speech. Run the normal child flow in Chrome and on the Android
APK. Record the build, fixture, app language, day, run ID, observed result, and
any issue. Keep child audio and identifying information out of QA logs.

For each slot, complete the activity through Today in the listed order. Check
the visible finish state, return to Today, and verify the saved run, scheduled
day, accepted events, and report output. The event counts below are for an
uninterrupted worked fixture. Counts may be lower for legitimate early exits.

| Slot | Activity | Expected saved evidence and Day 7 output | Chrome | Android |
| --- | --- | --- | --- | --- |
| 01 / D1 | Sensory Setup | Change one setting and save. Expect one `setting_changed` for that change and a `complete` marker. The setting survives reopening. Comfort context only. | [x] | [ ] |
| 02 / D1 | Stars Not Clouds | 80 responses, including withheld trials and misses. Impulse-control evidence. | [x] | [ ] |
| 03 / D1 | Which Word? | 20 target/selected responses from English audio. Speech-perception evidence. Mic permission is unnecessary. | [x] | [ ] |
| 04 / D2 | Watch the Pond, set A | 120 responses with bucket and distractor flags. Sustained-attention evidence uses clean trials. | [x] | [ ] |
| 05 / D2 | How Does She Feel?, set A | 15 responses with target and selected emotions. Emotion-recognition evidence. | [x] | [ ] |
| 06 / D2 | Story and Questions, stories 1–2 | Four responses. Replay one story deliberately and expect one `hint`; subsequent answers from that story indicate replay. Listening evidence. | [x] | [ ] |
| 07 / D3 | Copy the Pattern, set A | 10 sequence responses with sequence length and order accuracy. Visual working-memory evidence. | [x] | [ ] |
| 08 / D3 | Follow Instructions | Three vocabulary responses and eight ordered-step responses. Check working-memory evidence. Listening contribution requires passing the vocabulary check. | [x] | [ ] |
| 09 / D3 | Oops Try Again, setback 1 | Placement, retry with elapsed time, and rebuild. Persistence evidence belongs to this setback. | [x] | [ ] |
| 10 / D3 | Level Choice, choices 1–2 | Three round responses and two choice responses with IDs 1–2. Challenge-choice evidence. | [x] | [ ] |
| 11 / D4 | Stars Not Clouds, repeat | 80 responses under a separate run with its own stored trial order. Day 1 still has 80 distinct primary responses. | [x] | [ ] |
| 12 / D4 | Speak This Line | One confirmed audio attachment and its capture reference when consent is on. Recording count only. | [x] | [ ] |
| 13 / D4 | Name the Picture | Full path saves 15 distinct confirmed attachments and 15 item capture events. The report counts recordings without a naming or pronunciation score. | [x] | [ ] |
| 14 / D5 | What Would You Do? | Six scene choices with neutral completion. Report shows activity unscored. No social problem-solving score is created. | [x] | [ ] |
| 15 / D5 | About Me | Six self-reflection choices with neutral completion. Report shows activity unscored; no About Me contribution to confidence. | [x] | [ ] |
| 16 / D5 | Oops Try Again, setback 2 | Placement and retry/rebuild or the neutral move-on decision for setback 2. Evidence stays separate from Day 3. | [x] | [ ] |
| 17 / D5 | Level Choice, choices 3–4 | Three round responses and two choice responses with IDs 3–4. | [x] | [ ] |
| 18 / D6 | Watch the Pond, set B | 120 responses under the second set. Confirm set A and set B are retained as separate runs. | [x] | [ ] |
| 19 / D6 | How Does She Feel?, set B | 15 responses from the second order. Confirm Day 2 and Day 6 each contribute their own evidence. | [x] | [ ] |
| 20 / D6 | Story and Questions, stories 3–4 | Four responses from the later stories. Confirm new audio and replay handling per story. | [x] | [ ] |
| 21 / D7 | Copy the Pattern, set B | 10 sequence responses from the second set. Both scheduled runs feed visual working memory. | [x] | [ ] |
| 22 / D7 | Read and Answer | Full path saves three decoding-probe responses and three passage responses. Reading comprehension is scored only at sentence level or above with passage evidence. | [x] | [ ] |
| 23 / D7 | Retell the Story | Six numbered scene cards and one confirmed attached recording. Report shows a recording and no expressive-language score. | [x] | [ ] |
| 24 / D7 | Oops Try Again, setback 3 | Placement and retry/rebuild or the neutral move-on decision for setback 3. Evidence stays separate from Days 3 and 5. | [x] | [ ] |
| 25 / D7 | Level Choice, choices 5–6 | Three round responses and two choice responses with IDs 5–6. Once the day is finalized, Week 1 results and the next plan become available. | [x] | [ ] |

## Cross-slot checks for the final pass

- [x] Run one fictional learner through all 25 slots with recording consent.
  Verify 7 completed days, the guardian result, attached recording counts,
  skill evidence, and the follow-on plan.
- [ ] With a separate learner, decline recording consent and use the normal
  skip flow for Speak This Line, Name the Picture, and Retell the Story.
  Verify no microphone request, audio objects, or speech scores. Test device
  microphone denial separately from guardian consent being off.
- [x] In Name the Picture, skip one picture with consent on. Reopen the run
  after moving to the next picture. Confirm the skipped slot stays skipped,
  later pictures still record, and no attachment is invented for the skip.
- [x] Resume a story after answering its first question. Check that it resumes
  at the remaining question with its existing replay allowance. Resume a
  Tower run after its placement and check for duplicated evidence.
- [x] In Read and Answer, complete a second fixture below sentence level.
  Confirm the activity ends after the relevant probe and the guardian report
  shows that passage comprehension was left unscored.
- [x] Lose network connectivity near the end of Day 7. Confirm the local
  finish can be recovered, syncing remains visible, and no final baseline
  appears early. Reconnect, finish through Today, and verify exactly one
  baseline and plan. Use a controlled rejected-event fixture separately and
  confirm the affected activity shows missing evidence.
- [x] Verify a later, optional re-offer and a post-Week 1 Game Lab run do not
  affect the saved baseline. Confirm Day 7 leaves capture-only and
  intentionally unscored activities outside skill scoring.
- [ ] Inspect English, Urdu, and Roman Urdu on a small screen and with large
  text. Expect English audio for Which Word?, Story and Questions, and Follow
  Instructions. Verify prompt-language context in the guardian report.
- [ ] For the four new naming picture symbols, check recognizability on both
  platforms. Keep alternative item presentation and comparable scoring under
  separate content review where visual items cannot be accessed.

## Engineering review of the 11 bundled drafts

| Draft | Review outcome and remaining sign-off |
| --- | --- |
| Sensory Setup | Added a purpose statement and handled system Back as a neutral skip with a saved marker. Verify pending preferences are not applied on skip. |
| How Does She Feel? | Clarified the child is choosing the feeling the illustration seems to show. Both orders and emotion keys are preserved. Reviewer sign-off on illustration cues remains open. |
| Story and Questions | A saved answer now lets a remaining question resume without requiring a second initial play of the same story. Preserve the explicit replay marker. Review the pacing and English recordings in the final pass. |
| Follow Instructions | Clarified that a shape can repeat. Kept the vocabulary gate, ordered-answer rules, English audio, and the same eight sequence items. |
| Oops Try Again | Clarified that moving on is an ordinary choice. Quit recovery now distinguishes leaving before the setback from leaving after a retry. Neither tracking marker enters the persistence score. |
| Level Choice | Clarified the base question and the door choice. Existing outcomes, door rotations, and six choice-point IDs are preserved. Review the meaning of the difficulty labels before general release. |
| Name the Picture | Replaced four ambiguous icons and added a per-picture skip that keeps the rest of the activity available. Capture remains consent-gated and unscored. |
| What Would You Do? | Clarified that multiple responses can make sense. The scene choices stay unscored. Local content review is still required before adding a rubric. |
| About Me | Clarified choice as today's preference. The six choices remain unscored until a reviewed key exists. |
| Read and Answer | Clarified the letter, word, sentence, and passage flow. The existing decoding gate and question keys are unchanged. |
| Retell the Story | Added visible descriptions to the six ordered scene cards and separated finishing a saved capture from backing out. Capture remains unscored. |
