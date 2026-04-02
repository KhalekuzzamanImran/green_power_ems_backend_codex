from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.devices.views import DeviceViewSet, TopicDataStreamView, TopicDataViewSet, TopicViewSet

router = DefaultRouter()
router.register("devices", DeviceViewSet, basename="device")
router.register("topics", TopicViewSet, basename="topic")
router.register("topic-data", TopicDataViewSet, basename="topic-data")

urlpatterns = [
    path("realtime/topic-data/stream/", TopicDataStreamView.as_view(), name="topic-data-stream"),
]

urlpatterns += router.urls
