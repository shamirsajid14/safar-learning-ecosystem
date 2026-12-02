# School subject concept mastery

**Draft for team review**

Safar needs to remember what a learner has demonstrated in individual school concepts, such as adding two single-digit numbers. The owner's LMS supplies lesson content. Safar owns the learner's concept evidence and progress. The mastery records sit alongside `skill_scores` and have no effect on the Week 1 baseline, skill scores, or skill-module plan weights. Pilot one maths concept with structured assessment items before expanding to other subjects. [Project decision log](../PROJECT.md#11-decision-log)

## Proposed data model

| Record | Fields and purpose |
|---|---|
| Subject and concept catalog | Stable Safar IDs and keys, subject-to-concept membership, localized labels, active status, and optional prerequisite concept links. For example, `maths` contains `addition_within_10`. Map translated versions of the same learning objective to the same concept. Use a new concept ID when the learning objective changes materially. |
| Lesson and item mapping | LMS source, external lesson ID, lesson revision, item ID, concept ID, and approved rubric version. For the pilot, each scored item maps to one concept. Version the mapping so edits to a lesson preserve the meaning of past attempts. |
| Mastery evidence | One row per verified attempt with a unique attempt ID, child ID, concept ID, the pinned lesson and item mapping, session ID, attempt time, server receipt time, marked result, assistance level, and grading source. Record references and outcomes needed for review. Keep raw conversations and media out of this record. |
| Child concept mastery | One row per child and concept with status, eligible attempt count, latest eligible attempt time, rule version, and the evidence IDs used for the current result. Rebuild it from recorded evidence when the rule changes or evidence is corrected. |

Store evidence and its derived mastery update in one transaction. A retry with the same attempt ID contributes once. Serialize updates for the same child and concept, and recompute from the stored evidence ordered by validated attempt time with the attempt ID as a tie-breaker. This gives the same result when a tablet syncs valid attempts out of order. Child deletion applies to both evidence and mastery. Catalog and rubric revisions remain available for historical interpretation.

## Evidence and update rule

Count the first independent response to each approved assessment opportunity, using a server-validated item ID and a versioned answer key or reviewed rubric. The backend resolves the concept and marks the answer. For the pilot, use structured items with deterministic marking. Lessons completed, hints used, retries after feedback, skips, quits, and unverified tutor observations can inform what to practise next and are excluded from the mastery calculation. Repeated variants of the same underlying item count as one item for the diversity threshold.

For review, a candidate rule uses the latest five eligible independent responses. Show `not_enough_evidence` until the first eligible response, then `practising`. Show `demonstrated` when the window contains at least three distinct items across two sessions and at least 80% of eligible responses are correct. Record the attempts and rule version used so a reviewer can reconstruct the result. Treat the thresholds and status transitions as pilot proposals.

## Frontend reads

Expose a read-only subject view such as `GET /children/{child_id}/subject-mastery?subject=maths`. A concept row can return `concept_id`, a localized label, `status`, `eligible_attempt_count`, `last_practised_at`, and a suggested lesson if one is mapped. Include catalog concepts with no evidence so the frontend can distinguish those from concepts already practised. Use plain progress wording and avoid peer rankings. The tutor can use the same summary to select among approved lessons.

Apply child-level authorization and audit each read. Start with the guardian for their own child, including the guardian-authenticated child experience. Confirm which summary fields other roles can see before exposing them. Teacher access would require the existing care-team grant and `teacher_share` consent as a minimum. [Child access contract](../PROJECT.md#api-v0)

## LMS integration

Import versioned lesson and assessment metadata through the LMS API or an agreed export. Use stable LMS lesson and item IDs to map content to Safar concept IDs. Review mappings and rubrics before activating a revision. Unmapped items can be used for lesson delivery once approved and contribute no mastery evidence until mapped. The integration can begin with content flowing from the LMS to Safar. If the team later approves returning progress to the LMS, specify the minimum fields, learner identity mapping, and access and consent first. [LMS scope and owner decisions](HANDOVER.md#11-decisions-that-stay-with-the-owner)

## Worked example

A fictional learner answers `2 + 3` and `1 + 6` independently in one session, both correctly. Addition within 10 is `practising` with two eligible attempts. In the next session, the learner solves `4 + 4` after a hint and then independently answers `2 + 6` correctly. The hinted answer contributes no mastery evidence. Under the candidate rule, three distinct items across two sessions and three correct independent responses make the status `demonstrated`. An offline resend of the `2 + 6` attempt leaves the eligible count at three.

## Decisions for team review

- Confirm the subject list, curriculum granularity, concept IDs, and who approves translations and lesson-to-concept mappings. Decide where SEL subject evidence belongs when a lesson also supports the `social_emotional` module.
- Confirm the LMS API or export format, identifier and revision guarantees, available item and rubric data, and whether any progress flows back to the LMS.
- Approve eligible evidence and grading sources, what counts as assistance or an independent item, the pilot thresholds, and when older evidence or later attempts should change a demonstrated status.
- Approve what guardians, teachers, therapists, and admins can read, plus retention, correction, and any export requirements for learner evidence.
