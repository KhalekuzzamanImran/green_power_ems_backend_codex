from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.clients.views import ClientFrontendBootstrapView, ClientTypeViewSet, ClientViewSet

router = DefaultRouter()
router.register("client-types", ClientTypeViewSet, basename="client-type")
router.register("clients", ClientViewSet, basename="client")

urlpatterns = router.urls
urlpatterns += [
    path("client-frontend/bootstrap/", ClientFrontendBootstrapView.as_view(), name="client-frontend-bootstrap"),
]
