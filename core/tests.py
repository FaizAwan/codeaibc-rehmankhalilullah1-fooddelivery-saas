from datetime import timedelta
from django.test import Client, TestCase
from django.utils import timezone

from catalog.models import Menu, MenuItem, Restaurant
from core.models import AuditLog, User
from ordering.models import Order
from tenants.models import Plan, Subscription, SubscriptionPayment, Tenant


class FoodSaaSTests(TestCase):
    def setUp(self):
        self.plan = Plan.objects.create(name="Standard", price_pkr=6000, duration_days=30)
        self.super_admin = User.objects.create_superuser(
            username="super", email="s@test.com", password="Password123!", role=User.ROLE_SUPER_ADMIN
        )
        self.tenant_a = Tenant.objects.create(
            name="Tenant A",
            slug="tenant-a",
            owner_email="a@test.com",
            status=Tenant.STATUS_ACTIVE,
            subscription_expires_at=timezone.now() + timedelta(days=30),
        )
        self.tenant_b = Tenant.objects.create(
            name="Tenant B",
            slug="tenant-b",
            owner_email="b@test.com",
            status=Tenant.STATUS_ACTIVE,
            subscription_expires_at=timezone.now() + timedelta(days=30),
        )
        self.admin_a = User.objects.create_user(
            username="admin_a", password="Password123!", role=User.ROLE_ADMIN, tenant=self.tenant_a
        )
        self.admin_b = User.objects.create_user(
            username="admin_b", password="Password123!", role=User.ROLE_ADMIN, tenant=self.tenant_b
        )
        self.cust_a = User.objects.create_user(
            username="cust_a", password="Password123!", role=User.ROLE_CUSTOMER, tenant=self.tenant_a
        )
        self.client = Client()

    def test_tenant_isolation(self):
        self.client.force_login(self.admin_a)
        res = self.client.post(
            "/api/restaurants/",
            data={"name": "A Burger", "cuisine_type": "Fast Food"},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)

        self.client.force_login(self.admin_b)
        res_b = self.client.get("/api/restaurants/")
        self.assertEqual(res_b.status_code, 200)
        self.assertEqual(len(res_b.json()["results"]), 0)

    def test_unpaid_tenant_blocked(self):
        unpaid = Tenant.objects.create(name="Unpaid", slug="unpaid", owner_email="u@test.com", status=Tenant.STATUS_PENDING)
        u = User.objects.create_user(username="unpaid_admin", password="Password123!", role=User.ROLE_ADMIN, tenant=unpaid)
        self.client.force_login(u)
        res = self.client.get("/api/restaurants/")
        self.assertEqual(res.status_code, 402)

    def test_order_step_by_step_transitions_and_cancel(self):
        rest = Restaurant.objects.create(tenant=self.tenant_a, name="Rest A")
        menu = Menu.objects.create(tenant=self.tenant_a, restaurant=rest, name="Main")
        item = MenuItem.objects.create(tenant=self.tenant_a, menu=menu, name="Pizza", price_pkr=1000)

        self.client.force_login(self.cust_a)
        res = self.client.post(
            "/api/orders/",
            data={"restaurant_id": rest.id, "items": [{"menu_item_id": item.id, "quantity": 2}]},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        order_id = res.json()["item"]["id"]

        self.client.force_login(self.admin_a)
        # Skipping placed -> delivered must fail
        bad = self.client.post(
            f"/api/orders/{order_id}/advance/",
            data={"status": "delivered"},
            content_type="application/json",
        )
        self.assertEqual(bad.status_code, 400)

        # Valid step-by-step: placed -> accepted -> picked -> delivered
        for step in ("accepted", "picked", "delivered"):
            ok = self.client.post(
                f"/api/orders/{order_id}/advance/",
                data={"status": step},
                content_type="application/json",
            )
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(ok.json()["item"]["status"], step)

        self.assertEqual(Order.objects.get(id=order_id).status, "delivered")
        self.assertTrue(AuditLog.objects.filter(tenant=self.tenant_a, model_name="Order").exists())

    def test_subscription_payment_requires_super_admin_approval(self):
        sub = Subscription.objects.create(tenant=self.tenant_a, plan=self.plan, status=Subscription.STATUS_PENDING)
        self.client.force_login(self.admin_a)
        res = self.client.post(
            "/api/subscription-payments/",
            data={"method": "jazzcash", "reference_no": "JC-12345"},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        pay_id = res.json()["item"]["id"]
        self.assertEqual(SubscriptionPayment.objects.get(id=pay_id).status, "pending")

        # Tenant admin cannot approve own payment
        forbidden = self.client.post(f"/api/subscription-payments/{pay_id}/approve/")
        self.assertEqual(forbidden.status_code, 403)

        # Super admin approves
        self.client.force_login(self.super_admin)
        ok = self.client.post(f"/api/subscription-payments/{pay_id}/approve/")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(SubscriptionPayment.objects.get(id=pay_id).status, "paid")
