from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'admin_panel'

urlpatterns = [
    # ✅ LOGIN
    path('login/', auth_views.LoginView.as_view(
        template_name='adminpanel/login.html'
    ), name='login'),

    # ✅ LOGOUT (custom view)
    path('logout/', views.logout_view, name='logout'),

    # ✅ DASHBOARD
    path('', views.dashboard, name='dashboard'),

    # User Management
    path('users/', views.all_users, name='all_users'),
    path('users/add/', views.add_user, name='add_user'),
    path('users/edit/<int:user_id>/', views.edit_user, name='edit_user'),
    path('users/delete/<int:user_id>/', views.delete_user, name='delete_user'),
    path('users/toggle/<int:user_id>/', views.toggle_user_status, name='toggle_user_status'),
    
    # Customer Management
    path('customers/', views.all_customers, name='all_customers'),
    path('customers/add/', views.add_customer, name='add_customer'),
    path('customers/edit/<int:customer_id>/', views.edit_customer, name='edit_customer'),
    path('customers/delete/<int:customer_id>/', views.delete_customer, name='delete_customer'),
    path('customers/toggle/<int:customer_id>/', views.toggle_customer_status, name='toggle_customer_status'),
    
    # Agency Management
    path('agencies/', views.all_agencies, name='all_agencies'),
    path('agencies/add/', views.add_agency, name='add_agency'),
    path('agencies/edit/<int:agency_id>/', views.edit_agency, name='edit_agency'),
    path('agencies/details/<int:agency_id>/', views.agency_details, name='agency_details'),
    path('agencies/delete/<int:agency_id>/', views.delete_agency, name='delete_agency'),
    path('agencies/service-areas/<int:agency_id>/', views.service_area_management, name='service_area_management'),
    path('agencies/service-areas/delete/<int:area_id>/', views.delete_service_area, name='delete_service_area'),
    
    # Delivery Person Management
    path('delivery-persons/', views.all_delivery_persons, name='all_delivery_persons'),
    path('delivery-persons/add/', views.add_delivery_person, name='add_delivery_person'),
    path('delivery-persons/edit/<int:delivery_id>/', views.edit_delivery_person, name='edit_delivery_person'),
    path('delivery-persons/delete/<int:delivery_id>/', views.delete_delivery_person, name='delete_delivery_person'),
    
    # Delivery Management
    path('deliveries/daily/', views.daily_deliveries, name='daily_deliveries'),
    path('deliveries/add/', views.add_delivery_record, name='add_delivery_record'),
    path('deliveries/history/', views.delivery_history, name='delivery_history'),
    path('deliveries/pending/', views.pending_deliveries, name='pending_deliveries'),
    path('deliveries/update/<int:delivery_id>/', views.update_delivery_status, name='update_delivery_status'),
    
    # Payment Management
    path('payments/', views.all_payments, name='all_payments'),
    path('payments/history/', views.payment_history, name='payment_history'),
    path('payments/pending/', views.pending_payments, name='pending_payments'),
    path('payments/completed/', views.completed_payments, name='completed_payments'),
    path('payments/update/<int:payment_id>/', views.update_payment_status, name='update_payment_status'),
    
    # Reports
    path('reports/daily-monthly/', views.daily_monthly_report, name='daily_monthly_report'),
    path('reports/agency-performance/', views.agency_performance, name='agency_performance'),
    path('reports/customer-usage/', views.customer_usage_report, name='customer_usage_report'),
    path('reports/revenue/', views.revenue_report, name='revenue_report'),
    
    # System Settings
    path('settings/bottle-price/', views.bottle_price_settings, name='bottle_price_settings'),
    path('settings/bottle-price/add/', views.add_bottle_price, name='add_bottle_price'),
    
    # Admin Profile
    path('profile/', views.view_profile, name='view_profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/change-password/', views.change_password, name='change_password'),
]