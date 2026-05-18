from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from adminpanel.views import (
    home, user_login, user_register, order_page,
    products_page, product_details, payment_page,
    contact_us, about_us, customer_dashboard, agency_dashboard,
    logout_view, chatbot_api,
)

urlpatterns = [
    # Home
    path('', home, name='home'),
    path('login/', user_login, name='user_login'),
    path('logout/', logout_view, name='user_logout'),
    path('register/', user_register, name='user_register'),
    path('order/', order_page, name='order_page'),
    
    # New Pages
    path('products/', products_page, name='products'),
    path('products/<int:product_id>/', product_details, name='product_details'),
    path('payment/<int:product_id>/', payment_page, name='payment_page'),
    path('contact/', contact_us, name='contact_us'),
    path('api/chat/', chatbot_api, name='chatbot_api'),
    path('about/', about_us, name='about_us'),
    path('dashboard/', customer_dashboard, name='customer_dashboard'),
    path('agency-dashboard/', agency_dashboard, name='agency_dashboard'),
    
    # Admin
    path('admin/', admin.site.urls),
    
    # Admin Panel
    path('adminpanel/', include('adminpanel.urls')),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)