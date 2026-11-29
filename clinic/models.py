"""PawPoint database: 6 application tables (plus Django's own auth_user for login accounts).

    Pet          -> clinic_pet            one user has many pets
    Vet          -> clinic_vet
    Service      -> clinic_service
    VetService   -> clinic_vetservice     junction table: many vets <-> many services
    Appointment  -> clinic_appointment    links a pet, a service and optionally a vet
    Document     -> clinic_document       one user uploads many documents

Constraints used: PRIMARY KEY, FOREIGN KEY, UNIQUE, NOT NULL, DEFAULT (db_default) and CHECK.
"""
import datetime
import os

from django.conf import settings
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

phone_validator = RegexValidator(r'^[0-9]{10}$', 'Phone number must be exactly 10 digits.')

SPECIES = [('dog', 'Dog'), ('cat', 'Cat'), ('rabbit', 'Rabbit'), ('bird', 'Bird'), ('other', 'Other')]
SEX_CHOICES = [('male', 'Male'), ('female', 'Female'), ('unknown', 'Not sure')]
CATEGORIES = [('Health care', 'Health care'), ('Grooming', 'Grooming')]
STATUSES = [('Booked', 'Booked'), ('Completed', 'Completed'), ('Cancelled', 'Cancelled')]


class Pet(models.Model):
    """A pet. Each pet belongs to one owner (a user)."""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pets')
    name = models.CharField(max_length=50)
    species = models.CharField(max_length=10, choices=SPECIES)
    breed = models.CharField(max_length=60, blank=True)
    age_years = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True,
                                    validators=[MinValueValidator(0), MaxValueValidator(40)])
    sex = models.CharField(max_length=10, choices=SEX_CHOICES, blank=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.CheckConstraint(
                condition=Q(age_years__isnull=True) | (Q(age_years__gte=0) & Q(age_years__lte=40)),
                name='chk_pet_age'),
        ]

    def __str__(self):
        return f'{self.name} ({self.get_species_display()})'

    @property
    def owner_user_id(self):
        return self.owner_id


class Vet(models.Model):
    """A doctor at the clinic."""
    name = models.CharField(max_length=100)
    speciality = models.CharField(max_length=100)
    about = models.CharField(max_length=200, blank=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    # many-to-many: the services this vet performs (stored in the clinic_vetservice junction table)
    services = models.ManyToManyField('Service', through='VetService', related_name='vets', blank=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class Service(models.Model):
    """Something the clinic offers, with its fee."""
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORIES)
    suitable_for = models.CharField(max_length=100, blank=True)
    fee = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])
    duration_minutes = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['-category', 'id']          # '-category' puts "Health care" before "Grooming"
        constraints = [
            models.CheckConstraint(condition=Q(fee__gte=0), name='chk_service_fee'),
            models.CheckConstraint(condition=Q(duration_minutes__gte=1), name='chk_service_duration'),
        ]

    def __str__(self):
        return self.name

    @property
    def group(self):
        return 'grooming' if self.category == 'Grooming' else 'health'

    @property
    def fee_display(self):
        """1500.00 -> '1,500'   and   99.50 -> '99.50'"""
        if self.fee == int(self.fee):
            return f'{int(self.fee):,}'
        return f'{self.fee:,.2f}'


class VetService(models.Model):
    """Junction table for the many-to-many relationship between Vet and Service."""
    vet = models.ForeignKey(Vet, on_delete=models.CASCADE, related_name='vet_services')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='vet_services')
    years_experience = models.PositiveSmallIntegerField(default=0, db_default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['vet', 'service'], name='uq_vet_service'),
            models.CheckConstraint(condition=Q(years_experience__lte=60), name='chk_vetservice_years'),
        ]

    def __str__(self):
        return f'{self.vet.name} - {self.service.name}'


class Appointment(models.Model):
    """One visit. This table links Pet, Service and Vet together."""
    pet = models.ForeignKey(Pet, on_delete=models.CASCADE, related_name='appointments')
    service = models.ForeignKey(Service, on_delete=models.RESTRICT, related_name='appointments')
    vet = models.ForeignKey(Vet, on_delete=models.SET_NULL, null=True, blank=True,
                            related_name='appointments')            # empty means "no preference"
    visit_date = models.DateField()
    visit_time = models.TimeField()
    status = models.CharField(max_length=10, choices=STATUSES, default='Booked', db_default='Booked')
    contact_phone = models.CharField(max_length=10, validators=[phone_validator])
    notes = models.TextField(max_length=300, blank=True)
    reminders = models.BooleanField(default=True, db_default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['visit_date', 'visit_time']
        constraints = [
            # One booking per vet per date and time, but a Cancelled booking frees its slot.
            models.UniqueConstraint(fields=['vet', 'visit_date', 'visit_time'], name='uq_vet_slot',
                                    condition=~Q(status='Cancelled'),
                                    violation_error_message='That vet is already booked at this time.'),
            models.CheckConstraint(condition=Q(status__in=['Booked', 'Completed', 'Cancelled']),
                                   name='chk_appointment_status'),
        ]

    def __str__(self):
        return f'{self.pet.name} - {self.service.name} on {self.visit_date}'

    def get_absolute_url(self):
        return reverse('booking_detail', args=[self.pk])

    @property
    def owner_user_id(self):
        return self.pet.owner_id

    @property
    def start_datetime(self):
        return datetime.datetime.combine(self.visit_date, self.visit_time)

    @property
    def is_past(self):
        """True once the appointment's date and time have passed (clinic local time)."""
        return self.start_datetime <= timezone.localtime(timezone.now()).replace(tzinfo=None)

    @property
    def display_status(self):
        """What the pages show: a 'Booked' visit whose time has gone by is shown as 'Past' until an admin completes it."""
        if self.status == 'Booked' and self.is_past:
            return 'Past (not yet completed)'
        return self.status

    @property
    def customer_can_change(self):
        """Customers may edit or cancel only an upcoming, still-Booked appointment."""
        return self.status == 'Booked' and not self.is_past


# ======================= Lab 6: file upload and download =======================
ALLOWED_EXTENSIONS = ['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'txt']
MAX_UPLOAD_MB = 5


def document_path(instance, filename):
    """Where an uploaded file is stored, inside MEDIA_ROOT: media/documents/user_<id>/<filename>"""
    return f'documents/user_{instance.user_id}/{filename}'


class Document(models.Model):
    """A file (vaccination card, report, photo...) uploaded by a user."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='documents')
    title = models.CharField(max_length=100)
    description = models.CharField(max_length=200, blank=True)
    file = models.FileField(upload_to=document_path,
                            validators=[FileExtensionValidator(allowed_extensions=ALLOWED_EXTENSIONS)])
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.title

    @property
    def owner_user_id(self):
        return self.user_id

    @property
    def filename(self):
        return os.path.basename(self.file.name)

    @property
    def size_display(self):
        try:
            size = self.file.size
        except (FileNotFoundError, ValueError, OSError):
            return 'missing'
        if size < 1024:
            return f'{size} B'
        if size < 1024 * 1024:
            return f'{size / 1024:.1f} KB'
        return f'{size / 1024 / 1024:.1f} MB'
