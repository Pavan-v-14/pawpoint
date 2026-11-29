from django.core.management.base import BaseCommand

from clinic import data
from clinic.models import Service, Vet, VetService

# Which vet performs which services (key = vet key and service key from data.py), and years of experience.
OFFERED = {
    'rao':    (8,  ['checkup', 'vaccination', 'deworming', 'microchip']),
    'menon':  (12, ['checkup', 'dental', 'microchip']),
    'thomas': (5,  ['checkup', 'vaccination', 'deworming', 'bath', 'grooming']),
}


class Command(BaseCommand):
    help = 'Adds the clinic services, vets and the vet-service links to the database (safe to run more than once).'

    def handle(self, *args, **options):
        for s in data.SERVICES:
            _, created = Service.objects.get_or_create(
                name=s['name'],
                defaults={'category': s['group_label'], 'suitable_for': s['suitable'],
                          'fee': s['fee'], 'duration_minutes': s['minutes']})
            self.stdout.write(('Added service: ' if created else 'Already there: ') + s['name'])
        for v in data.VETS:
            _, created = Vet.objects.get_or_create(
                name=v['name'],
                defaults={'speciality': v['speciality'], 'about': v['about'],
                          'email': f"{v['key']}@pawpoint.example"})
            self.stdout.write(('Added vet: ' if created else 'Already there: ') + v['name'])

        # the many-to-many links (rows in the clinic_vetservice junction table)
        service_names = {s['key']: s['name'] for s in data.SERVICES}
        vet_names = {v['key']: v['name'] for v in data.VETS}
        for vet_key, (years, service_keys) in OFFERED.items():
            vet = Vet.objects.get(name=vet_names[vet_key])
            for service_key in service_keys:
                service = Service.objects.get(name=service_names[service_key])
                _, created = VetService.objects.get_or_create(
                    vet=vet, service=service, defaults={'years_experience': years})
                if created:
                    self.stdout.write(f'Linked: {vet.name} -> {service.name}')
