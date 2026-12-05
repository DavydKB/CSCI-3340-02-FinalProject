from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("testApp", "0004_conversation_message"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="club",
            name="members",
            field=models.ManyToManyField(
                blank=True,
                related_name="clubs",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
