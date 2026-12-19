from django.conf import settings
from django.db import transaction

from .models import Alert, Diagnosis, Measurement

LATENCY_THRESHOLD_MS = getattr(settings, "LATENCY_THRESHOLD_MS", 500)


@transaction.atomic
def record_simulation(device, scenario):
    scenarios = {
        "unavailable": {
            "available": False,
            "latency_ms": None,
            "failure_reason": "Indisponibilité simulée",
        },
        "high_latency": {
            "available": True,
            "latency_ms": 850.0,
            "failure_reason": "",
        },
        "recovered": {
            "available": True,
            "latency_ms": 25.0,
            "failure_reason": "",
        },
    }
    if scenario not in scenarios:
        raise ValueError("Scénario de simulation inconnu.")

    measurement = Measurement.objects.create(
        device=device,
        source=Measurement.Source.SIMULATION,
        is_simulated=True,
        **scenarios[scenario],
    )

    if not measurement.available:
        priority = Alert.Priority.HIGH
        message = "Aucune réponse au contrôle simulé"
        explanation = "Le scénario simule une absence de réponse ; cela ne prouve pas une panne réelle."
        recommendation = "Vérifier l'équipement et le chemin réseau dans un environnement autorisé."
    elif measurement.latency_ms is not None and measurement.latency_ms > LATENCY_THRESHOLD_MS:
        priority = Alert.Priority.MEDIUM
        message = "Latence simulée supérieure au seuil"
        explanation = (
            f"La latence simulée de {measurement.latency_ms:.0f} ms dépasse le seuil "
            f"de {LATENCY_THRESHOLD_MS} ms."
        )
        recommendation = "Comparer avec des mesures ultérieures et vérifier le lien réseau."
    else:
        return measurement, None

    alert = Alert.objects.create(
        device=device,
        measurement=measurement,
        priority=priority,
        message=message,
        explanation=explanation,
        recommendation=recommendation,
        is_simulated=True,
    )
    Diagnosis.objects.create(
        alert=alert,
        result="anomaly_potential",
        explanation=explanation,
        recommendation=recommendation,
    )
    return measurement, alert
