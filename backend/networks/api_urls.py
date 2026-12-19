from django.urls import path
from rest_framework.generics import ListAPIView, RetrieveAPIView

from .models import Network
from .serializers import NetworkSerializer


class NetworkListView(ListAPIView):
    serializer_class = NetworkSerializer

    def get_queryset(self):
        return Network.objects.filter(owner=self.request.user, is_archived=False).prefetch_related(
            "devices", "devices__measurements", "devices__alerts"
        )


class NetworkDetailView(RetrieveAPIView):
    serializer_class = NetworkSerializer

    def get_queryset(self):
        return Network.objects.filter(owner=self.request.user, is_archived=False).prefetch_related(
            "devices", "devices__measurements", "devices__alerts"
        )


urlpatterns = [
    path("networks/", NetworkListView.as_view(), name="api-networks"),
    path("networks/<int:pk>/", NetworkDetailView.as_view(), name="api-network-detail"),
]
