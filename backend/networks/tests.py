from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .diagnostics import record_simulation
from .models import Alert, Device, Measurement, Network


class SmartNetworkTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="tech", password="Safe-test-password-123")
        self.other_user = user_model.objects.create_user(username="other", password="Safe-test-password-123")
        self.network = Network.objects.create(owner=self.user, name="Laboratoire")
        self.device = Device.objects.create(network=self.network, name="Serveur test", address="192.0.2.10")

    def test_simulation_marks_measurement_and_alert_and_explains_anomaly(self):
        measurement, alert = record_simulation(self.device, "high_latency")

        self.assertTrue(measurement.is_simulated)
        self.assertEqual(measurement.source, Measurement.Source.SIMULATION)
        self.assertTrue(alert.is_simulated)
        self.assertEqual(alert.priority, Alert.Priority.MEDIUM)
        self.assertIn("850 ms", alert.explanation)
        self.assertEqual(alert.diagnoses.count(), 1)

    def test_recovery_simulation_does_not_open_alert(self):
        measurement, alert = record_simulation(self.device, "recovered")

        self.assertTrue(measurement.available)
        self.assertIsNone(alert)
        self.assertEqual(Alert.objects.count(), 0)

    def test_network_data_is_scoped_to_logged_in_owner(self):
        self.client.force_login(self.other_user)

        response = self.client.get(reverse("network-detail", args=[self.network.id]))

        self.assertEqual(response.status_code, 404)

    def test_api_requires_login_and_only_returns_owned_networks(self):
        response = self.client.get("/api/networks/")
        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.user)
        response = self.client.get("/api/networks/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([network["name"] for network in response.json()], ["Laboratoire"])

    def test_api_detail_is_scoped_to_owner(self):
        self.client.force_login(self.other_user)
        response = self.client.get(f"/api/networks/{self.network.id}/")
        self.assertEqual(response.status_code, 404)

    def test_create_network_assigns_owner(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("network-create"),
            {"name": "Bureau", "description": "", "site": "Dakar"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Network.objects.filter(owner=self.user, name="Bureau").exists())

    def test_simulate_view_creates_alert_for_owner_only(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("simulate", args=[self.device.id]),
            {"scenario": "unavailable"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Alert.objects.filter(device=self.device).count(), 1)

        self.client.force_login(self.other_user)
        response = self.client.post(
            reverse("simulate", args=[self.device.id]),
            {"scenario": "unavailable"},
        )
        self.assertEqual(response.status_code, 404)

    def test_close_alert_marks_closed_and_ignores_external_referer(self):
        _, alert = record_simulation(self.device, "unavailable")
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("close-alert", args=[alert.id]),
            HTTP_REFERER="https://evil.example/phish",
        )
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("evil.example", response["Location"])
        alert.refresh_from_db()
        self.assertEqual(alert.status, Alert.Status.CLOSED)

    def test_close_alert_is_scoped_to_owner(self):
        _, alert = record_simulation(self.device, "unavailable")
        self.client.force_login(self.other_user)
        response = self.client.post(reverse("close-alert", args=[alert.id]))
        self.assertEqual(response.status_code, 404)
