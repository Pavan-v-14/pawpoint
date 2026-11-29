import datetime

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError
from django.forms import BaseInlineFormSet, inlineformset_factory
from django.utils import timezone

from . import data
from .models import ALLOWED_EXTENSIONS, MAX_UPLOAD_MB, Appointment, Document, Pet, Service, Vet, VetService
from .roles import ADMIN, CUSTOMER, get_role, is_admin


# ---------------------------- signup ----------------------------
class SignupForm(UserCreationForm):
    """Django's UserCreationForm plus an email field."""
    email = forms.EmailField()

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username', 'email')      # the two password fields come from UserCreationForm


class LoginForm(AuthenticationForm):
    """Django's login form plus a 'remember me' tick box (it controls how long the session lasts)."""
    remember_me = forms.BooleanField(required=False, label='Remember me')


# ---------------------------- pet ----------------------------
class PetForm(forms.ModelForm):
    class Meta:
        model = Pet
        fields = ['name', 'species', 'breed', 'age_years', 'sex']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Bruno'}),
            'breed': forms.TextInput(attrs={'placeholder': 'e.g. Labrador, or mixed'}),
            'age_years': forms.NumberInput(attrs={'min': 0, 'max': 40, 'step': '0.5', 'placeholder': 'e.g. 2.5'}),
        }


# ---------------------------- appointment ----------------------------
def _slot_choices():
    """[('', 'Choose a time'), ('09:00:00', '9:00 am'), ...]  The value is the time the database stores."""
    choices = [('', 'Choose a time')]
    for label in data.TIME_SLOTS:
        value = datetime.datetime.strptime(label, '%I:%M %p').strftime('%H:%M:%S')
        choices.append((value, label))
    return choices


def _to_time(value):
    return datetime.datetime.strptime(value, '%H:%M:%S').time()


class AppointmentForm(forms.ModelForm):
    visit_time = forms.TypedChoiceField(choices=_slot_choices(), coerce=_to_time,
                                        widget=forms.Select(attrs={'id': 'visit-time'}))
    # Not saved in the database; it only has to be ticked.
    terms = forms.BooleanField(error_messages={'required': 'Accept the cancellation policy to continue.'},
                               widget=forms.CheckboxInput(attrs={'id': 'terms'}))

    class Meta:
        model = Appointment
        fields = ['pet', 'service', 'vet', 'visit_date', 'visit_time', 'contact_phone', 'notes', 'reminders']
        widgets = {
            'pet': forms.Select(attrs={'id': 'pet'}),
            'service': forms.Select(attrs={'id': 'service'}),
            'vet': forms.Select(attrs={'id': 'vet'}),
            'visit_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'id': 'visit-date'}),
            'contact_phone': forms.TextInput(attrs={'id': 'contact-phone', 'type': 'tel',
                                                    'placeholder': '10-digit mobile number'}),
            'notes': forms.Textarea(attrs={'id': 'reason', 'rows': 4,
                                           'placeholder': 'Symptoms, allergies, past treatment or worries'}),
            'reminders': forms.CheckboxInput(attrs={'id': 'reminders'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Customers can only book for their own pets. Admins can book for any pet.
        if user is not None and is_admin(user):
            pets = Pet.objects.select_related('owner')
            self.fields['pet'].label_from_instance = lambda p: f'{p.name} ({p.get_species_display()}) - {p.owner.username}'
        else:
            pets = Pet.objects.filter(owner=user)
        self.fields['pet'].queryset = pets
        self.fields['pet'].empty_label = 'Choose a pet'
        self.fields['vet'].empty_label = 'No preference'

    def clean_visit_date(self):
        day = self.cleaned_data['visit_date']
        if 'visit_date' in self.changed_data:       # an old appointment can still be edited
            if day < datetime.date.today():
                raise ValidationError('Choose today or a future date.')
            if day.weekday() == 6:
                raise ValidationError('We are closed on Sundays except for emergencies. Choose another day.')
        return day

    def clean(self):
        cleaned = super().clean()
        day, slot, vet = cleaned.get('visit_date'), cleaned.get('visit_time'), cleaned.get('vet')
        service = cleaned.get('service')
        if day and slot and day.weekday() == 5 and slot.hour >= 17:
            self.add_error('visit_time', 'We close at 5:00 pm on Saturdays. Choose an earlier time.')
        # Many-to-many rule: a chosen vet must be one of the vets who perform this service.
        if vet and service:
            offered = VetService.objects.filter(service=service)
            if offered.exists() and not offered.filter(vet=vet).exists():
                self.add_error('vet', f'{vet.name} does not perform "{service.name}". Choose another vet or "No preference".')
        pet = cleaned.get('pet')
        status = cleaned.get('status') or self.instance.status or 'Booked'
        if status == 'Cancelled':
            return cleaned                     # a cancelled appointment does not occupy any slot
        if day and slot and pet:
            same_pet = (Appointment.objects.filter(pet=pet, visit_date=day, visit_time=slot)
                        .exclude(status='Cancelled'))
            if self.instance.pk:
                same_pet = same_pet.exclude(pk=self.instance.pk)
            if same_pet.exists():
                self.add_error('visit_time', f'{pet.name} already has an appointment at that time. Choose another time.')
        if day and slot and vet:
            clash = Appointment.objects.filter(vet=vet, visit_date=day, visit_time=slot).exclude(status='Cancelled')
            if self.instance.pk:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                self.add_error('vet', f'{vet.name} is already booked at that time. Choose another time or vet.')
        return cleaned


# ---------------------------- documents (Lab 6) ----------------------------
class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['title', 'description', 'file']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': "e.g. Bruno's vaccination card"}),
            'description': forms.TextInput(attrs={'placeholder': 'Optional note'}),
        }

    def clean_file(self):
        uploaded = self.cleaned_data['file']
        if uploaded.size > MAX_UPLOAD_MB * 1024 * 1024:       # the extension is checked by the model's validator
            raise ValidationError(f'The file is too large. The limit is {MAX_UPLOAD_MB} MB.')
        return uploaded


# ======================= administrator forms =======================
class AdminAppointmentForm(AppointmentForm):
    """Used by admins to edit any booking. No cancellation-policy tick box, and the status can be changed."""
    class Meta(AppointmentForm.Meta):
        fields = AppointmentForm.Meta.fields + ['status']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop('terms', None)
        self.fields['status'].widget.attrs['id'] = 'status'
        self.fields['status'].help_text = 'An appointment can be marked Completed only after its date and time have passed.'

    def clean(self):
        cleaned = super().clean()
        day, slot = cleaned.get('visit_date'), cleaned.get('visit_time')
        if cleaned.get('status') == 'Completed' and day and slot:
            now = timezone.localtime(timezone.now()).replace(tzinfo=None)       # the clinic's local time
            if datetime.datetime.combine(day, slot) > now:
                self.add_error('status', 'This appointment is on '
                               f'{day.strftime("%d %b %Y")} at {slot.strftime("%I:%M %p").lstrip("0").lower()}. '
                               'It can be marked Completed only after that time has passed.')
        return cleaned


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['name', 'category', 'suitable_for', 'fee', 'duration_minutes']
        labels = {'suitable_for': 'Suitable for', 'fee': 'Fee (\u20b9)', 'duration_minutes': 'Duration (minutes)'}
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. General check-up'}),
            'suitable_for': forms.TextInput(attrs={'placeholder': 'e.g. Dogs, cats'}),
            'fee': forms.NumberInput(attrs={'min': 0, 'step': '0.01'}),
            'duration_minutes': forms.NumberInput(attrs={'min': 1, 'step': '1'}),
        }


class VetForm(forms.ModelForm):
    class Meta:
        model = Vet
        fields = ['name', 'speciality', 'about', 'email', 'phone']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Dr. Ananya Rao'}),
            'speciality': forms.TextInput(attrs={'placeholder': 'e.g. General practice'}),
            'about': forms.Textarea(attrs={'rows': 3}),
        }


class VetServiceForm(forms.ModelForm):
    class Meta:
        model = VetService
        fields = ['service', 'years_experience']
        labels = {'years_experience': 'Years of experience'}
        widgets = {'years_experience': forms.NumberInput(attrs={'min': 0, 'max': 60})}


class BaseVetServiceFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        seen = set()
        for form in self.forms:
            if not hasattr(form, 'cleaned_data') or form.cleaned_data.get('DELETE'):
                continue
            service = form.cleaned_data.get('service')
            if service is None:
                continue
            if service.pk in seen:
                raise ValidationError(f'"{service.name}" is listed more than once. Each service can be added only once.')
            seen.add(service.pk)


# The services a doctor performs, edited on the doctor's own page (rows of the clinic_vetservice table).
VetServiceFormSet = inlineformset_factory(Vet, VetService, form=VetServiceForm, formset=BaseVetServiceFormSet,
                                          extra=2, can_delete=True)

ROLE_CHOICES = [(CUSTOMER, 'Customer'), (ADMIN, 'Admin')]


class _UserRoleMixin:
    """Adds a 'role' field and saves it by putting the user into exactly one of the two groups."""

    def _init_role(self, editing_self=False):
        self.fields['role'] = forms.ChoiceField(choices=ROLE_CHOICES, label='Role')
        if self.instance.pk:
            self.fields['role'].initial = get_role(self.instance) or CUSTOMER
        if editing_self:        # an admin cannot demote or deactivate their own account and lock themselves out
            self.fields['role'].disabled = True
            self.fields['is_active'].disabled = True

    def _save_role(self, user):
        role = self.cleaned_data.get('role') or CUSTOMER
        if self.fields['role'].disabled:
            return
        user.groups.remove(*Group.objects.filter(name__in=[ADMIN, CUSTOMER]))
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)


class AdminUserCreateForm(_UserRoleMixin, UserCreationForm):
    email = forms.EmailField(required=False)
    is_active = forms.BooleanField(required=False, initial=True, label='Account is active')

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_role()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_active = self.cleaned_data.get('is_active', True)
        if commit:
            user.save()
            self._save_role(user)
        return user


class AdminUserEditForm(_UserRoleMixin, forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ['username', 'email', 'is_active']
        labels = {'is_active': 'Account is active'}

    def __init__(self, *args, editing_self=False, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_role(editing_self)

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            self._save_role(user)
        return user
