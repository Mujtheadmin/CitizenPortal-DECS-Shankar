from django.urls import path
from . import views

urlpatterns = [
    # Auth Endpoints
    path('auth/signup/', views.SignupView.as_view(), name='auth-signup'),
    path('auth/login/', views.LoginView.as_view(), name='auth-login'),
    path('auth/logout/', views.LogoutView.as_view(), name='auth-logout'),

    # Kubernetes Health readinessProbe Target
    path('health/', views.HealthView.as_view(), name='health'),

    # HPA Load Simulation Target
    path('compute/', views.ComputeView.as_view(), name='compute'),
]
