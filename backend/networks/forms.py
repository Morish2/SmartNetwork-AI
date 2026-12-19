from django import forms

from .models import Device, Network


class NetworkForm(forms.ModelForm):
    class Meta:
        model = Network
        fields = ["name", "description", "site"]


class DeviceForm(forms.ModelForm):
    class Meta:
        model = Device
        fields = ["name", "address", "device_type", "manufacturer", "location"]

    def __init__(self, *args, **kwargs):
        self.network = kwargs.pop("network")
        super().__init__(*args, **kwargs)

    def clean_address(self):
        address = self.cleaned_data["address"].strip().lower()
        if Device.objects.filter(network=self.network, address__iexact=address).exists():
            raise forms.ValidationError("Cette adresse existe déjà dans ce réseau.")
        return address
