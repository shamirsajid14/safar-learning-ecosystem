"""B2 tests for versioned activity/stimulus catalog and content_version pinning."""

from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.catalog import manifests
from app.main import app
from app.week1.schedule import SCHEDULE, TOWER_MINI_GAME
from tests.fixtures.auth import world

pytestmark = pytest.mark.auth
client = TestClient(app)


def test_catalog_lists_and_reads_current_manifests() -> None:
    with world(client) as w:
        auth = w.h("parent_a")
        listed = client.get("/catalog/activities", headers=auth)
        assert listed.status_code == 200
        by_activity = {item["activity"]: item for item in listed.json()}
        scheduled = {activity for day in SCHEDULE.values() for activity in day}
        assert set(by_activity) == scheduled
        assert len(by_activity) == len(listed.json())
        assert set(TOWER_MINI_GAME) <= scheduled
        published = {
            key for key, item in by_activity.items() if item["content_version"] is not None
        }
        assert published == {"stars_not_clouds", "watch_the_pond", "which_word"}
        assert by_activity["follow_instructions"]["activity_version"] == "1.1.0"
        assert by_activity["story_and_questions"]["activity_version"] == "1.1.0"
        assert by_activity["oops_try_again"]["activity_version"] == "1.1.0"
        for key in scheduled - published:
            item = by_activity[key]
            assert item["availability"] == "catalog_only"
            assert item["review_status"] == "unpublished"
            assert item["locales"] == []
            assert item["requires_audio_consent"] == (
                key in {"speak_this_line", "name_the_picture", "retell_the_story"}
            )
            detail = client.get(f"/catalog/activities/{key}", headers=auth)
            assert detail.status_code == 200
            assert detail.json() == item
            versioned = client.get(
                f"/catalog/activities/{key}",
                params={"content_version": "2026.12.1"},
                headers=auth,
            )
            assert versioned.status_code == 404

        word = client.get("/catalog/activities/which_word", headers=auth)
        assert word.status_code == 200
        body = word.json()
        assert body["activity_version"] == "1.0.0"
        assert body["content_version"] == "2026.12.1"
        assert body["locales"] == ["en", "ur", "ur-Latn"]
        assert len(body["assets"]["pairs"]) == 5
        assert body["timing"]["replay_allowed"] is True

        missing = client.get("/catalog/activities/unknown_activity", headers=auth)
        assert missing.status_code == 404

        for version in ("9999.0.0", ""):
            missing_version = client.get(
                "/catalog/activities/which_word",
                params={"content_version": version},
                headers=auth,
            )
            assert missing_version.status_code == 404


def test_active_run_resumes_original_content_after_newer_catalog_published(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with world(client) as w:
        child_id = str(w.children["child_a"])
        auth = w.h("parent_a")

        session_id = client.post("/sessions", json={"child_id": child_id}, headers=auth).json()[
            "id"
        ]

        # Start an active run while catalog is at 2026.12.1.
        start_key = "pin-content-version-key"
        started = client.post(
            "/activity-runs",
            headers={**auth, "Idempotency-Key": start_key},
            json={
                "session_id": session_id,
                "activity": "which_word",
                "activity_version": "1.0.0",
                "day_index": 1,
            },
        )
        assert started.status_code == 201
        run_id = started.json()["id"]
        assert started.json()["content_version"] == "2026.12.1"

        # Publish a newer catalog version (2026.12.2) with updated pairs/review status.
        newer = deepcopy(manifests.MANIFESTS[("which_word", "2026.12.1")])
        newer["content_version"] = "2026.12.2"
        newer["review_status"] = "approved"
        newer["assets"]["pairs"] = [
            {
                "first": "sun",
                "second": "bun",
                "contrast": "s/b_initial",
                "first_audio": "assets/which_word/sun.wav",
                "second_audio": "assets/which_word/bun.wav",
            }
        ]
        monkeypatch.setitem(manifests.MANIFESTS, ("which_word", "2026.12.2"), newer)
        monkeypatch.setitem(manifests.CURRENT_CONTENT_VERSIONS, "which_word", "2026.12.2")

        # Latest catalog endpoint serves 2026.12.2.
        latest = client.get("/catalog/activities/which_word", headers=auth)
        assert latest.status_code == 200
        assert latest.json()["content_version"] == "2026.12.2"
        assert latest.json()["assets"]["pairs"][0]["first"] == "sun"

        # Resuming the existing active run still returns its original pinned content_version!
        today = client.get(f"/children/{child_id}/today", headers=auth)
        assert today.status_code == 200
        resumable = today.json()["resumable_run"]
        assert resumable["run_id"] == run_id
        assert resumable["content_version"] == "2026.12.1"

        # Fetching the pinned version serves the original 5 pairs unchanged.
        pinned = client.get(
            "/catalog/activities/which_word",
            params={"content_version": resumable["content_version"]},
            headers=auth,
        )
        assert pinned.status_code == 200
        assert pinned.json()["content_version"] == "2026.12.1"
        assert pinned.json()["assets"]["pairs"][0]["first"] == "cat"

        # Retrying the original idempotent start (without content_version) still returns the original run.
        retried = client.post(
            "/activity-runs",
            headers={**auth, "Idempotency-Key": start_key},
            json={
                "session_id": session_id,
                "activity": "which_word",
                "activity_version": "1.0.0",
                "day_index": 1,
            },
        )
        assert retried.status_code == 201
        assert retried.json()["id"] == run_id
        assert retried.json()["content_version"] == "2026.12.1"

        # A brand-new run automatically binds to the new 2026.12.2 catalog version.
        fresh = client.post(
            "/activity-runs",
            headers=auth,
            json={
                "session_id": session_id,
                "activity": "which_word",
                "activity_version": "1.0.0",
                "day_index": 1,
            },
        )
        assert fresh.status_code == 201
        assert fresh.json()["id"] != run_id
        assert fresh.json()["content_version"] == "2026.12.2"


def test_unknown_content_version_is_rejected() -> None:
    with world(client) as w:
        child_id = str(w.children["child_a"])
        auth = w.h("parent_a")
        session_id = client.post("/sessions", json={"child_id": child_id}, headers=auth).json()[
            "id"
        ]
        bad = client.post(
            "/activity-runs",
            headers=auth,
            json={
                "session_id": session_id,
                "activity": "which_word",
                "activity_version": "1.0.0",
                "content_version": "9999.0.0",
                "day_index": 1,
            },
        )
        assert bad.status_code == 422

        draft = client.post(
            "/activity-runs",
            headers=auth,
            json={
                "session_id": session_id,
                "activity": "level_choice",
                "activity_version": "1.0.0",
                "day_index": 3,
            },
        )
        assert draft.status_code == 201
        assert draft.json()["content_version"] is None
