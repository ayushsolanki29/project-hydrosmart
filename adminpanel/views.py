import json

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from datetime import datetime, timedelta
from decimal import Decimal

from .gemini_service import chat_with_gemini

from .models import ( User, AdminProfile, AgencyProfile, CustomerProfile, DeliveryPersonProfile, DeliveryRecord, Payment, BottlePrice, ServiceArea, Complaint, Notification )

def is_admin(user):
    return user.is_authenticated and user.user_type == 'admin'


# ==================== HOME PAGE ====================

@require_http_methods(["GET"])
def home(request):
    """Public landing page with quick access to login/dashboard."""
    if request.user.is_authenticated:
        if getattr(request.user, 'user_type', '') == 'admin':
            return redirect('admin_panel:dashboard')
    bottle_prices = BottlePrice.objects.filter(is_active=True).order_by('bottle_size')
    stats = {
        'customers': max(CustomerProfile.objects.count(), 1),
        'agencies': max(AgencyProfile.objects.filter(is_active=True).count(), 1),
        'deliveries': max(DeliveryRecord.objects.count(), 1),
        'products': max(bottle_prices.count(), 1),
    }
    return render(request, 'adminpanel/home.html', {
        'bottle_prices': bottle_prices,
        'stats': stats,
    })


@require_http_methods(["GET", "POST"])
def user_login(request):
    """Public customer login."""
    if request.user.is_authenticated:
        if request.user.user_type == 'admin':
            return redirect('admin_panel:dashboard')
        return redirect('home')

    if request.method == "POST":
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)

        if not user:
            messages.error(request, "Invalid username or password.")
            return render(request, 'adminpanel/user_login.html')

        if not user.is_active:
            messages.error(request, "Your account is inactive. Please contact support.")
            return render(request, 'adminpanel/user_login.html')

        login(request, user)
        if user.user_type == 'admin':
            return redirect('admin_panel:dashboard')
        messages.success(request, "Welcome back to HydroSmart.")
        return redirect('home')

    return render(request, 'adminpanel/user_login.html')


@require_http_methods(["GET", "POST"])
def user_register(request):
    """Public customer registration."""
    if request.user.is_authenticated:
        if request.user.user_type == 'admin':
            return redirect('admin_panel:dashboard')
        return redirect('home')

    if request.method == "POST":
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()

        if not all([username, email, phone, first_name, password, confirm_password, address, city, state, pincode]):
            messages.error(request, "Please fill all required fields.")
            return render(request, 'adminpanel/user_register.html')

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'adminpanel/user_register.html')

        if len(password) < 8:
            messages.error(request, "Password must be at least 8 characters.")
            return render(request, 'adminpanel/user_register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, 'adminpanel/user_register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return render(request, 'adminpanel/user_register.html')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            user_type='customer',
            phone=phone,
            first_name=first_name,
            last_name=last_name,
        )

        CustomerProfile.objects.create(
            user=user,
            customer_type='regular',
            address=address,
            city=city,
            state=state,
            pincode=pincode,
            daily_requirement=2,
        )

        login(request, user)
        messages.success(request, "Your account was created successfully.")
        return redirect('customer_dashboard')

    return render(request, 'adminpanel/user_register.html')


@require_http_methods(["GET"])
def order_page(request):
    """Public order information page."""
    bottle_prices = BottlePrice.objects.filter(is_active=True).order_by('bottle_size')
    return render(request, 'adminpanel/order_page.html', {'bottle_prices': bottle_prices})

@require_http_methods(["GET"])
def products_page(request):
    """Public products page."""
    bottle_prices = BottlePrice.objects.filter(is_active=True).order_by('bottle_size')
    return render(request, 'adminpanel/products.html', {'bottle_prices': bottle_prices})

@require_http_methods(["GET"])
def product_details(request, product_id):
    """Public product details page."""
    bottle_price = get_object_or_404(BottlePrice, id=product_id, is_active=True)
    return render(request, 'adminpanel/product_details.html', {'bottle': bottle_price})

@login_required
@require_http_methods(["GET", "POST"])
def payment_page(request, product_id):
    """Payment page."""
    bottle = get_object_or_404(BottlePrice, id=product_id, is_active=True)
    
    if request.method == "POST":
        customer = getattr(request.user, 'customer_profile', None)
        if not customer:
            messages.error(request, "Only registered customers can place an order.")
            return redirect('products')
            
        agency = AgencyProfile.objects.filter(is_active=True).first()
        
        delivery = DeliveryRecord.objects.create(
            customer=customer,
            agency=agency,
            delivery_date=timezone.now().date() + timedelta(days=1),
            bottle_quantity=1,
            bottle_size=bottle.bottle_size,
            price_per_bottle=bottle.price,
            amount=bottle.price,
            delivery_address=customer.get_full_address(),
            status='pending',
            payment_status='paid'
        )
        
        Payment.objects.create(
            customer=customer,
            agency=agency,
            delivery=delivery,
            amount=bottle.price,
            payment_mode='card',
            status='completed'
        )
        
        messages.success(request, "Payment successful! Your order has been placed.")
        return redirect('customer_dashboard')
        
    return render(request, 'adminpanel/payment_page.html', {'bottle': bottle})

@require_http_methods(["GET", "POST"])
def contact_us(request):
    """Contact Us page."""
    if request.method == "POST":
        messages.success(request, "Your message has been sent successfully!")
        return redirect('contact_us')
    return render(request, 'adminpanel/contact_us.html')

@require_http_methods(["GET"])
def about_us(request):
    """About Us page."""
    return render(request, 'adminpanel/about_us.html')

@login_required
def customer_dashboard(request):
    """Customer Dashboard page."""
    if getattr(request.user, 'user_type', '') != 'customer':
        return redirect('home')
    customer = getattr(request.user, 'customer_profile', None)
    deliveries = DeliveryRecord.objects.filter(customer=customer).order_by('-created_at')[:5] if customer else []
    return render(request, 'adminpanel/customer_dashboard.html', {'deliveries': deliveries, 'customer': customer})

@login_required
def agency_dashboard(request):
    """Agency Dashboard page."""
    if getattr(request.user, 'user_type', '') != 'agency':
        return redirect('home')
    agency = getattr(request.user, 'agency_profile', None)
    deliveries = DeliveryRecord.objects.filter(agency=agency).order_by('-created_at')[:5] if agency else []
    return render(request, 'adminpanel/agency_dashboard.html', {'deliveries': deliveries, 'agency': agency})


# ==================== DASHBOARD ====================

@login_required
@user_passes_test(is_admin)
def dashboard(request):
    # Statistics
    total_customers = CustomerProfile.objects.count()
    total_agencies = AgencyProfile.objects.filter(is_active=True).count()
    total_delivery_persons = DeliveryPersonProfile.objects.count()
    total_deliveries = DeliveryRecord.objects.count()
    pending_deliveries = DeliveryRecord.objects.filter(status='pending').count()
    today_deliveries = DeliveryRecord.objects.filter(delivery_date=timezone.now().date()).count()
    total_revenue = Payment.objects.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
    pending_payments = Payment.objects.filter(status='pending').aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Recent deliveries
    recent_deliveries = DeliveryRecord.objects.order_by('-created_at')[:10]
    
    # Chart data - Last 7 days
    chart_labels = []
    delivery_data = []
    revenue_data = []
    
    for i in range(6, -1, -1):
        date = timezone.now().date() - timedelta(days=i)
        chart_labels.append(date.strftime('%d %b'))
        
        deliveries = DeliveryRecord.objects.filter(created_at__date=date).count()
        delivery_data.append(deliveries)
        
        revenue = Payment.objects.filter(
            created_at__date=date, 
            status='completed'
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        revenue_data.append(float(revenue))
    
    # Top agencies
    top_agencies = AgencyProfile.objects.annotate(
        delivery_count=Count('delivery_records')
    ).order_by('-delivery_count')[:5]
    
    context = {
        'total_customers': total_customers,
        'total_agencies': total_agencies,
        'total_delivery_persons': total_delivery_persons,
        'total_deliveries': total_deliveries,
        'pending_deliveries': pending_deliveries,
        'today_deliveries': today_deliveries,
        'total_revenue': total_revenue,
        'pending_payments': pending_payments,
        'recent_deliveries': recent_deliveries,
        'chart_labels': chart_labels,
        'delivery_data': delivery_data,
        'revenue_data': revenue_data,
        'top_agencies': top_agencies,
    }
    return render(request, 'adminpanel/dashboard.html', context)


# ==================== USER MANAGEMENT ====================

@login_required
@user_passes_test(is_admin)
def all_users(request):
    users = User.objects.all().order_by('-date_joined')
    
    search = request.GET.get('search', '')
    user_type = request.GET.get('user_type', '')
    
    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )
    
    if user_type:
        users = users.filter(user_type=user_type)
    
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {'page_obj': page_obj}
    return render(request, 'adminpanel/all_users.html', context)


@login_required
@user_passes_test(is_admin)
def add_user(request):
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        user_type = request.POST.get('user_type')
        phone = request.POST.get('phone')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect('admin_panel:add_user')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return redirect('admin_panel:add_user')
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            user_type=user_type,
            phone=phone,
            first_name=first_name,
            last_name=last_name
        )
        
        # Create profile based on user type
        if user_type == 'admin':
            AdminProfile.objects.create(user=user)
        elif user_type == 'agency':
            AgencyProfile.objects.create(
                user=user,
                agency_name=request.POST.get('agency_name', ''),
                license_number=request.POST.get('license_number', ''),
                address=request.POST.get('address', ''),
                city=request.POST.get('city', ''),
                state=request.POST.get('state', ''),
                pincode=request.POST.get('pincode', ''),
                phone=phone,
                email=email,
                established_year=request.POST.get('established_year', 2024)
            )
        elif user_type == 'customer':
            CustomerProfile.objects.create(
                user=user,
                address=request.POST.get('address', ''),
                city=request.POST.get('city', ''),
                state=request.POST.get('state', ''),
                pincode=request.POST.get('pincode', '')
            )
        elif user_type == 'delivery':
            DeliveryPersonProfile.objects.create(
                user=user,
                agency_id=request.POST.get('agency'),
                phone=phone,
                address=request.POST.get('address', ''),
                vehicle_number=request.POST.get('vehicle_number', ''),
                vehicle_type=request.POST.get('vehicle_type', 'bike')
            )
        
        messages.success(request, f"User {username} created successfully!")
        return redirect('admin_panel:all_users')
    
    agencies = AgencyProfile.objects.filter(is_active=True)
    context = {'agencies': agencies}
    return render(request, 'adminpanel/add_user.html', context)


@login_required
@user_passes_test(is_admin)
def edit_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.method == "POST":
        user.username = request.POST.get('username')
        user.email = request.POST.get('email')
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.phone = request.POST.get('phone')
        user.user_type = request.POST.get('user_type')
        
        if request.POST.get('password'):
            user.set_password(request.POST.get('password'))
        
        user.save()
        messages.success(request, "User updated successfully!")
        return redirect('admin_panel:all_users')
    
    context = {'user': user}
    return render(request, 'adminpanel/edit_user.html', context)


@login_required
@user_passes_test(is_admin)
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    username = user.username
    user.delete()
    messages.success(request, f"User {username} deleted successfully!")
    return redirect('admin_panel:all_users')


@login_required
@user_passes_test(is_admin)
def toggle_user_status(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = not user.is_active
    user.save()
    status = "activated" if user.is_active else "deactivated"
    messages.success(request, f"User {status} successfully!")
    return redirect('admin_panel:all_users')


# ==================== CUSTOMER MANAGEMENT ====================

@login_required
@user_passes_test(is_admin)
def all_customers(request):
    customers = CustomerProfile.objects.all().order_by('-created_at')
    
    search = request.POST.get('search', '')
    status_filter = request.GET.get('status', '')
    customer_type = request.GET.get('type', '')
    
    if search:
        customers = customers.filter(
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(user__email__icontains=search) |
            Q(phone__icontains=search)
        )
    
    if status_filter == 'active':
        customers = customers.filter(is_active=True)
    elif status_filter == 'inactive':
        customers = customers.filter(is_active=False)
    
    if customer_type:
        customers = customers.filter(customer_type=customer_type)
    
    paginator = Paginator(customers, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {'page_obj': page_obj}
    return render(request, 'adminpanel/all_customers.html', context)


@login_required
@user_passes_test(is_admin)
def add_customer(request):
    if request.method == "POST":
        # Create user
        user = User.objects.create_user(
            username=request.POST.get('username'),
            email=request.POST.get('email'),
            password=request.POST.get('password'),
            user_type='customer',
            phone=request.POST.get('phone'),
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name')
        )
        
        # Create customer profile
        CustomerProfile.objects.create(
            user=user,
            customer_type=request.POST.get('customer_type'),
            address=request.POST.get('address'),
            city=request.POST.get('city'),
            state=request.POST.get('state'),
            pincode=request.POST.get('pincode'),
            landmark=request.POST.get('landmark'),
            alternative_phone=request.POST.get('alternative_phone'),
            daily_requirement=request.POST.get('daily_requirement', 2)
        )
        
        messages.success(request, "Customer added successfully!")
        return redirect('admin_panel:all_customers')
    
    return render(request, 'adminpanel/add_customer.html')


@login_required
@user_passes_test(is_admin)
def edit_customer(request, customer_id):
    customer = get_object_or_404(CustomerProfile, id=customer_id)
    
    if request.method == "POST":
        customer.user.first_name = request.POST.get('first_name')
        customer.user.last_name = request.POST.get('last_name')
        customer.user.email = request.POST.get('email')
        customer.user.phone = request.POST.get('phone')
        customer.user.save()
        
        customer.customer_type = request.POST.get('customer_type')
        customer.address = request.POST.get('address')
        customer.city = request.POST.get('city')
        customer.state = request.POST.get('state')
        customer.pincode = request.POST.get('pincode')
        customer.landmark = request.POST.get('landmark')
        customer.alternative_phone = request.POST.get('alternative_phone')
        customer.daily_requirement = request.POST.get('daily_requirement', 2)
        customer.is_active = request.POST.get('is_active') == 'on'
        customer.save()
        
        messages.success(request, "Customer updated successfully!")
        return redirect('admin_panel:all_customers')
    
    context = {'customer': customer}
    return render(request, 'adminpanel/edit_customer.html', context)


@login_required
@user_passes_test(is_admin)
def delete_customer(request, customer_id):
    customer = get_object_or_404(CustomerProfile, id=customer_id)
    user = customer.user
    customer.delete()
    user.delete()
    messages.success(request, "Customer deleted successfully!")
    return redirect('admin_panel:all_customers')


@login_required
@user_passes_test(is_admin)
def toggle_customer_status(request, customer_id):
    customer = get_object_or_404(CustomerProfile, id=customer_id)
    customer.is_active = not customer.is_active
    customer.user.is_active = customer.is_active
    customer.user.save()
    customer.save()
    status = "activated" if customer.is_active else "deactivated"
    messages.success(request, f"Customer {status} successfully!")
    return redirect('admin_panel:all_customers')


# ==================== AGENCY MANAGEMENT ====================

@login_required
@user_passes_test(is_admin)
def all_agencies(request):
    agencies = AgencyProfile.objects.all().order_by('-created_at')
    
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    if search:
        agencies = agencies.filter(
            Q(agency_name__icontains=search) |
            Q(email__icontains=search) |
            Q(license_number__icontains=search)
        )
    
    if status_filter:
        agencies = agencies.filter(is_active=(status_filter == 'active'))
    
    paginator = Paginator(agencies, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {'page_obj': page_obj}
    return render(request, 'adminpanel/all_agencies.html', context)


@login_required
@user_passes_test(is_admin)
def add_agency(request):
    if request.method == "POST":
        # Create user for agency
        user = User.objects.create_user(
            username=request.POST.get('username'),
            email=request.POST.get('email'),
            password=request.POST.get('password'),
            user_type='agency',
            phone=request.POST.get('phone'),
            first_name=request.POST.get('owner_name')
        )
        
        # Create agency profile
        AgencyProfile.objects.create(
            user=user,
            agency_name=request.POST.get('agency_name'),
            license_number=request.POST.get('license_number'),
            gst_number=request.POST.get('gst_number'),
            address=request.POST.get('address'),
            city=request.POST.get('city'),
            state=request.POST.get('state'),
            pincode=request.POST.get('pincode'),
            phone=request.POST.get('phone'),
            email=request.POST.get('email'),
            established_year=request.POST.get('established_year', 2024)
        )
        
        messages.success(request, "Agency added successfully!")
        return redirect('admin_panel:all_agencies')
    
    return render(request, 'adminpanel/add_agency.html')


@login_required
@user_passes_test(is_admin)
def edit_agency(request, agency_id):
    agency = get_object_or_404(AgencyProfile, id=agency_id)
    
    if request.method == "POST":
        agency.agency_name = request.POST.get('agency_name')
        agency.license_number = request.POST.get('license_number')
        agency.gst_number = request.POST.get('gst_number')
        agency.address = request.POST.get('address')
        agency.city = request.POST.get('city')
        agency.state = request.POST.get('state')
        agency.pincode = request.POST.get('pincode')
        agency.phone = request.POST.get('phone')
        agency.email = request.POST.get('email')
        agency.established_year = request.POST.get('established_year')
        agency.is_active = request.POST.get('is_active') == 'on'
        agency.save()
        
        # Update user
        agency.user.phone = request.POST.get('phone')
        agency.user.email = request.POST.get('email')
        agency.user.save()
        
        messages.success(request, "Agency updated successfully!")
        return redirect('admin_panel:all_agencies')
    
    context = {'agency': agency}
    return render(request, 'adminpanel/edit_agency.html', context)


@login_required
@user_passes_test(is_admin)
def agency_details(request, agency_id):
    agency = get_object_or_404(AgencyProfile, id=agency_id)
    service_areas = ServiceArea.objects.filter(agency=agency)
    delivery_persons = DeliveryPersonProfile.objects.filter(agency=agency)
    recent_deliveries = DeliveryRecord.objects.filter(agency=agency).order_by('-created_at')[:10]
    total_revenue = Payment.objects.filter(agency=agency, status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
    
    context = {
        'agency': agency,
        'service_areas': service_areas,
        'delivery_persons': delivery_persons,
        'recent_deliveries': recent_deliveries,
        'total_revenue': total_revenue,
    }
    return render(request, 'adminpanel/agency_details.html', context)


@login_required
@user_passes_test(is_admin)
def delete_agency(request, agency_id):
    agency = get_object_or_404(AgencyProfile, id=agency_id)
    agency_name = agency.agency_name
    user = agency.user
    agency.delete()
    user.delete()
    messages.success(request, f"Agency {agency_name} deleted successfully!")
    return redirect('admin_panel:all_agencies')


@login_required
@user_passes_test(is_admin)
def service_area_management(request, agency_id):
    agency = get_object_or_404(AgencyProfile, id=agency_id)
    service_areas = ServiceArea.objects.filter(agency=agency)
    
    if request.method == "POST":
        area_name = request.POST.get('area_name')
        pincode = request.POST.get('pincode')
        delivery_charge = request.POST.get('delivery_charge')
        
        ServiceArea.objects.create(
            agency=agency,
            area_name=area_name,
            pincode=pincode,
            delivery_charge=delivery_charge
        )
        messages.success(request, "Service area added successfully!")
        return redirect('admin_panel:service_area_management', agency_id=agency_id)
    
    context = {
        'agency': agency,
        'service_areas': service_areas,
    }
    return render(request, 'adminpanel/service_area_management.html', context)


@login_required
@user_passes_test(is_admin)
def delete_service_area(request, area_id):
    area = get_object_or_404(ServiceArea, id=area_id)
    agency_id = area.agency.id
    area.delete()
    messages.success(request, "Service area deleted successfully!")
    return redirect('admin_panel:service_area_management', agency_id=agency_id)


# ==================== DELIVERY PERSON MANAGEMENT ====================

@login_required
@user_passes_test(is_admin)
def all_delivery_persons(request):
    delivery_persons = DeliveryPersonProfile.objects.all().order_by('-created_at')
    
    search = request.GET.get('search', '')
    agency_filter = request.GET.get('agency', '')
    
    if search:
        delivery_persons = delivery_persons.filter(
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(vehicle_number__icontains=search)
        )
    
    if agency_filter:
        delivery_persons = delivery_persons.filter(agency_id=agency_filter)
    
    paginator = Paginator(delivery_persons, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    agencies = AgencyProfile.objects.filter(is_active=True)
    context = {
        'page_obj': page_obj,
        'agencies': agencies,
    }
    return render(request, 'adminpanel/all_delivery_persons.html', context)


@login_required
@user_passes_test(is_admin)
def add_delivery_person(request):
    if request.method == "POST":
        # Create user
        user = User.objects.create_user(
            username=request.POST.get('username'),
            email=request.POST.get('email'),
            password=request.POST.get('password'),
            user_type='delivery',
            phone=request.POST.get('phone'),
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name')
        )
        
        # Create delivery person profile
        DeliveryPersonProfile.objects.create(
            user=user,
            agency_id=request.POST.get('agency'),
            phone=request.POST.get('phone'),
            address=request.POST.get('address'),
            vehicle_number=request.POST.get('vehicle_number'),
            vehicle_type=request.POST.get('vehicle_type'),
            assigned_area=request.POST.get('assigned_area'),
            assigned_pincodes=request.POST.get('assigned_pincodes')
        )
        
        messages.success(request, "Delivery person added successfully!")
        return redirect('admin_panel:all_delivery_persons')
    
    agencies = AgencyProfile.objects.filter(is_active=True)
    context = {'agencies': agencies}
    return render(request, 'adminpanel/add_delivery_person.html', context)


@login_required
@user_passes_test(is_admin)
def edit_delivery_person(request, delivery_id):
    delivery_person = get_object_or_404(DeliveryPersonProfile, id=delivery_id)
    
    if request.method == "POST":
        delivery_person.user.first_name = request.POST.get('first_name')
        delivery_person.user.last_name = request.POST.get('last_name')
        delivery_person.user.email = request.POST.get('email')
        delivery_person.user.phone = request.POST.get('phone')
        delivery_person.user.save()
        
        delivery_person.agency_id = request.POST.get('agency')
        delivery_person.phone = request.POST.get('phone')
        delivery_person.address = request.POST.get('address')
        delivery_person.vehicle_number = request.POST.get('vehicle_number')
        delivery_person.vehicle_type = request.POST.get('vehicle_type')
        delivery_person.assigned_area = request.POST.get('assigned_area')
        delivery_person.assigned_pincodes = request.POST.get('assigned_pincodes')
        delivery_person.is_available = request.POST.get('is_available') == 'on'
        delivery_person.save()
        
        messages.success(request, "Delivery person updated successfully!")
        return redirect('admin_panel:all_delivery_persons')
    
    agencies = AgencyProfile.objects.filter(is_active=True)
    context = {
        'delivery_person': delivery_person,
        'agencies': agencies,
    }
    return render(request, 'adminpanel/edit_delivery_person.html', context)


@login_required
@user_passes_test(is_admin)
def delete_delivery_person(request, delivery_id):
    delivery_person = get_object_or_404(DeliveryPersonProfile, id=delivery_id)
    user = delivery_person.user
    delivery_person.delete()
    user.delete()
    messages.success(request, "Delivery person deleted successfully!")
    return redirect('admin_panel:all_delivery_persons')


# ==================== DELIVERY MANAGEMENT ====================

@login_required
@user_passes_test(is_admin)
def daily_deliveries(request):
    date = request.GET.get('date', timezone.now().date())
    deliveries = DeliveryRecord.objects.filter(delivery_date=date).order_by('-created_at')
    
    context = {
        'deliveries': deliveries,
        'selected_date': date,
    }
    return render(request, 'adminpanel/daily_deliveries.html', context)


@login_required
@user_passes_test(is_admin)
def add_delivery_record(request):
    if request.method == "POST":
        customer_id = request.POST.get('customer')
        agency_id = request.POST.get('agency')
        delivery_person_id = request.POST.get('delivery_person')
        delivery_date = request.POST.get('delivery_date')
        bottle_quantity = request.POST.get('bottle_quantity')
        amount = request.POST.get('amount')
        delivery_charge = request.POST.get('delivery_charge')
        delivery_address = request.POST.get('delivery_address')
        
        customer = get_object_or_404(CustomerProfile, id=customer_id)
        agency = get_object_or_404(AgencyProfile, id=agency_id)
        
        delivery = DeliveryRecord.objects.create(
            customer=customer,
            agency=agency,
            delivery_person_id=delivery_person_id if delivery_person_id else None,
            delivery_date=delivery_date,
            bottle_quantity=bottle_quantity,
            amount=amount,
            delivery_charge=delivery_charge,
            delivery_address=delivery_address,
            status='pending'
        )
        
        messages.success(request, f"Delivery record #{delivery.delivery_number} created!")
        return redirect('admin_panel:daily_deliveries')
    
    customers = CustomerProfile.objects.filter(is_active=True)
    agencies = AgencyProfile.objects.filter(is_active=True)
    delivery_persons = DeliveryPersonProfile.objects.filter(is_available=True)
    
    context = {
        'customers': customers,
        'agencies': agencies,
        'delivery_persons': delivery_persons,
    }
    return render(request, 'adminpanel/add_delivery_record.html', context)


@login_required
@user_passes_test(is_admin)
def delivery_history(request):
    deliveries = DeliveryRecord.objects.all().order_by('-created_at')
    
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    if search:
        deliveries = deliveries.filter(
            Q(delivery_number__icontains=search) |
            Q(customer__user__first_name__icontains=search) |
            Q(customer__user__last_name__icontains=search)
        )
    
    if status_filter:
        deliveries = deliveries.filter(status=status_filter)
    
    if date_from:
        deliveries = deliveries.filter(delivery_date__gte=date_from)
    
    if date_to:
        deliveries = deliveries.filter(delivery_date__lte=date_to)
    
    paginator = Paginator(deliveries, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {'page_obj': page_obj}
    return render(request, 'adminpanel/delivery_history.html', context)


@login_required
@user_passes_test(is_admin)
def pending_deliveries(request):
    deliveries = DeliveryRecord.objects.filter(status='pending').order_by('delivery_date')
    
    context = {'deliveries': deliveries}
    return render(request, 'adminpanel/pending_deliveries.html', context)


@login_required
@user_passes_test(is_admin)
def update_delivery_status(request, delivery_id):
    delivery = get_object_or_404(DeliveryRecord, id=delivery_id)
    
    if request.method == "POST":
        new_status = request.POST.get('status')
        delivery.status = new_status
        
        if new_status == 'delivered':
            delivery.actual_delivery_time = timezone.now()
        
        delivery.save()
        messages.success(request, f"Delivery status updated to {new_status}")
        return redirect('admin_panel:delivery_history')
    
    context = {'delivery': delivery}
    return render(request, 'adminpanel/update_delivery_status.html', context)


# ==================== PAYMENT MANAGEMENT ====================

@login_required
@user_passes_test(is_admin)
def all_payments(request):
    payments = Payment.objects.all().order_by('-payment_date')
    
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    if search:
        payments = payments.filter(
            Q(payment_number__icontains=search) |
            Q(customer__user__first_name__icontains=search)
        )
    
    if status_filter:
        payments = payments.filter(status=status_filter)
    
    paginator = Paginator(payments, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    total_completed = payments.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
    total_pending = payments.filter(status='pending').aggregate(Sum('amount'))['amount__sum'] or 0
    
    context = {
        'page_obj': page_obj,
        'total_completed': total_completed,
        'total_pending': total_pending,
    }
    return render(request, 'adminpanel/all_payments.html', context)


@login_required
@user_passes_test(is_admin)
def payment_history(request):
    payments = Payment.objects.all().order_by('-payment_date')
    
    context = {'payments': payments}
    return render(request, 'adminpanel/payment_history.html', context)


@login_required
@user_passes_test(is_admin)
def pending_payments(request):
    payments = Payment.objects.filter(status='pending').order_by('-payment_date')
    
    total_pending = payments.aggregate(Sum('amount'))['amount__sum'] or 0
    
    context = {
        'payments': payments,
        'total_pending': total_pending,
    }
    return render(request, 'adminpanel/pending_payments.html', context)


@login_required
@user_passes_test(is_admin)
def completed_payments(request):
    payments = Payment.objects.filter(status='completed').order_by('-payment_date')
    
    total_completed = payments.aggregate(Sum('amount'))['amount__sum'] or 0
    
    context = {
        'payments': payments,
        'total_completed': total_completed,
    }
    return render(request, 'adminpanel/completed_payments.html', context)


@login_required
@user_passes_test(is_admin)
def update_payment_status(request, payment_id):
    payment = get_object_or_404(Payment, id=payment_id)
    
    if request.method == "POST":
        new_status = request.POST.get('status')
        payment.status = new_status
        payment.save()
        
        # Update delivery payment status
        if payment.delivery:
            payment.delivery.payment_status = 'paid' if new_status == 'completed' else 'pending'
            payment.delivery.save()
        
        messages.success(request, f"Payment status updated to {new_status}")
        return redirect('admin_panel:all_payments')
    
    context = {'payment': payment}
    return render(request, 'adminpanel/update_payment_status.html', context)


# ==================== REPORTS ====================

@login_required
@user_passes_test(is_admin)
def daily_monthly_report(request):
    report_type = request.GET.get('type', 'daily')
    date = request.GET.get('date', timezone.now().date())
    
    if report_type == 'daily':
        deliveries = DeliveryRecord.objects.filter(delivery_date=date)
        revenue = Payment.objects.filter(created_at__date=date, status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
    else:
        # Monthly report
        year = request.GET.get('year', timezone.now().year)
        month = request.GET.get('month', timezone.now().month)
        deliveries = DeliveryRecord.objects.filter(
            created_at__year=year,
            created_at__month=month
        )
        revenue = Payment.objects.filter(
            created_at__year=year,
            created_at__month=month,
            status='completed'
        ).aggregate(Sum('amount'))['amount__sum'] or 0
    
    context = {
        'report_type': report_type,
        'deliveries': deliveries,
        'revenue': revenue,
        'date': date,
        'total_deliveries': deliveries.count(),
        'completed_deliveries': deliveries.filter(status='delivered').count(),
        'pending_deliveries': deliveries.filter(status='pending').count(),
    }
    return render(request, 'adminpanel/daily_monthly_report.html', context)


@login_required
@user_passes_test(is_admin)
def agency_performance(request):
    agencies = AgencyProfile.objects.annotate(
        total_deliveries=Count('delivery_records'),
        completed_deliveries=Count('delivery_records', filter=Q(delivery_records__status='delivered')),
        total_revenue=Sum('payments__amount', filter=Q(payments__status='completed'))
    ).order_by('-total_deliveries')
    
    context = {'agencies': agencies}
    return render(request, 'adminpanel/agency_performance.html', context)


@login_required
@user_passes_test(is_admin)
def customer_usage_report(request):
    customers = CustomerProfile.objects.annotate(
        total_deliveries=Count('deliveries'),
        total_spent=Sum('payments__amount', filter=Q(payments__status='completed'))
    ).order_by('-total_deliveries')
    
    search = request.GET.get('search', '')
    if search:
        customers = customers.filter(
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search)
        )
    
    context = {'customers': customers}
    return render(request, 'adminpanel/customer_usage_report.html', context)


@login_required
@user_passes_test(is_admin)
def revenue_report(request):
    # Monthly revenue for last 12 months
    monthly_revenue = []
    for i in range(11, -1, -1):
        month_date = timezone.now() - timedelta(days=30*i)
        revenue = Payment.objects.filter(
            created_at__year=month_date.year,
            created_at__month=month_date.month,
            status='completed'
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        
        monthly_revenue.append({
            'month': month_date.strftime('%b %Y'),
            'revenue': float(revenue)
        })
    
    context = {'monthly_revenue': monthly_revenue}
    return render(request, 'adminpanel/revenue_report.html', context)


# ==================== SYSTEM SETTINGS ====================

@login_required
@user_passes_test(is_admin)
def bottle_price_settings(request):
    bottle_prices = BottlePrice.objects.all()
    
    if request.method == "POST":
        for bottle in bottle_prices:
            new_price = request.POST.get(f'price_{bottle.id}')
            if new_price:
                bottle.price = Decimal(new_price)
                bottle.updated_by = request.user
                bottle.save()
        
        messages.success(request, "Bottle prices updated successfully!")
        return redirect('admin_panel:bottle_price_settings')
    
    context = {'bottle_prices': bottle_prices}
    return render(request, 'adminpanel/bottle_price_settings.html', context)


@login_required
@user_passes_test(is_admin)
def add_bottle_price(request):
    if request.method == "POST":
        BottlePrice.objects.create(
            bottle_size=request.POST.get('bottle_size'),
            price=request.POST.get('price'),
            deposit_amount=request.POST.get('deposit_amount', 0),
            image=request.FILES.get('image'),
            updated_by=request.user
        )
        messages.success(request, "Bottle price added successfully!")
        return redirect('admin_panel:bottle_price_settings')

    return render(request, 'adminpanel/add_bottle_price.html')

# ==================== ADMIN PROFILE ====================

@login_required
@user_passes_test(is_admin)
def view_profile(request):
    admin_profile, created = AdminProfile.objects.get_or_create(user=request.user)
    
    context = {'admin_profile': admin_profile}
    return render(request, 'adminpanel/view_profile.html', context)


@login_required
@user_passes_test(is_admin)
def edit_profile(request):
    admin_profile, created = AdminProfile.objects.get_or_create(user=request.user)
    
    if request.method == "POST":
        request.user.first_name = request.POST.get('first_name')
        request.user.last_name = request.POST.get('last_name')
        request.user.email = request.POST.get('email')
        request.user.phone = request.POST.get('phone')
        request.user.save()
        
        if request.FILES.get('profile_pic'):
            request.user.profile_pic = request.FILES.get('profile_pic')
            request.user.save()
        
        admin_profile.department = request.POST.get('department')
        admin_profile.employee_id = request.POST.get('employee_id')
        admin_profile.save()
        
        messages.success(request, "Profile updated successfully!")
        return redirect('admin_panel:view_profile')
    
    context = {'admin_profile': admin_profile}
    return render(request, 'adminpanel/edit_profile.html', context)


@login_required
@user_passes_test(is_admin)
def change_password(request):
    if request.method == "POST":
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if not request.user.check_password(old_password):
            messages.error(request, "Current password is incorrect")
        elif new_password != confirm_password:
            messages.error(request, "New passwords do not match")
        elif len(new_password) < 8:
            messages.error(request, "Password must be at least 8 characters")
        else:
            request.user.set_password(new_password)
            request.user.save()
            messages.success(request, "Password changed successfully! Please login again.")
            return redirect('admin_panel:login')
    
    return render(request, 'adminpanel/change_password.html')


# ==================== LOGOUT ====================

@login_required
def logout_view(request):
    from django.contrib.auth import logout
    logout(request)
    messages.success(request, "Logged out successfully!")
    return redirect('home')


# ==================== GEMINI CHATBOT API ====================

@require_http_methods(["POST"])
def chatbot_api(request):
    """JSON API for HydroSmart Gemini chatbot."""
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'success': False, 'error': 'Invalid request body.'}, status=400)

    message = payload.get('message', '')
    model_id = payload.get('model')
    history = payload.get('history', [])

    try:
        result = chat_with_gemini(message, model_id=model_id, history=history)
        return JsonResponse({
            'success': True,
            'reply': result['reply'],
            'model': result['model'],
        })
    except ValueError as exc:
        return JsonResponse({'success': False, 'error': str(exc)}, status=400)
    except Exception:
        return JsonResponse({
            'success': False,
            'error': 'AI service is temporarily unavailable. Please try again.',
        }, status=503)