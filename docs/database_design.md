# PawPoint: database design

PawPoint is a pet clinic web application. Owners register their pets, choose a service and a vet, and book appointments.
The database is SQLite (`db.sqlite3`), created and managed by Django models and migrations.

The ER diagram is in `docs/er_diagram.png`. The relational schema below uses the same table and column names as the Django models in `clinic/models.py` and the real tables in `db.sqlite3`.

## 1. Application tables (6)

| # | Table | Django model | Purpose |
|---|---|---|---|
| 1 | `clinic_pet` | `Pet` | A pet. Belongs to one owner (a user). |
| 2 | `clinic_vet` | `Vet` | A doctor at the clinic. |
| 3 | `clinic_service` | `Service` | A service with its fee and duration. |
| 4 | `clinic_vetservice` | `VetService` | Junction table: which vets perform which services. |
| 5 | `clinic_appointment` | `Appointment` | A booking that links a pet, a service and (optionally) a vet. |
| 6 | `clinic_document` | `Document` | A file (vaccination card, report) uploaded by a user. |

`auth_user` is Django's own table for login accounts. It is referenced by foreign keys but is a system table, so it is not counted in the 6.

## 2. Relational schema

Notation: **PK** primary key, **FK** foreign key, `NN` NOT NULL, `UQ` UNIQUE.

```
auth_user (id PK, username UQ NN, email, password NN, is_superuser, date_joined, ...)      <- Django system table

clinic_pet (id PK,
            owner_id FK -> auth_user.id NN,
            name NN, species NN, breed, age_years CHECK(0..40), sex)

clinic_vet (id PK,
            name NN, speciality NN, about, email UQ, phone)

clinic_service (id PK,
                name UQ NN, category NN, suitable_for,
                fee NN CHECK(fee >= 0),
                duration_minutes NN CHECK(duration_minutes >= 1))

clinic_vetservice (id PK,
                   vet_id FK -> clinic_vet.id NN,
                   service_id FK -> clinic_service.id NN,
                   years_experience NN DEFAULT 0 CHECK(<= 60),
                   UNIQUE (vet_id, service_id))

clinic_appointment (id PK,
                    pet_id FK -> clinic_pet.id NN,
                    service_id FK -> clinic_service.id NN,
                    vet_id FK -> clinic_vet.id  (NULL = no preference),
                    visit_date NN, visit_time NN,
                    status NN DEFAULT 'Booked' CHECK(status IN ('Booked','Completed','Cancelled')),
                    contact_phone NN, notes, reminders NN DEFAULT 1, created_at NN,
                    UNIQUE (vet_id, visit_date, visit_time) WHERE status <> 'Cancelled')

clinic_document (id PK,
                 user_id FK -> auth_user.id NN,
                 title NN, description, file NN, uploaded_at NN)
```

## 3. Relationships and cardinality

| Relationship | Type | How it is stored |
|---|---|---|
| User owns Pet | one-to-many (1 : N) | `clinic_pet.owner_id` |
| Pet has Appointment | one-to-many (1 : N) | `clinic_appointment.pet_id` |
| Service is booked in Appointment | one-to-many (1 : N) | `clinic_appointment.service_id` |
| Vet attends Appointment | one-to-many, optional (0..1 : N) | `clinic_appointment.vet_id` (may be NULL) |
| User uploads Document | one-to-many (1 : N) | `clinic_document.user_id` |
| **Vet performs Service** | **many-to-many (M : N)** | **junction table `clinic_vetservice`** (`vet_id`, `service_id`) |

A vet can perform many services and a service can be performed by many vets, so the relationship cannot be stored in either table directly. The junction table holds one row per (vet, service) pair, plus the attribute `years_experience` that belongs to the pair.

## 4. Constraints

| Constraint | Where it is used |
|---|---|
| **PRIMARY KEY** | `id` in every table |
| **FOREIGN KEY** | `owner_id`, `pet_id`, `service_id`, `vet_id`, `user_id`; `ON DELETE` behaviour: deleting a user deletes their pets and documents (CASCADE); deleting a pet deletes its appointments (CASCADE); a service that has appointments cannot be deleted (RESTRICT); deleting a vet keeps the appointment and empties `vet_id` (SET NULL) |
| **UNIQUE** | `clinic_service.name`, `clinic_vet.email`, `auth_user.username`; composite `UNIQUE (vet_id, service_id)` and a conditional `UNIQUE (vet_id, visit_date, visit_time) WHERE status <> 'Cancelled'` (a vet cannot be double-booked, but a cancelled booking frees its slot; SQLite stores this as a partial unique index named `uq_vet_slot`) |
| **NOT NULL** | Required columns such as `clinic_pet.name`, `clinic_service.fee`, `clinic_appointment.visit_date` |
| **DEFAULT** | `clinic_appointment.status = 'Booked'`, `clinic_appointment.reminders = 1`, `clinic_vetservice.years_experience = 0` |
| **CHECK** | `fee >= 0`, `duration_minutes >= 1`, `age_years` between 0 and 40, `status IN ('Booked','Completed','Cancelled')`, `years_experience <= 60` |

## 5. Normalization

### First normal form (1NF): every column holds one atomic value, and there are no repeating groups
- A pet has one `species` and one `sex`. Nothing is stored as a list.
- A vet's services are **not** stored in a comma-separated column such as `services = "check-up, dental"`. Each (vet, service) pair is its own row in `clinic_vetservice`.
- An appointment has one date and one time in separate columns, and one service. A visit with two services would be two appointment rows, not a list inside one cell.

### Second normal form (2NF): 1NF, and no partial dependency on part of a composite key
- This matters for tables identified by a combination of columns. In `clinic_vetservice` the pair (`vet_id`, `service_id`) identifies a row (enforced by the composite UNIQUE constraint).
- The only non-key attribute is `years_experience`. It describes how long **this vet** has done **this service**, so it depends on the whole pair and not on the vet alone or the service alone. The table is in 2NF.
- If we had stored `fee` in `clinic_vetservice`, it would depend only on `service_id` (a partial dependency) and be repeated for every vet. That is why `fee` lives in `clinic_service`.

### Third normal form (3NF): 2NF, and no transitive dependency (non-key columns depend only on the key)
- `clinic_appointment` stores `service_id`, not the service's name or fee. If it stored `service_name` and `fee`, then `id -> service_id -> fee` would be a transitive dependency.
- The owner's name and email stay in `auth_user`, and the pet table stores only `owner_id`. Vet details stay in `clinic_vet` and appointments store only `vet_id`.
- `clinic_service.category` is kept as a short label in the same table. It depends directly on the service, so it is in 3NF. If categories later needed their own details (description, icon), they would move to a `category` table.

### How normalization removes anomalies

| Anomaly | If everything were in one wide table | In PawPoint |
|---|---|---|
| **Update** | Changing a fee means editing every appointment row that mentions the service, and missing one leaves inconsistent data. | The fee is stored once in `clinic_service`. One UPDATE changes it everywhere. |
| **Insert** | A new service or vet could not be added until someone books it. | Services and vets are their own tables and exist before any appointment. |
| **Delete** | Deleting the last appointment for a service would also erase the service's fee and details. | Deleting an appointment never removes the service, pet or vet. |
| **Redundancy** | Owner, pet, vet and service details repeated on every appointment. | Each fact is stored once and referenced by a foreign key. |

## 6. Consistency check
- The ER diagram (`docs/er_diagram.png`), the schema in this file, `clinic/models.py` and the tables in `db.sqlite3` all use the same six table names, columns and constraints.
- To see the schema Django generated, run `python manage.py sqlmigrate clinic 0001`, or open `db.sqlite3` in DB Browser for SQLite and read the "Database Structure" tab.
