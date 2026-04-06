from django.urls import path
from . import views

urlpatterns = [
    path('callback/momo/', views.momo_callback, name='momo_callback'),
    path('status/<uuid:reference_id>/', views.check_payment_status, name='check_status'),
]
