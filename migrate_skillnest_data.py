
import os
import sys
from pathlib import Path

# Always use the local SQLite database as the source.
BASE_DIR = Path(__file__).resolve().parent
SQLITE_PATH = BASE_DIR / "db.sqlite3"

if not SQLITE_PATH.exists():
    raise SystemExit(f"SQLite database not found: {SQLITE_PATH}")

os.environ["DATABASE_URL"] = f"sqlite:///{SQLITE_PATH.as_posix()}"
os.environ["DEBUG"] = "True"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "lms_config.settings")

import django
django.setup()

import dj_database_url
from django.apps import apps
from django.conf import settings
from django.db import connections, transaction
from django.core.management.color import no_style

# Configure Render PostgreSQL as a second database.
target_url = os.environ.get("TARGET_DATABASE_URL")
if not target_url:
    raise SystemExit(
        "TARGET_DATABASE_URL is missing. Set it in PowerShell first."
    )

target_config = dj_database_url.parse(
    target_url,
    conn_max_age=600,
    ssl_require=True,
)

target_config.setdefault("TIME_ZONE", settings.TIME_ZONE)
target_config.setdefault("CONN_HEALTH_CHECKS", False)
target_config.setdefault("CONN_MAX_AGE", 600)
target_config.setdefault("OPTIONS", {})
target_config.setdefault("AUTOCOMMIT", True)
target_config.setdefault("ATOMIC_REQUESTS", False)
target_config.setdefault("CONN_MAX_AGE", 600)

settings.DATABASES["target"] = target_config
# Import in dependency order.
MODEL_NAMES = [
    "courses.Course",
    "accounts.UserInvitation",
    "accounts.JoinRequest",
    "courses.Lesson",
    "enrollments.Enrollment",
    "enrollments.Payment",
    "assessments.Quiz",
    "contact.ContactMessage",
    "contact.InstructorMessage",
    "enrollments.LessonProgress",
    "assessments.Question",
    "assessments.QuizAttempt",
    "assessments.Answer",
]

models_to_copy = [apps.get_model(label) for label in MODEL_NAMES]
User = apps.get_model("accounts", "User")

SOURCE = "default"
TARGET = "target"
APPLY = "--apply" in sys.argv

# Build a mapping from old SQLite user IDs to existing PostgreSQL user IDs.
source_users = {
    user.username: user
    for user in User.objects.using(SOURCE).all()
}
target_users = {
    user.username: user
    for user in User.objects.using(TARGET).all()
}

excluded_username = "sirdrick"
if excluded_username not in source_users:
    raise SystemExit("Expected old SQLite account 'sirdrick' was not found.")

user_id_map = {}

for username, source_user in source_users.items():
    if username == excluded_username:
        continue

    target_user = target_users.get(username)
    if not target_user:
        raise SystemExit(
            f"Missing PostgreSQL account for username: {username}"
        )

    user_id_map[source_user.pk] = target_user.pk

# The old sirdrick account must not be referenced by any migrated FK or M2M.
excluded_user_id = source_users[excluded_username].pk

for model in models_to_copy:
    for field in model._meta.get_fields():
        if getattr(field, "auto_created", False):
            continue

        if getattr(field, "many_to_one", False):
            if field.related_model == User:
                count = model.objects.using(SOURCE).filter(
                    **{field.attname: excluded_user_id}
                ).count()
                if count:
                    raise SystemExit(
                        f"Cannot skip sirdrick: {model._meta.label}."
                        f"{field.name} has {count} reference(s)."
                    )

        if getattr(field, "many_to_many", False):
            if field.related_model == User:
                count = model.objects.using(SOURCE).filter(
                    **{f"{field.name}__pk": excluded_user_id}
                ).distinct().count()
                if count:
                    raise SystemExit(
                        f"Cannot skip sirdrick: {model._meta.label}."
                        f"{field.name} has {count} reference(s)."
                    )

# Ensure destination app tables are empty before importing.
for model in models_to_copy:
    count = model.objects.using(TARGET).count()
    if count:
        raise SystemExit(
            f"Destination table {model._meta.label} is not empty "
            f"({count} records). Stopping to avoid duplicates."
        )

# Show a count comparison before doing anything.
print("\nPRE-IMPORT CHECK")
print("----------------")
total = 0

for model in models_to_copy:
    count = model.objects.using(SOURCE).count()
    total += count
    print(f"{model._meta.label}: {count} source records")

print(f"\nTotal records to import: {total}")
print(f"Existing PostgreSQL users: {User.objects.using(TARGET).count()}")
print(f"User accounts mapped: {len(user_id_map)}")
print("Old 'sirdrick' account: excluded (no references found).")

if not APPLY:
    print("\nDRY RUN ONLY. No records were imported.")
    print("If these checks look correct, run this script with --apply.")
    raise SystemExit(0)

# Copy records, preserving primary keys and remapping user foreign keys.
print("\nIMPORTING RECORDS...")
try:
    with transaction.atomic(using=TARGET):
        for model in models_to_copy:
            source_objects = list(
                model.objects.using(SOURCE).all().order_by("pk")
            )

            target_objects = []

            for source_obj in source_objects:
                values = {}

                for field in model._meta.concrete_fields:
                    value = getattr(source_obj, field.attname)

                    if (
                        getattr(field, "many_to_one", False)
                        and field.related_model == User
                        and value is not None
                    ):
                        if value not in user_id_map:
                            raise RuntimeError(
                                f"Unmapped user ID {value} in "
                                f"{model._meta.label}.{field.name}"
                            )
                        value = user_id_map[value]

                    values[field.attname] = value

                target_objects.append(model(**values))

            # Insert in batches. Restore auto-managed timestamps below.
            auto_fields = [
                field for field in model._meta.concrete_fields
                if getattr(field, "auto_now", False)
                or getattr(field, "auto_now_add", False)
            ]

            original_flags = [
                (field, field.auto_now, field.auto_now_add)
                for field in auto_fields
            ]

            try:
                for field in auto_fields:
                    field.auto_now = False
                    field.auto_now_add = False

                model.objects.using(TARGET).bulk_create(
                    target_objects,
                    batch_size=100,
                )
            finally:
                for field, auto_now, auto_now_add in original_flags:
                    field.auto_now = auto_now
                    field.auto_now_add = auto_now_add

            # Restore many-to-many relationships after all rows exist.
            for source_obj in source_objects:
                target_obj = model.objects.using(TARGET).get(
                    pk=source_obj.pk
                )

                for field in model._meta.local_many_to_many:
                    related_ids = list(
                        getattr(source_obj, field.name)
                        .using(SOURCE)
                        .values_list("pk", flat=True)
                    )

                    if field.related_model == User:
                        related_ids = [
                            user_id_map[user_id]
                            for user_id in related_ids
                            if user_id in user_id_map
                        ]

                    getattr(target_obj, field.name).set(related_ids)

            print(f"Imported {model._meta.label}: {len(source_objects)}")

    # Reset PostgreSQL sequences after the transaction succeeds.
    reset_sql = connections[TARGET].ops.sequence_reset_sql(
        no_style(), models_to_copy
    )
    with connections[TARGET].cursor() as cursor:
        for statement in reset_sql:
            cursor.execute(statement)

except Exception:
    print("\nIMPORT FAILED. The database transaction was rolled back.")
    raise

# Verify imported row counts.
print("\nFINAL VERIFICATION")
print("------------------")
for model in models_to_copy:
    source_count = model.objects.using(SOURCE).count()
    target_count = model.objects.using(TARGET).count()
    print(
        f"{model._meta.label}: "
        f"SQLite={source_count}, PostgreSQL={target_count}"
    )
    if source_count != target_count:
        raise RuntimeError(f"Count mismatch in {model._meta.label}")

print("\nImport completed and record counts match.")
