from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Creates the Admin and Customer groups used for role based access control.'

    def handle(self, *args, **options):
        for name in ('Admin', 'Customer'):
            group, created = Group.objects.get_or_create(name=name)
            self.stdout.write(('Created group: ' if created else 'Group already exists: ') + name)
