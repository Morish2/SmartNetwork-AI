from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .diagnostics import record_simulation
from .forms import DeviceForm, NetworkForm
from .models import Alert, Device, Measurement, Network


@login_required
def dashboard(request):
    networks = (
        Network.objects.filter(owner=request.user, is_archived=False)
        .annotate(device_count=Count("devices"))
        .prefetch_related("devices")
    )
    alerts = Alert.objects.filter(
        device__network__owner=request.user,
    ).exclude(status__in=[Alert.Status.RESOLVED, Alert.Status.CLOSED])[:8]
    recent_measurements = Measurement.objects.filter(
        device__network__owner=request.user,
    ).select_related("device", "device__network")[:8]
    return render(
        request,
        "dashboard.html",
        {
            "networks": networks,
            "alerts": alerts,
            "recent_measurements": recent_measurements,
            "network_form": NetworkForm(),
        },
    )


@login_required
@require_POST
def create_network(request):
    form = NetworkForm(request.POST)
    if form.is_valid():
        network = form.save(commit=False)
        network.owner = request.user
        network.save()
        messages.success(request, "Le réseau a été créé.")
    else:
        messages.error(request, "Impossible de créer le réseau. Vérifiez les champs saisis.")
    return redirect("dashboard")


@login_required
def network_detail(request, network_id):
    network = get_object_or_404(Network, pk=network_id, owner=request.user)
    form = DeviceForm(request.POST or None, network=network)
    if request.method == "POST":
        if form.is_valid():
            device = form.save(commit=False)
            device.network = network
            device.save()
            messages.success(request, "L'équipement a été ajouté.")
            return redirect("network-detail", network_id=network.id)
        messages.error(request, "Impossible d'ajouter l'équipement. Vérifiez les champs saisis.")
    devices = network.devices.filter(is_archived=False).prefetch_related("measurements", "alerts")
    return render(request, "network_detail.html", {"network": network, "devices": devices, "device_form": form})


@login_required
@require_POST
def simulate(request, device_id):
    device = get_object_or_404(
        Device,
        pk=device_id,
        network__owner=request.user,
        network__is_archived=False,
        is_archived=False,
    )
    try:
        measurement, alert = record_simulation(device, request.POST.get("scenario", ""))
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("network-detail", network_id=device.network_id)
    message = "Mesure simulée enregistrée."
    if alert:
        message += " Une anomalie potentielle et une alerte ont été créées."
    messages.info(request, message)
    return redirect("network-detail", network_id=device.network_id)


@login_required
@require_POST
def close_alert(request, alert_id):
    alert = get_object_or_404(Alert, pk=alert_id, device__network__owner=request.user)
    alert.status = Alert.Status.CLOSED
    alert.save(update_fields=["status"])
    messages.success(request, "L'alerte a été clôturée.")
    referer = request.META.get("HTTP_REFERER")
    if referer and url_has_allowed_host_and_scheme(
        referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(referer)
    return redirect(reverse("dashboard"))
