from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import DEFAULT_DB_ALIAS, DatabaseError, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder

from apps.assessments.section_transition_v1 import (
    MODE, TARGET, SectionTransitionRequired, assert_preserved, load_decision,
    lock_source, preserving_legacy, require_quiet, validate_state, verify_backup,
)


class Command(BaseCommand):
    help = "Explicit QIL-054 operator transition: preserve legacy marks without section backfill."

    def add_arguments(self, parser):
        parser.add_argument("--database", default=DEFAULT_DB_ALIAS)
        parser.add_argument("--preserve-legacy-without-backfill", action="store_true")
        parser.add_argument("--decision", required=True)
        parser.add_argument("--sha256", required=True)
        parser.add_argument("--backup")
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        if not options["preserve_legacy_without_backfill"]:
            raise CommandError("Section transition blocked: explicit_operator_choice_required")
        connection = connections[options["database"]]
        if connection.settings_dict["HOST"] not in {"localhost", "127.0.0.1", "::1"}:
            raise CommandError("Section transition blocked: local_database_required")
        commit_attempted = False
        try:
            with transaction.atomic(using=options["database"]):
                recorder = MigrationRecorder(connection)
                if TARGET in recorder.applied_migrations():
                    self.stdout.write("TRANSITION=NOOP already_applied; no data changed")
                    return
                decision = load_decision(options["decision"], options["sha256"], connection)
                verify_backup(options["backup"], decision["backup_sha256"])
                before = validate_state(connection, decision)
                if not options["apply"]:
                    self.stdout.write("PREFLIGHT=PASS mode=" + MODE + " legacy_rows=5 legacy_topics=3 backfill=0")
                    return
                require_quiet(connection)
                lock_source(connection, before["rows"])
                before = validate_state(connection, decision)
                with transaction.atomic(using=options["database"]):
                    with preserving_legacy(decision):
                        executor = MigrationExecutor(connection)
                        executor.loader.check_consistent_history(connection)
                        executor.migrate([TARGET])
                    # Both migrations and post_migrate metadata share this savepoint.
                    # This historical transition validates exactly 0005 + learning.0004.
                    # Later additive course migrations require a separate ordinary migrate.
                    call_command("migrate", "learning", "0004_interviewer_questions", database=options["database"], interactive=False, verbosity=0)
                    assert_preserved(connection, before)
                    require_quiet(connection)
                commit_attempted = True
            self.stdout.write("TRANSITION=PASS mode=" + MODE + " legacy_rows=5 legacy_topics=3 section_marks=0 decision_sha256=" + options["sha256"])
        except SectionTransitionRequired as exc:
            raise CommandError(str(exc)) from None
        except DatabaseError:
            if commit_attempted:
                raise CommandError("Section transition blocked: commit_outcome_unverified; "
                                   "inspect migrations, rows and sequences before any retry") from None
            raise CommandError("Section transition blocked: database_error; "
                               "inspect state before any retry") from None
