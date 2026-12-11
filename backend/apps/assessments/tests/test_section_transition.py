from datetime import datetime, timezone
import hashlib
from io import StringIO
import json

import psycopg
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder

from apps.assessments.section_transition_v1 import MODE, TARGET, _address, checksum, database_endpoint, source_state


def test_endpoint_addresses_use_resolved_ip_not_localhost_text():
    assert _address("127.0.0.1") == "127.0.0.1"
    assert _address("::1") == "::1"
    assert _address("::ffff:127.0.0.1") == "127.0.0.1"
    assert _address("172.18.0.2/32") == "172.18.0.2"


@pytest.fixture
def legacy_state(transactional_db):
    assert connection.settings_dict["NAME"].startswith("test_qil006_")
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    base = [node for node in latest if node[0] not in {"learning", "assessments", "practice"}] + [("practice", "0001_initial")]
    target = [*base, ("learning", "0003_topic_sections"), ("assessments", "0004_user_progress_state")]
    executor.migrate(target)
    old = MigrationExecutor(connection).loader.project_state(target).apps
    try:
        users = [old.get_model("accounts", "User").objects.create(email=f"transition-{i}@example.invalid", password="!") for i in range(2)]
        topics = [old.get_model("learning", "Topic").objects.create() for _ in range(3)]
        first = datetime(2025, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
        for user, topic in [(users[0], topic) for topic in topics] + [(users[1], topic) for topic in topics[:2]]:
            old.get_model("assessments", "TopicProgress").objects.create(user_id=user.pk, topic_id=topic.pk, article_read_at=first)
        old.get_model("assessments", "UserProgressState").objects.create(user_id=users[0].pk, generation=9)
        old.get_model("assessments", "Attempt").objects.create(user_id=users[0].pk, topic_id=topics[0].pk,
                                                               content_snapshot={"synthetic_history": ["keep"]})
        practice = old.get_model("practice", "TopicPractice").objects.create(topic_id=topics[0].pk)
        task = old.get_model("practice", "PracticeTask").objects.create(topic_practice_id=practice.pk)
        old.get_model("practice", "PracticeSubmission").objects.create(
            user_id=users[0].pk, task_id=task.pk, task_snapshot={"synthetic_work": ["keep"]},
        )
        with transaction.atomic():
            before = source_state(connection)
        yield before
    finally:
        # Delete only synthetic data in this pytest-owned disposable database.
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM assessments_topicprogress")
        MigrationExecutor(connection).migrate(latest)


def decision_file(tmp_path, state, *, fault=None):
    applied = next(at for app, name, at in state["migrations"] if (app, name) == ("learning", "0003_topic_sections"))
    database, endpoint = database_endpoint(connection)
    backup = tmp_path / "operator-backup.dump"
    backup.write_bytes(b"synthetic backup digest for command validation")
    data = {"version": 2, "mode": MODE, "database": database, "endpoint": endpoint,
            "backup_sha256": hashlib.sha256(backup.read_bytes()).hexdigest(),
            "source_migration": "learning.0003_topic_sections",
            "applied_at": applied.isoformat(), "expected_state_sha256": checksum(state), "legacy_rows": 5, "legacy_topics": 3}
    if fault == "database": data["database"] = "some_other_database"
    elif fault == "binding": data["applied_at"] = "2000-01-01T00:00:00Z"
    elif fault == "state": data["expected_state_sha256"] = "0" * 64
    elif fault == "counts": data["legacy_rows"] = 4
    elif fault == "mode": data["mode"] = "guess_origins"
    elif fault == "extra": data["origins"] = []
    elif fault == "version": data["version"] = True
    elif fault == "endpoint": data["endpoint"] = {**endpoint, "client_port": endpoint["client_port"] + 1}
    elif fault == "cluster": data["endpoint"] = {**endpoint, "system_identifier": "0"}
    content = json.dumps(data).encode()
    if fault == "duplicate": content = content[:-1] + b', "mode":"preserve_legacy_without_backfill"}'
    path = tmp_path / "operator-decision.json"
    path.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    return {"decision": str(path), "sha256": "0" * 64 if fault == "checksum" else digest,
            "backup": str(backup),
            "preserve_legacy_without_backfill": True, "stdout": StringIO()}


def unchanged(before, *, allow_sequence_gaps=False):
    assert "assessments_topicsectionprogress" not in connection.introspection.table_names()
    with transaction.atomic():
        after = source_state(connection)
    if allow_sequence_gaps:
        assert {key: value for key, value in after.items() if key != "sequences"} == {
            key: value for key, value in before.items() if key != "sequences"
        }
        assert after["sequences"].keys() == before["sequences"].keys()
        # This fixture uses ascending Django-generated sequences. PostgreSQL
        # never reclaims nextval values on rollback; unused numbers are safe.
        assert all(after["sequences"][name] >= value for name, value in before["sequences"].items())
    else:
        assert checksum(after) == checksum(before)
    assert TARGET not in MigrationRecorder(connection).applied_migrations()


@pytest.mark.parametrize("fault", ["database", "binding", "state", "counts", "mode", "extra", "version", "duplicate", "checksum", "endpoint", "cluster"])
def test_invalid_transition_decision_cannot_migrate_or_change_history(legacy_state, tmp_path, fault):
    options = decision_file(tmp_path, legacy_state, fault=fault)
    expected_error = "decision_endpoint_mismatch" if fault in {"endpoint", "cluster"} else None
    with pytest.raises(CommandError, match=expected_error):
        call_command("transition_section_progress", apply=True, **options)
    unchanged(legacy_state)


@pytest.mark.parametrize("fault", ["not_provided", "missing", "corrupt", "different"])
def test_missing_or_unapproved_backup_cannot_start_transition(legacy_state, tmp_path, fault):
    options = decision_file(tmp_path, legacy_state)
    backup = tmp_path / "operator-backup.dump"
    if fault == "not_provided":
        options.pop("backup")
    elif fault == "missing":
        backup.unlink()
    elif fault == "corrupt":
        backup.write_bytes(b"modified backup")
    else:
        other = tmp_path / "different-backup.dump"
        other.write_bytes(b"different backup")
        options["backup"] = str(other)
    with pytest.raises(CommandError, match="backup_unavailable|backup_checksum_mismatch"):
        call_command("transition_section_progress", apply=True, **options)
    unchanged(legacy_state)


def test_transition_requires_explicit_choice_and_preflight_never_writes(legacy_state, tmp_path):
    options = decision_file(tmp_path, legacy_state)
    with pytest.raises(CommandError, match="explicit_operator_choice_required"):
        call_command("transition_section_progress", **{**options, "preserve_legacy_without_backfill": False})
    call_command("transition_section_progress", **options)
    assert "PREFLIGHT=PASS" in options["stdout"].getvalue()
    unchanged(legacy_state)


def test_transition_preserves_legacy_history_and_repeated_apply_is_noop(legacy_state, tmp_path):
    options = decision_file(tmp_path, legacy_state)
    call_command("transition_section_progress", apply=True, **options)
    assert "TRANSITION=PASS" in options["stdout"].getvalue()
    from apps.assessments.models import Attempt, TopicProgress, TopicSectionProgress, UserProgressState
    assert TopicProgress.objects.count() == 5
    assert TopicSectionProgress.objects.count() == 0
    assert Attempt.objects.values_list("content_snapshot", flat=True).get() == {"synthetic_history": ["keep"]}
    assert UserProgressState.objects.get().generation == 9
    from apps.practice.models import PracticeSubmission
    assert PracticeSubmission.objects.get().task_snapshot == {"synthetic_work": ["keep"]}
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM learning_interviewerquestion")
        assert cursor.fetchone()[0] == 0
    from apps.assessments.section_transition_v1 import row_digests
    after = row_digests(connection, legacy_state["rows"])
    # The original dev decision was v1; an already-applied target remains a NOOP.
    old_decision = json.loads((tmp_path / "operator-decision.json").read_text())
    old_decision["version"] = 1
    old_decision.pop("endpoint")
    content = json.dumps(old_decision).encode()
    (tmp_path / "operator-decision.json").write_bytes(content)
    repeat = {key: value for key, value in options.items() if key != "backup"}
    repeat["sha256"] = hashlib.sha256(content).hexdigest()
    call_command("transition_section_progress", apply=True, **repeat)
    assert "TRANSITION=NOOP" in options["stdout"].getvalue()
    assert row_digests(connection, legacy_state["rows"]) == after
    assert TARGET in MigrationRecorder(connection).applied_migrations()
    # The operator decision authorizes the historical transition, not future course migrations.
    assert not {('learning','0005_topic_assessment_mode_topic_curriculum_code_and_more'),
                ('assessments','0006_attempt_section_question_section_and_more'),
                ('practice','0002_alter_practicetask_options_practicetask_position_and_more')} & set(MigrationRecorder(connection).applied_migrations())


def test_transition_refuses_another_connection_without_terminating_it(legacy_state, tmp_path):
    options = decision_file(tmp_path, legacy_state)
    with psycopg.connect(**connection.get_connection_params(), autocommit=True) as other:
        with pytest.raises(CommandError, match="other_database_connections"):
            call_command("transition_section_progress", apply=True, **options)
        assert other.execute("SELECT 1").fetchone()[0] == 1
    unchanged(legacy_state)


def test_post_migration_check_failure_rolls_back_schema_and_history_without_rewinding_sequences(
        legacy_state, tmp_path, monkeypatch):
    from apps.assessments.management.commands import transition_section_progress as command
    from apps.assessments.section_transition_v1 import SectionTransitionRequired
    options = decision_file(tmp_path, legacy_state)
    def fail_after_migrations(*args):
        raise SectionTransitionRequired("synthetic_postcondition_failure")
    monkeypatch.setattr(command, "assert_preserved", fail_after_migrations)
    with pytest.raises(CommandError, match="synthetic_postcondition_failure"):
        call_command("transition_section_progress", apply=True, **options)
    unchanged(legacy_state, allow_sequence_gaps=True)


def test_connection_arriving_during_transition_forces_rollback(legacy_state, tmp_path, monkeypatch):
    from apps.assessments.management.commands import transition_section_progress as command
    original = command.assert_preserved
    opened = []
    def connect_after_migrations(*args):
        original(*args)
        opened.append(psycopg.connect(**connection.get_connection_params(), autocommit=True))
    monkeypatch.setattr(command, "assert_preserved", connect_after_migrations)
    try:
        with pytest.raises(CommandError, match="other_database_connections"):
            call_command("transition_section_progress", apply=True, **decision_file(tmp_path, legacy_state))
        assert opened[0].execute("SELECT 1").fetchone()[0] == 1
    finally:
        for other in opened:
            other.close()
    unchanged(legacy_state, allow_sequence_gaps=True)


def test_concurrent_nextval_is_not_reissued_after_savepoint_rollback(legacy_state, tmp_path, monkeypatch):
    from apps.assessments.management.commands import transition_section_progress as command
    from apps.assessments.section_transition_v1 import SectionTransitionRequired

    sequence = "public.assessments_topicprogress_id_seq"
    assert sequence.removeprefix("public.") in legacy_state["sequences"]
    options = decision_file(tmp_path, legacy_state)
    connection_params = {**connection.get_connection_params(), "connect_timeout": 3}
    original = command.assert_preserved
    opened = []
    issued = []

    def consume_sequence_after_quiet_and_locks(*args):
        original(*args)
        other = psycopg.connect(**connection_params, autocommit=True)
        opened.append(other)
        other.execute("SET statement_timeout = 3000")
        other.execute("SET lock_timeout = 1500")
        issued.append(other.execute("SELECT nextval(%s::regclass)", (sequence,)).fetchone()[0])
        raise SectionTransitionRequired("synthetic_postcondition_failure")

    monkeypatch.setattr(command, "assert_preserved", consume_sequence_after_quiet_and_locks)
    try:
        with pytest.raises(CommandError, match="synthetic_postcondition_failure"):
            call_command("transition_section_progress", apply=True, **options)
        assert len(issued) == 1
        with psycopg.connect(**connection_params, autocommit=True) as later:
            later.execute("SET statement_timeout = 3000")
            next_value = later.execute("SELECT nextval(%s::regclass)", (sequence,)).fetchone()[0]
        assert next_value > issued[0]
    finally:
        for other in opened:
            other.close()
    unchanged(legacy_state, allow_sequence_gaps=True)
    with pytest.raises(CommandError, match="source_state_mismatch"):
        call_command("transition_section_progress", apply=True, **options)
    unchanged(legacy_state, allow_sequence_gaps=True)


@pytest.mark.parametrize("server_committed", [False, True])
def test_final_commit_failure_never_claims_rollback_or_rewinds_sequences(
        legacy_state, tmp_path, monkeypatch, server_committed):
    options = decision_file(tmp_path, legacy_state)
    actual_commit = connection.commit
    def lose_commit_acknowledgement():
        if server_committed:
            actual_commit()
        raise DatabaseError("synthetic final commit failure")

    with monkeypatch.context() as patch:
        patch.setattr(connection, "commit", lose_commit_acknowledgement)
        with pytest.raises(CommandError, match="commit_outcome_unverified") as error:
            call_command("transition_section_progress", apply=True, **options)

    assert "rolled back" not in str(error.value)
    assert (TARGET in MigrationRecorder(connection).applied_migrations()) is server_committed
    if server_committed:
        from apps.assessments.models import TopicProgress, TopicSectionProgress
        assert TopicProgress.objects.count() == 5
        assert TopicSectionProgress.objects.count() == 0
    else:
        unchanged(legacy_state, allow_sequence_gaps=True)
