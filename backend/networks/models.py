from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Network(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="networks",
    )
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    site = models.CharField(max_length=160, blank=True)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Device(models.Model):
    class DeviceType(models.TextChoices):
        ROUTER = "router", "Routeur"
        SWITCH = "switch", "Commutateur"
        SERVER = "server", "Serveur"
        COMPUTER = "computer", "Ordinateur"
        OTHER = "other", "Autre"

    network = models.ForeignKey(Network, on_delete=models.CASCADE, related_name="devices")
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=253)
    device_type = models.CharField(
        max_length=20,
        choices=DeviceType.choices,
        default=DeviceType.OTHER,
    )
    manufacturer = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=160, blank=True)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["network", "address"], name="unique_device_address_per_network")
        ]

    def __str__(self):
        return f"{self.name} ({self.address})"


class Measurement(models.Model):
    class Source(models.TextChoices):
        SIMULATION = "simulation", "Simulation"
        MANUAL = "manual", "Contrôle manuel"

    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="measurements")
    collected_at = models.DateTimeField(auto_now_add=True, db_index=True)
    available = models.BooleanField()
    latency_ms = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0)])
    source = models.CharField(max_length=20, choices=Source.choices)
    is_simulated = models.BooleanField(default=False)
    failure_reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-collected_at"]


class Alert(models.Model):
    class Priority(models.TextChoices):
        INFO = "info", "Information"
        LOW = "low", "Faible"
        MEDIUM = "medium", "Moyenne"
        HIGH = "high", "Élevée"
        CRITICAL = "critical", "Critique"

    class Status(models.TextChoices):
        NEW = "new", "Nouvelle"
        ACKNOWLEDGED = "acknowledged", "Acquittée"
        IN_PROGRESS = "in_progress", "En cours"
        RESOLVED = "resolved", "Résolue"
        CLOSED = "closed", "Clôturée"

    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="alerts")
    measurement = models.ForeignKey(
        Measurement,
        on_delete=models.SET_NULL,
        related_name="alerts",
        null=True,
        blank=True,
    )
    priority = models.CharField(max_length=10, choices=Priority.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    message = models.CharField(max_length=255)
    explanation = models.TextField()
    recommendation = models.TextField()
    is_simulated = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class Diagnosis(models.Model):
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name="diagnoses")
    method = models.CharField(max_length=80, default="rules-v1")
    result = models.CharField(max_length=80)
    explanation = models.TextField()
    recommendation = models.TextField()
    score = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
