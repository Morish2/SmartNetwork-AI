from django.contrib import admin

from .models import Alert, Device, Diagnosis, Measurement, Network

admin.site.register(Network)
admin.site.register(Device)
admin.site.register(Measurement)
admin.site.register(Alert)
admin.site.register(Diagnosis)
