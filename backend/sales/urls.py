from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import DashboardView, PaymentReverseView, PaymentView, ReportsView, SaleViewSet

router = DefaultRouter()
router.register(r'', SaleViewSet)
urlpatterns = [
    path('payments/', PaymentView.as_view()),
    path('payments/<int:pk>/reverse/', PaymentReverseView.as_view()),
    path('dashboard/', DashboardView.as_view()),
    path('reports/', ReportsView.as_view()),
] + router.urls
