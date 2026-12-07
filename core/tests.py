from datetime import timedelta
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Profile, Event, Shift, Signup

class VolunteerWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("volunteer", password="StrongPass123!")
        Profile.objects.create(user=self.user, role="VOLUNTEER")
        self.event = Event.objects.create(title="Community Clean-up", location="Central Park",
            start_date=timezone.localdate(), end_date=timezone.localdate()+timedelta(days=1), created_by=self.user)
        self.shift = Shift.objects.create(event=self.event, title="Morning Team", zone="North",
            starts_at=timezone.now()+timedelta(days=1), ends_at=timezone.now()+timedelta(days=1, hours=2), capacity=2)
        self.client = Client()
        self.client.login(username="volunteer", password="StrongPass123!")

    def test_dashboard_requires_login(self):
        c = Client(); response = c.get("/")
        self.assertEqual(response.status_code, 302)

    def test_dashboard_loads(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_signup_success(self):
        response = self.client.post(f"/shifts/{self.shift.id}/signup/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Signup.objects.filter(status="CONFIRMED").count(), 1)

    def test_duplicate_signup_blocked(self):
        self.client.post(f"/shifts/{self.shift.id}/signup/")
        self.client.post(f"/shifts/{self.shift.id}/signup/")
        self.assertEqual(Signup.objects.filter(status="CONFIRMED").count(), 1)

    def test_full_shift_blocked(self):
        other = User.objects.create_user("other", password="StrongPass123!")
        Profile.objects.create(user=other)
        Signup.objects.create(shift=self.shift, volunteer=other)
        self.shift.capacity = 1; self.shift.save()
        self.client.post(f"/shifts/{self.shift.id}/signup/")
        self.assertFalse(Signup.objects.filter(shift=self.shift, volunteer=self.user, status="CONFIRMED").exists())

    def test_overlapping_shift_blocked(self):
        overlap = Shift.objects.create(event=self.event, title="Overlapping", zone="South",
            starts_at=self.shift.starts_at+timedelta(minutes=30), ends_at=self.shift.ends_at+timedelta(hours=1), capacity=4)
        Signup.objects.create(shift=self.shift, volunteer=self.user)
        self.client.post(f"/shifts/{overlap.id}/signup/")
        self.assertFalse(Signup.objects.filter(shift=overlap, volunteer=self.user, status="CONFIRMED").exists())

    def test_api_returns_live_data(self):
        self.assertEqual(self.client.get("/api/dashboard/").status_code, 200)

    def test_events_page(self):
        self.assertEqual(self.client.get("/events/").status_code, 200)

    def test_shifts_page(self):
        self.assertEqual(self.client.get("/shifts/").status_code, 200)

    def test_announcements_page(self):
        self.assertEqual(self.client.get("/announcements/").status_code, 200)

    def test_withdrawal_releases_capacity(self):
        self.client.post(f"/shifts/{self.shift.id}/signup/")
        item = Signup.objects.get(shift=self.shift, volunteer=self.user)
        self.client.post(f"/signups/{item.id}/withdraw/", {"csrfmiddlewaretoken": "test"})
        item.refresh_from_db()
        self.assertEqual(item.status, "WITHDRAWN")

    def test_nonexistent_shift_returns_404(self):
        self.assertEqual(self.client.post("/shifts/99999/signup/").status_code, 404)

    def test_anonymous_cannot_access_shifts(self):
        self.assertEqual(Client().get("/shifts/").status_code, 302)

    def test_api_requires_login(self):
        self.assertEqual(Client().get("/api/dashboard/").status_code, 302)

    def test_signup_is_unique_at_database_level(self):
        Signup.objects.create(shift=self.shift, volunteer=self.user)
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Signup.objects.create(shift=self.shift, volunteer=self.user)

    def test_shift_capacity_constraint(self):
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Shift.objects.create(event=self.event, title="Invalid", zone="A",
                    starts_at=self.shift.starts_at, ends_at=self.shift.ends_at, capacity=0)

    def test_shift_time_constraint(self):
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Shift.objects.create(event=self.event, title="Invalid time", zone="A",
                    starts_at=self.shift.ends_at, ends_at=self.shift.starts_at, capacity=1)
