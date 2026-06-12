from django.urls import path
from . import views

urlpatterns = [
    # ── Auth ──────────────────────────────────────────────
    path('auth/signup/',  views.SignupView.as_view(),  name='auth-signup'),
    path('auth/login/',   views.LoginView.as_view(),   name='auth-login'),
    path('auth/logout/',  views.LogoutView.as_view(),  name='auth-logout'),

    # ── Health (used by Kubernetes readinessProbe) ─────────
    path('health/',       views.HealthView.as_view(),  name='health'),

    # ── CPU load endpoint (HPA demo) ───────────────────────
    path('compute/',      views.ComputeView.as_view(), name='compute'),
]
