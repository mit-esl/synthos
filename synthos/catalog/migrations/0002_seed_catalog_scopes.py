from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    # Keep the migration identity for existing development databases.
    # New installations configure their own groups and sites in the admin.
    operations = []
