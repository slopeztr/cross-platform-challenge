from django.urls import path

from apps.devices import views

urlpatterns = [
    path('', views.DeviceListCreateView.as_view(), name='device-list-create'),
    path('<int:device_id>/', views.DeviceDetailView.as_view(), name='device-detail'),
]
