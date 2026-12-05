import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
from django.utils import timezone


def populate_event_end_times(apps, schema_editor):
    Event = apps.get_model("testApp", "Event")
    database = schema_editor.connection.alias
    now = timezone.now()
    for event in Event.objects.using(database).filter(end_time__isnull=True).iterator():
        event.end_time = event.start_time or now
        event.save(using=database, update_fields=["end_time"])

    Club = apps.get_model("testApp", "Club")
    membership_model = Club.members.through
    for club in Club.objects.using(database).filter(created_by__isnull=True).iterator():
        club.created_by_id = membership_model.objects.using(database).filter(
            club_id=club.pk
        ).order_by("id").values_list("user_id", flat=True).first()
        if club.created_by_id:
            club.save(using=database, update_fields=["created_by"])


class Migration(migrations.Migration):

    dependencies = [
        ("testApp", "0005_club_members"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="club",
            name="created_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="created_clubs",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="event",
            name="created_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="created_events",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="event",
            name="end_time",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="event",
            name="participants",
            field=models.ManyToManyField(
                blank=True,
                related_name="events",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(
            populate_event_end_times,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="event",
            name="end_time",
            field=models.DateTimeField(),
        ),
    ]
