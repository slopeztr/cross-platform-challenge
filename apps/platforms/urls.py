from django.urls import path

from apps.platforms import views

urlpatterns = [
    path('', views.PlatformListCreateView.as_view(), name='platform-list-create'),
    path('<int:platform_id>/', views.PlatformDetailView.as_view(), name='platform-detail'),
]
