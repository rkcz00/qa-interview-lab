"""Frozen, explicit QIL-054 transition. This is not a provenance manifest.

Only the dedicated operator command activates this context; ordinary migrate
continues to require verified historical origins for legacy marks.
"""

from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
import hashlib
from ipaddress import ip_interface
import json
from pathlib import Path
import re

from django.db import DatabaseError

from .section_provenance_v1 import backfill_section_progress


MODE = "preserve_legacy_without_backfill"
TARGET = ("assessments", "0005_topic_section_progress")
SECTION_TABLE = "assessments_topicsectionprogress"
METADATA = {"django_migrations", "django_content_type", "auth_permission", "auth_group_permissions"}
_decision = ContextVar("qil_section_transition", default=None)


class SectionTransitionRequired(RuntimeError):
    def __init__(self, reason):
        super().__init__("Section transition blocked: " + reason)


def fail(reason):
    raise SectionTransitionRequired(reason)


def checksum(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("duplicate_decision_key")
        result[key] = value
    return result


def _address(value):
    try:
        address = ip_interface(value).ip
    except ValueError:
        fail("endpoint_identity_unavailable")
    return str(address.ipv4_mapped or address) if address.version == 6 else str(address)


def database_endpoint(connection):
    """Bind the operator decision to libpq's actual TCP peer and server cluster."""
    if connection.vendor != "postgresql":
        fail("postgresql_required")
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT current_database(), inet_server_addr()::text, inet_server_port(), "
                           "(pg_control_system()).system_identifier::text")
            database, server_address, server_port, system_identifier = cursor.fetchone()
        except DatabaseError:
            fail("endpoint_identity_unavailable")
    info = connection.connection.info
    client_address = info.hostaddr
    try:
        client_port = int(info.port)
    except (TypeError, ValueError):
        fail("endpoint_identity_unavailable")
    if not client_address or not server_address or not server_port or not system_identifier:
        fail("tcp_endpoint_required")
    return database, {"client_address": _address(client_address), "client_port": client_port,
                      "server_address": _address(server_address), "server_port": server_port,
                      "system_identifier": system_identifier}


def verify_backup(path, digest):
    """Read an existing local backup; a declared hash is not evidence by itself."""
    try:
        file = Path(path)
        if file.is_symlink() or not file.is_file():
            fail("backup_unavailable")
        before = file.stat()
        if before.st_size == 0:
            fail("backup_unavailable")
        calculated = hashlib.sha256()
        with file.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                calculated.update(block)
        after = file.stat()
    except (OSError, TypeError, ValueError):
        fail("backup_unavailable")
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        fail("backup_changed_during_check")
    if calculated.hexdigest() != digest:
        fail("backup_checksum_mismatch")


def load_decision(path, digest, connection):
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        fail("invalid_decision_checksum")
    try:
        file = Path(path)
        if file.is_symlink() or not file.is_file() or file.stat().st_size > 32768:
            fail("invalid_decision_file")
        content = file.read_bytes()
        if len(content) > 32768 or hashlib.sha256(content).hexdigest() != digest:
            fail("decision_checksum_mismatch")
        data = json.loads(content, object_pairs_hook=_object)
    except (OSError, UnicodeError, ValueError, TypeError):
        fail("unreadable_decision")
    fields = {"version", "mode", "database", "endpoint", "backup_sha256", "source_migration", "applied_at",
              "expected_state_sha256", "legacy_rows", "legacy_topics"}
    if (not isinstance(data, dict) or set(data) != fields or type(data["version"]) is not int
            or data["version"] != 2 or data["mode"] != MODE
            or data["source_migration"] != "learning.0003_topic_sections"
            or type(data["legacy_rows"]) is not int or data["legacy_rows"] != 5
            or type(data["legacy_topics"]) is not int or data["legacy_topics"] != 3
            or any(not isinstance(data[key], str) or not re.fullmatch(r"[0-9a-f]{64}", data[key])
                   for key in ("backup_sha256", "expected_state_sha256"))):
        fail("invalid_decision_schema")
    if connection.vendor != "postgresql":
        fail("postgresql_required")
    database, endpoint = database_endpoint(connection)
    if data["database"] != database or data["database"] != connection.settings_dict["NAME"]:
        fail("decision_database_mismatch")
    if data["endpoint"] != endpoint:
        fail("decision_endpoint_mismatch")
    try:
        applied = datetime.fromisoformat(data["applied_at"])
        if applied.tzinfo is None or applied.utcoffset() is None:
            fail("invalid_migration_binding")
    except (ValueError, TypeError):
        fail("invalid_migration_binding")
    return data


def row_digests(connection, tables):
    values = {}
    with connection.cursor() as cursor:
        for table in tables:
            quoted = connection.ops.quote_name(table)
            cursor.execute("SELECT encode(sha256(convert_to(row_to_json(t)::text,'UTF8')),'hex') "
                           "FROM public." + quoted + " AS t ORDER BY 1")
            values[table] = [row[0] for row in cursor.fetchall()]
    return values


def source_state(connection):
    """Private checksums only; excludes solely the newly created empty target."""
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL TimeZone='UTC'")
        cursor.execute("SET LOCAL DateStyle='ISO, YMD'")
        cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename<>%s ORDER BY tablename",
                       [SECTION_TABLE])
        tables = [row[0] for row in cursor.fetchall()]
        if len(tables) != 27:
            fail("unexpected_source_tables")
        cursor.execute("SELECT app,name,applied FROM django_migrations ORDER BY app,name")
        migrations = cursor.fetchall()
        expected = {("learning", "0001_initial"), ("learning", "0002_topic_revision"),
                    ("learning", "0003_topic_sections"), ("assessments", "0001_initial"),
                    ("assessments", "0002_attempt"), ("assessments", "0003_topic_progress"),
                    ("assessments", "0004_user_progress_state")}
        if {(app, name) for app, name, _ in migrations if app in {"learning", "assessments"}} != expected:
            fail("unexpected_source_migrations")
        cursor.execute("SELECT count(*),count(DISTINCT topic_id) FROM assessments_topicprogress")
        counts = cursor.fetchone()
        if counts != (5, 3):
            fail("unexpected_legacy_counts")
        cursor.execute("""SELECT table_name,column_name,ordinal_position,data_type,is_nullable,
            column_default,udt_name,character_maximum_length,numeric_precision,numeric_scale,
            datetime_precision,collation_name,is_identity,identity_generation,is_generated,generation_expression
            FROM information_schema.columns WHERE table_schema='public' AND table_name<>%s
            ORDER BY table_name,ordinal_position""", [SECTION_TABLE])
        columns = cursor.fetchall()
        cursor.execute("""SELECT c.conrelid::regclass::text,c.conname,c.contype,pg_get_constraintdef(c.oid,true)
            FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace
            WHERE n.nspname='public' AND c.conrelid IS DISTINCT FROM to_regclass(%s) ORDER BY 1,2""",
                       ["public." + SECTION_TABLE])
        constraints = cursor.fetchall()
        cursor.execute("SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public' AND tablename<>%s ORDER BY 1,2",
                       [SECTION_TABLE])
        indexes = cursor.fetchall()
        cursor.execute("SELECT sequencename FROM pg_sequences WHERE schemaname='public' AND sequencename<>%s ORDER BY sequencename",
                       [SECTION_TABLE + "_id_seq"])
        sequences = {}
        for (name,) in cursor.fetchall():
            cursor.execute("SELECT last_value,is_called FROM public." + connection.ops.quote_name(name))
            sequences[name] = cursor.fetchone()
    return {"rows": row_digests(connection, tables), "columns": columns, "constraints": constraints,
            "indexes": indexes, "sequences": sequences, "migrations": migrations,
            "legacy_rows": counts[0], "legacy_topics": counts[1]}


def validate_state(connection, decision):
    state = source_state(connection)
    applied = next(at for app, name, at in state["migrations"] if (app, name) == ("learning", "0003_topic_sections"))
    if datetime.fromisoformat(decision["applied_at"]) != applied:
        fail("migration_binding_mismatch")
    if checksum(state) != decision["expected_state_sha256"]:
        fail("source_state_mismatch")
    return state


def require_quiet(connection):
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_stat_clear_snapshot()")
        cursor.execute("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND backend_type='client backend'")
        if cursor.fetchone()[0]:
            fail("other_database_connections")
        cursor.execute("SELECT count(*) FROM pg_prepared_xacts WHERE database=current_database()")
        if cursor.fetchone()[0]:
            fail("prepared_transactions_present")


def lock_source(connection, tables):
    try:
        with connection.cursor() as cursor:
            cursor.execute("LOCK TABLE " + ",".join("public." + connection.ops.quote_name(name) for name in tables)
                           + " IN ACCESS EXCLUSIVE MODE NOWAIT")
    except DatabaseError:
        fail("database_busy")


def assert_preserved(connection, before):
    after = row_digests(connection, before["rows"])
    for table, rows in before["rows"].items():
        if table in METADATA:
            if Counter(rows) - Counter(after[table]):
                fail("historical_metadata_changed")
        elif rows != after[table]:
            fail("historical_rows_changed")
    with connection.cursor() as cursor:
        for name, value in before["sequences"].items():
            if any(name.startswith(table + "_") for table in METADATA):
                continue
            cursor.execute("SELECT last_value,is_called FROM public." + connection.ops.quote_name(name))
            if cursor.fetchone() != value:
                fail("historical_sequence_changed")
        cursor.execute("SELECT count(*) FROM " + connection.ops.quote_name(SECTION_TABLE))
        if cursor.fetchone()[0] != 0:
            fail("unexpected_section_backfill")


@contextmanager
def preserving_legacy(decision):
    token = _decision.set(decision)
    try:
        yield
    finally:
        _decision.reset(token)


def backfill_or_preserve(apps, schema_editor):
    decision = _decision.get()
    if decision is None:
        return backfill_section_progress(apps, schema_editor)
    connection = schema_editor.connection
    if not connection.in_atomic_block:
        fail("atomic_transition_required")
    validate_state(connection, decision)
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM " + connection.ops.quote_name(SECTION_TABLE))
        if cursor.fetchone()[0]:
            fail("target_not_empty")
    # Deliberately no mark creation, deletion, guessed origins or legacy writes.
