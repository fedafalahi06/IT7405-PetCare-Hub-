"""
python manage.py seed_demo
Fills the database with demo data so the app can be shown straight away.
Creates:  admin / Admin@12345  (staff)   and   sara / Sara@12345 (customer)
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Address, OwnerProfile
from grooming.models import GroomingBooking, GroomingService
from shop.models import Order, OrderItem, Product
from vet.models import MedicalRecord, Pet, VetAppointment

SERVICES = [
    ("Bath & Blow-dry", "Shampoo, conditioner and fluffy blow-dry.", "8.000", 45),
    ("Full Groom", "Bath, haircut, nail trim and ear cleaning.", "15.000", 90),
    ("Nail Trim", "Quick, stress-free nail clipping.", "3.000", 15),
    ("De-shedding Treatment", "Removes loose undercoat to reduce shedding.", "12.000", 60),
    ("Cat Lion Cut", "Popular summer cut for long-haired cats.", "18.000", 75),
]
PRODUCTS = [
    ("Premium Dog Food 5kg", "food", "14.500", 25, ["dog", "dry food"]),
    ("Salmon Cat Treats", "food", "2.250", 40, ["cat", "treats"]),
    ("Squeaky Bone Toy", "toys", "1.900", 30, ["dog", "rubber"]),
    ("Feather Wand", "toys", "1.500", 3, ["cat", "interactive"]),
    ("Orthopedic Dog Bed", "beds", "29.000", 6, ["dog", "large"]),
    ("Cozy Cat Cave", "beds", "12.750", 2, ["cat"]),
    ("Leather Collar", "collars", "6.500", 15, ["dog", "adjustable"]),
    ("Retractable Leash", "collars", "8.900", 10, ["dog"]),
    ("Pet Shampoo", "health", "3.750", 20, ["hygiene"]),
    ("Flea & Tick Drops", "health", "7.200", 12, ["dog", "cat"]),
]


class Command(BaseCommand):
    help = "Load demo data for PetCare Hub"

    def add_arguments(self, parser):
        parser.add_argument("--extra-appointments", type=int, default=2000,
                            help="Extra past appointments to make the explain() analysis meaningful")

    def handle(self, *args, **opts):
        random.seed(7)
        for model in (Order, GroomingBooking, GroomingService, MedicalRecord, VetAppointment, Pet, Product, OwnerProfile):
            model.objects.all().delete()
        User.objects.all().delete()

        admin = User.objects.create_superuser("admin", "admin@petcarehub.bh", "Admin@12345",
                                              first_name="Dr. Huda", last_name="Ahmed")
        sara = User.objects.create_user("sara", "sara@example.com", "Sara@12345", first_name="Sara", last_name="Ali")
        ali = User.objects.create_user("ali", "ali@example.com", "Ali@12345", first_name="Ali", last_name="Hasan")
        for u, city in ((sara, "Manama"), (ali, "Riffa"), (admin, "Manama")):
            OwnerProfile.objects.create(user=u, phone="+973 3" + str(random.randint(1000000, 9999999)),
                                        address=Address(street="Road " + str(random.randint(100, 999)), city=city))

        services = [GroomingService.objects.create(name=n, description=d, price=Decimal(p), duration_minutes=m)
                    for n, d, p, m in SERVICES]
        products = [Product.objects.create(name=n, category=c, description=f"{n} — quality pick for happy pets.",
                                           price=Decimal(p), stock=s, tags=t) for n, c, p, s, t in PRODUCTS]

        luna = Pet.objects.create(owner=sara, name="Luna", species="cat", breed="Persian",
                                  birth_date=date(2021, 4, 2), weight_kg=Decimal("4.20"), allergies=["chicken"])
        max_ = Pet.objects.create(owner=sara, name="Max", species="dog", breed="Golden Retriever",
                                  birth_date=date(2019, 9, 15), weight_kg=Decimal("31.50"))
        coco = Pet.objects.create(owner=ali, name="Coco", species="bird", breed="Cockatiel")
        pets = [luna, max_, coco]

        now = timezone.now().replace(minute=0, second=0, microsecond=0)
        past = VetAppointment.objects.create(owner=sara, pet=max_, scheduled_at=now - timedelta(days=20, hours=-2),
                                             reason="Limping on back leg", status="completed")
        MedicalRecord.objects.create(pet=max_, appointment=past, visit_date=past.scheduled_at.date(),
                                     vet_name="Dr. Huda Ahmed", diagnosis="Mild ligament strain",
                                     treatment="Rest for 2 weeks, short walks only.",
                                     medications=["Carprofen 75mg", "Joint supplement"],
                                     follow_up_date=(now + timedelta(days=5)).date())
        MedicalRecord.objects.create(pet=luna, visit_date=date(2026, 6, 10), vet_name="Dr. Huda Ahmed",
                                     diagnosis="Annual vaccination", treatment="FVRCP booster given.",
                                     medications=["FVRCP vaccine"])
        tomorrow10 = timezone.localtime(now).replace(hour=10) + timedelta(days=1)
        VetAppointment.objects.create(owner=sara, pet=luna, scheduled_at=tomorrow10, reason="Sneezing and watery eyes")
        VetAppointment.objects.create(owner=sara, pet=max_, scheduled_at=tomorrow10 + timedelta(days=4),
                                      reason="Follow-up for leg strain", status="confirmed")
        VetAppointment.objects.create(owner=ali, pet=coco, scheduled_at=tomorrow10 + timedelta(days=2, hours=3),
                                      reason="Feather plucking")

        # Extra historic appointments so explain() shows a real difference between COLLSCAN and IXSCAN
        reasons = ["Vaccination", "Check-up", "Skin rash", "Dental cleaning", "Ear infection", "Weight check"]
        bulk = []
        for i in range(opts["extra_appointments"]):
            p = random.choice(pets)
            bulk.append(VetAppointment(owner=p.owner, pet=p, reason=random.choice(reasons),
                                       scheduled_at=timezone.localtime(now - timedelta(days=random.randint(30, 900))).replace(
                                           hour=random.randint(8, 19), minute=random.choice([0, 30]), second=0, microsecond=0),
                                       status=random.choice(["completed"] * 8 + ["cancelled"] * 2)))
        VetAppointment.objects.bulk_create(bulk)

        GroomingBooking.objects.create(owner=sara, pet=max_, service=services[1],
                                       scheduled_at=tomorrow10 + timedelta(days=1, hours=2), notes="He is scared of dryers")
        GroomingBooking.objects.create(owner=sara, pet=luna, service=services[4],
                                       scheduled_at=now - timedelta(days=10), status="completed")

        items = [OrderItem(product_id=products[0].pk, product_name=products[0].name, unit_price=products[0].price, quantity=1),
                 OrderItem(product_id=products[2].pk, product_name=products[2].name, unit_price=products[2].price, quantity=2)]
        Order.objects.create(customer=sara, items=items, shipping_address=Address(street="Road 455", city="Manama"),
                             total=sum(i.unit_price * i.quantity for i in items), status="delivered")
        items = [OrderItem(product_id=products[1].pk, product_name=products[1].name, unit_price=products[1].price, quantity=3)]
        Order.objects.create(customer=ali, items=items, shipping_address=Address(street="Road 120", city="Riffa"),
                             total=sum(i.unit_price * i.quantity for i in items))

        self.stdout.write(self.style.SUCCESS(
            "Demo data loaded.\n  Staff login:    admin / Admin@12345\n  Customer login: sara / Sara@12345"))
