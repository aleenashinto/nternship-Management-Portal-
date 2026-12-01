from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('portal.urls')),
]

# Rule 10: Private files (certificates, submissions, project instructions, datasets) are NEVER served publicly;
# they are served exclusively via authenticated, RBAC-checked API endpoints.
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    # Only public branding logos may be served from /media/branding/ in local dev
    urlpatterns += static('/media/branding/', document_root=settings.MEDIA_ROOT / 'branding')
