from rest_framework.routers import DefaultRouter
from django.urls import path

from apps.accounts.views import (
    UserViewSet,
    auth_token_obtain_pair,
    auth_token_refresh,
    client_frontend_token_obtain_pair,
    client_me_view,
    me_view,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")

urlpatterns = [
    path("auth/login/", auth_token_obtain_pair, name="token_obtain_pair"),
    path("auth/refresh/", auth_token_refresh, name="token_refresh"),
    path("auth/me/", me_view, name="auth_me"),
    path("client-auth/login/", client_frontend_token_obtain_pair, name="client_token_obtain_pair"),
    path("client-auth/me/", client_me_view, name="client_auth_me"),
]

urlpatterns += router.urls
