from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone

from catalog.models import Menu, MenuItem, Restaurant
from core.models import User
from delivery.models import Rider
from ordering.models import Coupon, Customer
from tenants.models import Plan, Subscription, Tenant


class Command(BaseCommand):
    help = "Seeds demo data for the Multi-Tenant Food Delivery SaaS."

    def handle(self, *args, **options):
        plan, _ = Plan.objects.get_or_create(
            name="Standard Monthly",
            defaults={"price_pkr": 6000, "duration_days": 30, "description": "PKR 6,000/month SaaS plan"},
        )

        if not User.objects.filter(username="superadmin").exists():
            User.objects.create_superuser(
                username="superadmin",
                email="super@foodsaas.pk",
                password="SuperPassword123!",
                role=User.ROLE_SUPER_ADMIN,
            )

        tenant, _ = Tenant.objects.get_or_create(
            slug="lahore-bites",
            defaults={
                "name": "Lahore Bites",
                "owner_email": "owner@lahorebites.pk",
                "status": Tenant.STATUS_ACTIVE,
                "subscription_expires_at": timezone.now() + timedelta(days=30),
            },
        )
        Subscription.objects.get_or_create(tenant=tenant, plan=plan, defaults={"status": Subscription.STATUS_ACTIVE})

        demo_users = [
            ("admin_lb", User.ROLE_ADMIN),
            ("rest_lb", User.ROLE_RESTAURANT),
            ("rider_lb", User.ROLE_RIDER),
            ("cust_lb", User.ROLE_CUSTOMER),
        ]
        created_users = {}
        for uname, role in demo_users:
            u, created = User.objects.get_or_create(
                username=uname,
                defaults={"email": f"{uname}@lahorebites.pk", "role": role, "tenant": tenant},
            )
            if created:
                u.set_password("DemoPass123!")
                u.save()
            created_users[role] = u

        rest, _ = Restaurant.objects.get_or_create(
            tenant=tenant,
            name="Lahore Karahi House",
            defaults={"owner": created_users[User.ROLE_RESTAURANT], "cuisine_type": "Pakistani", "address": "Gulberg III, Lahore"},
        )
        menu, _ = Menu.objects.get_or_create(tenant=tenant, restaurant=rest, name="Main Menu")
        MenuItem.objects.get_or_create(tenant=tenant, menu=menu, name="Chicken Karahi", defaults={"price_pkr": 1450})
        MenuItem.objects.get_or_create(tenant=tenant, menu=menu, name="Garlic Naan", defaults={"price_pkr": 80})

        Rider.objects.get_or_create(
            tenant=tenant, user=created_users[User.ROLE_RIDER], defaults={"full_name": "Ali Rider", "vehicle_type": "Bike"}
        )
        Customer.objects.get_or_create(
            tenant=tenant, user=created_users[User.ROLE_CUSTOMER], defaults={"full_name": "Sara Customer"}
        )
        Coupon.objects.get_or_create(tenant=tenant, code="WELCOME10", defaults={"discount_percent": 10, "max_discount_pkr": 300})

        self.stdout.write(self.style.SUCCESS("Demo data seeded! Login with admin_lb / DemoPass123! or superadmin / SuperPassword123!"))
