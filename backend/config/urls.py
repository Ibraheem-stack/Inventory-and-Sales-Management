
"""
URL configuration for config project.
"""

from django.contrib import admin
from django.urls import include, path
from django.http import JsonResponse
from sales.views import DashboardView, ReportsView


def health_check(request):
    return JsonResponse({
        'status': 'healthy',
        'application': 'Inventory and Sales Management'
    })


urlpatterns = [
    path('health/', health_check),
    path('admin/', admin.site.urls),
    path('api/accounts/', include('accounts.urls')),
    path('api/inventory/', include('inventory.urls')),
    path('api/customers/', include('customers.urls')),
    path('api/sales/', include('sales.urls')),
    path('api/dashboard/', DashboardView.as_view()),
    path('api/reports/', ReportsView.as_view()),
]
