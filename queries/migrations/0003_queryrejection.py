# Generated manually for query rejection tracking

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("queries", "0002_query_query_id_alter_query_title"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="QueryRejection",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("note", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("alumni", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="rejected_queries", to=settings.AUTH_USER_MODEL)),
                ("query", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="rejections", to="queries.query")),
            ],
            options={
                "unique_together": {("query", "alumni")},
            },
        ),
    ]
