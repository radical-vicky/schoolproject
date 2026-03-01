from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from payments.views import admin_revenue_dashboard

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),
    # Use the full path with '' prefix
    path('accounts/', include('accounts.urls')),
    path('', TemplateView.as_view(template_name='home.html'), name='home'),
    path('signals/', include('signals.urls')),
    path('trading/', include('trading.urls')),
    path('social/', include('social.urls')),
    path('payments/', include('payments.urls')),
    path('api/', include('api.urls')),
    path('admin/revenue/', admin_revenue_dashboard, name='admin_revenue'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)