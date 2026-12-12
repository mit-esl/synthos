from django.db import migrations


def seed_catalog_scopes(apps, schema_editor):
    alias = schema_editor.connection.alias
    groups = apps.get_model("catalog", "ResearchGroup").objects.using(alias)
    sites = apps.get_model("catalog", "Site").objects.using(alias)
    for key, name, acronym in [
        ("architecture", "System Architecture Group", "SAG"),
        ("safety", "System Safety and Cybersecurity Group", "SSC"),
        ("serg", "Strategic Engineering Research Group", "SERG"),
        (
            "seari",
            "Systems Engineering Advancement Research Initiative",
            "SEAri",
        ),
    ]:
        groups.get_or_create(
            key=key, defaults={"name": name, "acronym": acronym}
        )
    for key, name, url in [
        ("esl", "Engineering Systems Laboratory", "https://systems.mit.edu/"),
        (
            "serg",
            "Strategic Engineering Research Group",
            "https://strategic.mit.edu/",
        ),
    ]:
        sites.get_or_create(key=key, defaults={"name": name, "base_url": url})


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    # Do not delete scopes that may have acquired ownership or placements.
    operations = [
        migrations.RunPython(seed_catalog_scopes, migrations.RunPython.noop),
    ]
