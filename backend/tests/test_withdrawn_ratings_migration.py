from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine


def test_only_removed_audio_loses_review_fields_permanently():
    scripts = ScriptDirectory(str(Path(__file__).resolve().parents[1] / "alembic"))
    migration = scripts.get_revision("e4a6bd271c03").module
    with create_engine("sqlite://").begin() as conn:
        sql = conn.exec_driver_sql
        sql("CREATE TABLE media_objects (id INTEGER, kind TEXT, status TEXT)")
        sql(
            "CREATE TABLE speech_attempts (media_id INTEGER, rating TEXT, reviewer_id TEXT, reviewed_at TEXT)"
        )
        sql(
            "INSERT INTO media_objects VALUES (1,'audio','removed'), (2,'audio','attached'), "
            "(3,'video','removed'), (4,'audio','removed'), (5,'audio','removed')"
        )
        sql(
            "INSERT INTO speech_attempts SELECT id, 'whole_line', 'reviewer', 'time' FROM media_objects"
        )
        sql("UPDATE speech_attempts SET rating = NULL WHERE media_id = 4")
        sql(
            "UPDATE speech_attempts SET rating = NULL, reviewer_id = NULL, reviewed_at = NULL WHERE media_id = 5"
        )
        with Operations.context(MigrationContext.configure(conn)):
            for step in (migration.upgrade, migration.downgrade, migration.upgrade):
                step()
                assert sql("SELECT * FROM speech_attempts ORDER BY media_id").all() == [
                    (1, None, None, None),
                    (2, "whole_line", "reviewer", "time"),
                    (3, "whole_line", "reviewer", "time"),
                    (4, None, None, None),
                    (5, None, None, None),
                ]
