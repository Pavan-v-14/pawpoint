from django.db import migrations, models


class Migration(migrations.Migration):
    """A Cancelled appointment no longer blocks its slot: the unique rule now ignores Cancelled rows."""

    dependencies = [
        ('clinic', '0005_vetservice_alter_appointment_reminders_and_more'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='appointment',
            name='uq_vet_slot',
        ),
        migrations.AddConstraint(
            model_name='appointment',
            constraint=models.UniqueConstraint(condition=models.Q(('status', 'Cancelled'), _negated=True), fields=('vet', 'visit_date', 'visit_time'), name='uq_vet_slot', violation_error_message='That vet is already booked at this time.'),
        ),
    ]
