from django.contrib import admin

from .models import Appointment, Document, Pet, Service, Vet, VetService


@admin.register(Pet)
class PetAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'species', 'owner', 'age_years')
    list_filter = ('species',)
    search_fields = ('name', 'owner__username')


class VetServiceInline(admin.TabularInline):
    """Lets you tick which services a vet performs, on the vet's own page."""
    model = VetService
    extra = 1


@admin.register(Vet)
class VetAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'speciality', 'email')
    inlines = [VetServiceInline]


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'fee', 'duration_minutes')
    list_filter = ('category',)


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'pet', 'service', 'vet', 'visit_date', 'visit_time', 'status')
    list_filter = ('status', 'service', 'vet', 'visit_date')
    search_fields = ('pet__name', 'pet__owner__username')


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'file', 'uploaded_at')
    search_fields = ('title', 'user__username')
