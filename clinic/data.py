"""Content for the PawPoint site. The views pass this data to the templates."""

CLINIC = {
    'name': 'PawPoint Pet Care & Veterinary Clinic',
    'short_name': 'PawPoint',
    'address': '14 Green Park Road, Sample City 000001',
    'phone': '+91 80 4000 1234',
    'phone_link': '+918040001234',
    'email': 'care@pawpoint.example',
}

NAV_LINKS = [
    {'label': 'Home', 'url_name': 'index'},
    {'label': 'Services', 'url_name': 'services'},
    {'label': 'Book appointment', 'url_name': 'appointment'},
    {'label': 'Bookings', 'url_name': 'booking_list'},
    {'label': 'Pets', 'url_name': 'pet_list'},
    {'label': 'Documents', 'url_name': 'document_list'},
]

# Menu shown to a logged-in administrator (customers and visitors get NAV_LINKS above).
ADMIN_NAV_LINKS = [
    {'label': 'Home', 'url_name': 'index'},
    {'label': 'Dashboard', 'url_name': 'admin_dashboard'},
    {'label': 'Services', 'url_name': 'service_manage'},
    {'label': 'Doctors', 'url_name': 'vet_manage'},
    {'label': 'Appointments', 'url_name': 'booking_list'},
    {'label': 'Pets', 'url_name': 'pet_list'},
    {'label': 'Documents', 'url_name': 'document_list'},
]

# The order of these rows matters: script.js highlights today's row by position.
HOURS = [
    {'day': 'Mon to Fri', 'hours': '9:00 am to 7:00 pm'},
    {'day': 'Saturday', 'hours': '9:00 am to 5:00 pm'},
    {'day': 'Sunday', 'hours': 'Emergencies only'},
]

SERVICES = [
    {'key': 'checkup', 'name': 'General check-up', 'suitable': 'Dogs, cats, small pets',
     'minutes': 30, 'fee': 500, 'group': 'health', 'group_label': 'Health care'},
    {'key': 'vaccination', 'name': 'Vaccination (per dose)', 'suitable': 'Puppies, kittens, adults',
     'minutes': 15, 'fee': 700, 'group': 'health', 'group_label': 'Health care'},
    {'key': 'deworming', 'name': 'Deworming and flea treatment', 'suitable': 'Dogs, cats',
     'minutes': 15, 'fee': 400, 'group': 'health', 'group_label': 'Health care'},
    {'key': 'microchip', 'name': 'Microchipping', 'suitable': 'Dogs, cats',
     'minutes': 15, 'fee': 1500, 'group': 'health', 'group_label': 'Health care'},
    {'key': 'dental', 'name': 'Dental scaling', 'suitable': 'Dogs, cats',
     'minutes': 60, 'fee': 2500, 'group': 'health', 'group_label': 'Health care'},
    {'key': 'bath', 'name': 'Bath and blow-dry', 'suitable': 'Dogs, cats',
     'minutes': 45, 'fee': 700, 'group': 'grooming', 'group_label': 'Grooming'},
    {'key': 'grooming', 'name': 'Full grooming', 'suitable': 'Dogs, cats',
     'minutes': 90, 'fee': 1200, 'group': 'grooming', 'group_label': 'Grooming'},
]
for _s in SERVICES:
    _s['fee_display'] = f"{_s['fee']:,}"      # 1500 -> "1,500"

VETS = [
    {'key': 'rao', 'name': 'Dr. Ananya Rao', 'speciality': 'General practice',
     'about': 'Check-ups, vaccination and long-term care for dogs and cats.'},
    {'key': 'menon', 'name': 'Dr. Karthik Menon', 'speciality': 'Surgery and dental care',
     'about': 'Dental scaling, minor surgery and post-operative care.'},
    {'key': 'thomas', 'name': 'Dr. Sara Thomas', 'speciality': 'Cats and small pets',
     'about': 'Gentle care for cats, rabbits, guinea pigs and birds.'},
]

TIME_SLOTS = ['9:00 am', '10:00 am', '11:00 am', '12:00 pm', '2:00 pm',
              '3:00 pm', '4:00 pm', '5:00 pm', '6:00 pm']

HIGHLIGHTS = [
    'Licensed vets who treat dogs, cats, rabbits and birds.',
    'Same-day slots for pets that are unwell.',
    'Calm, gentle handling to keep visits low-stress.',
    'A clear fee list, so there are no surprise charges.',
    'Email reminders before every vaccination is due.',
]

BOOKING_STEPS = [
    'Choose a service and a preferred vet.',
    'Pick a date and time that suits you.',
    'Tell us about your pet and why you are visiting.',
    'Check your email for the booking confirmation.',
]

FEATURED = [
    {'title': 'General check-up', 'image': 'service-checkup.svg', 'anchor': 'checkups',
     'alt': 'Stethoscope and heart icon for check-ups',
     'text': 'A full nose-to-tail health exam with advice on food and weight.'},
    {'title': 'Vaccination', 'image': 'service-vaccine.svg', 'anchor': 'vaccination',
     'alt': 'Syringe icon for vaccinations',
     'text': 'Core vaccines for puppies, kittens and adult pets, including rabies.'},
    {'title': 'Grooming', 'image': 'service-grooming.svg', 'anchor': 'grooming',
     'alt': 'Bathtub with soap bubbles for grooming',
     'text': "Bath, brush and trim from a groomer who knows your pet's coat."},
]

OFFERS = [
    {'id': 'checkups', 'image': 'service-checkup.svg', 'alt': 'Stethoscope and heart icon',
     'caption': 'Check-ups take about 30 minutes.', 'title': 'General check-up',
     'intro': 'A full health exam for pets of any age. We recommend one every year, or every six months for senior pets.',
     'points': ['Weight, heart, lungs, skin, eyes, ears and teeth checked',
                'Diet and exercise advice',
                'Flea, tick and worm prevention plan'],
     'link': None},
    {'id': 'vaccination', 'image': 'service-vaccine.svg', 'alt': 'Syringe icon',
     'caption': 'Vaccinations take about 15 minutes.', 'title': 'Vaccination',
     'intro': 'Protects your pet from serious, preventable diseases. Puppies and kittens need a short series of doses, then yearly boosters.',
     'points': ['Combination vaccines for dogs and cats',
                'Rabies vaccine and a signed certificate',
                'Reminder email before the next dose is due'],
     'link': {'url': 'https://www.who.int/news-room/fact-sheets/detail/rabies',
              'text': 'Why rabies vaccination matters (WHO fact sheet)'}},
    {'id': 'grooming', 'image': 'service-grooming.svg', 'alt': 'Bathtub with soap bubbles',
     'caption': 'A full groom takes about 90 minutes.', 'title': 'Grooming',
     'intro': "Gentle bathing and coat care that suits your pet's skin and breed.",
     'points': ['Bath with a vet-approved shampoo',
                'Brushing, de-matting and coat trim',
                'Nail clipping and ear cleaning'],
     'link': None},
]

VACCINE_SCHEDULE = [
    {'age': '6 to 8 weeks', 'puppy': 'DHPP, dose 1', 'kitten': 'FVRCP, dose 1'},
    {'age': '10 to 12 weeks', 'puppy': 'DHPP, dose 2', 'kitten': 'FVRCP, dose 2'},
    {'age': '12 to 16 weeks', 'puppy': 'DHPP, dose 3 and first rabies', 'kitten': 'FVRCP, dose 3 and first rabies'},
    {'age': '1 year', 'puppy': 'Rabies and DHPP boosters', 'kitten': 'Rabies and FVRCP boosters'},
]

BEFORE_VISIT = [
    "Bring your pet's vaccination card, if you have one.",
    'Keep dogs on a lead and cats in a carrier.',
    'Note any changes in eating, drinking or behaviour.',
]

GOOD_TO_KNOW = [
    {'term': 'Payment', 'detail': 'Cash, UPI and cards.'},
    {'term': 'Walk-ins', 'detail': 'Emergencies only. Please book other visits.'},
    {'term': 'Cancellations', 'detail': 'Free up to 4 hours before your slot.'},
]

BRING_LIST = [
    'Vaccination card or past records',
    'A list of any medicines your pet takes',
    'A lead for dogs or a carrier for cats',
]
