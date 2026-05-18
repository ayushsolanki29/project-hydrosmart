from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from decimal import Decimal
import uuid


class User(AbstractUser):
    """Custom User model with additional fields"""
    USER_TYPE_CHOICES = (
        ('admin', 'Admin'),
        ('agency', 'Agency'),
        ('customer', 'Customer'),
        ('delivery', 'Delivery Person'),
    )
    
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='customer')
    phone = models.CharField(max_length=15, unique=False, null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'users'
        ordering = ['-date_joined']
    
    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"

class AdminProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='admin_profile')
    employee_id = models.CharField(max_length=50, unique=True, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    designation = models.CharField(max_length=100, blank=True, null=True)
    joining_date = models.DateField(null=True, blank=True)
    
    class Meta:
        db_table = 'admin_profiles'
    
    def __str__(self):
        return f"Admin: {self.user.username}"


class AgencyProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='agency_profile')
    agency_name = models.CharField(max_length=200)
    license_number = models.CharField(max_length=100, unique=True)
    gst_number = models.CharField(max_length=50, blank=True, null=True)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    established_year = models.IntegerField(default=2024)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    total_deliveries = models.IntegerField(default=0)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    
    class Meta:
        db_table = 'agency_profiles'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.agency_name
    
    def save(self, *args, **kwargs):
        if not self.email and self.user:
            self.email = self.user.email
        if not self.phone and self.user:
            self.phone = self.user.phone
        super().save(*args, **kwargs)


class CustomerProfile(models.Model):
    CUSTOMER_TYPE_CHOICES = (
        ('regular', 'Regular'),
        ('premium', 'Premium'),
        ('corporate', 'Corporate'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    customer_type = models.CharField(max_length=20, choices=CUSTOMER_TYPE_CHOICES, default='regular')
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    landmark = models.CharField(max_length=200, blank=True, null=True)
    alternative_phone = models.CharField(max_length=15, blank=True, null=True)
    daily_requirement = models.IntegerField(default=2, help_text="Number of bottles required daily")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    total_orders = models.IntegerField(default=0)
    total_spent = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    
    class Meta:
        db_table = 'customer_profiles'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.customer_type}"
    
    def get_full_address(self):
        address_parts = [self.address, self.landmark, self.city, self.state, self.pincode]
        return ', '.join([part for part in address_parts if part])


class DeliveryPersonProfile(models.Model):
    VEHICLE_TYPE_CHOICES = (
        ('bike', 'Bike'),
        ('car', 'Car'),
        ('van', 'Van'),
        ('truck', 'Truck'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='delivery_profile')
    agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='delivery_persons', null=True, blank=True)
    phone = models.CharField(max_length=15)
    address = models.TextField(blank=True, null=True)
    vehicle_number = models.CharField(max_length=50, unique=True)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPE_CHOICES, default='bike')
    is_available = models.BooleanField(default=True)
    assigned_area = models.CharField(max_length=200, blank=True, null=True)
    assigned_pincodes = models.TextField(blank=True, null=True, help_text="Comma separated pincodes")
    current_latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    current_longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    total_deliveries = models.IntegerField(default=0)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'delivery_person_profiles'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.vehicle_number}"


class ServiceArea(models.Model):
    agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='service_areas')
    area_name = models.CharField(max_length=200)
    pincode = models.CharField(max_length=10)
    delivery_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    estimated_delivery_time = models.IntegerField(default=30, help_text="Estimated delivery time in minutes")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'service_areas'
        unique_together = ['agency', 'pincode']
    
    def __str__(self):
        return f"{self.area_name} ({self.pincode}) - {self.agency.agency_name}"


class DeliveryRecord(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('assigned', 'Assigned'),
        ('picked_up', 'Picked Up'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('returned', 'Returned'),
    )
    
    PAYMENT_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('partial', 'Partially Paid'),
        ('failed', 'Failed'),
    )
    
    delivery_number = models.CharField(max_length=50, unique=True, editable=False)
    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE, related_name='deliveries')
    agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='delivery_records', null=True, blank=True)
    delivery_person = models.ForeignKey(DeliveryPersonProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='deliveries')
    
    delivery_date = models.DateField()
    scheduled_time = models.TimeField(null=True, blank=True)
    actual_delivery_time = models.DateTimeField(null=True, blank=True)
    
    bottle_quantity = models.IntegerField(validators=[MinValueValidator(1)])
    bottle_size = models.DecimalField(max_digits=5, decimal_places=2, default=20.00, help_text="Bottle size in liters")
    price_per_bottle = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    
    delivery_address = models.TextField()
    special_instructions = models.TextField(blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    
    otp_code = models.CharField(max_length=6, blank=True, null=True)
    otp_verified = models.BooleanField(default=False)
    
    customer_signature = models.ImageField(upload_to='signatures/', blank=True, null=True)
    delivery_photo = models.ImageField(upload_to='delivery_photos/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'delivery_records'
        ordering = ['-delivery_date', '-created_at']
    
    def __str__(self):
        return f"Delivery #{self.delivery_number} - {self.customer.user.get_full_name()}"
    
    def save(self, *args, **kwargs):
        if not self.delivery_number:
            self.delivery_number = f"DEL{timezone.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
        
        # Calculate total amount
        self.total_amount = Decimal(str(self.amount)) + Decimal(str(self.delivery_charge))
        
        # Update agency total deliveries count
        if not self.pk and self.agency:
            self.agency.total_deliveries += 1
            self.agency.save()
        
        # Update customer stats if delivered
        if self.pk:
            old_status = DeliveryRecord.objects.get(pk=self.pk).status
            if self.status == 'delivered' and old_status != 'delivered':
                self.customer.total_orders += 1
                self.customer.total_spent += self.total_amount
                self.customer.save()
                
                if self.delivery_person:
                    self.delivery_person.total_deliveries += 1
                    self.delivery_person.save()
        
        super().save(*args, **kwargs)
    
    def generate_otp(self):
        import random
        self.otp_code = str(random.randint(100000, 999999))
        self.save()
        return self.otp_code


class Payment(models.Model):
    PAYMENT_MODE_CHOICES = (
        ('cash', 'Cash'),
        ('card', 'Credit/Debit Card'),
        ('upi', 'UPI'),
        ('bank_transfer', 'Bank Transfer'),
        ('wallet', 'Wallet'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )
    
    payment_number = models.CharField(max_length=50, unique=True, editable=False)
    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE, related_name='payments')
    agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='payments', null=True, blank=True)
    delivery = models.OneToOneField(DeliveryRecord, on_delete=models.CASCADE, related_name='payment', null=True, blank=True)
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_MODE_CHOICES, default='cash')
    payment_date = models.DateTimeField(default=timezone.now)
    due_date = models.DateField(null=True, blank=True)
    
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    card_last_four = models.CharField(max_length=4, blank=True, null=True)
    upi_id = models.CharField(max_length=100, blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True, null=True)
    receipt = models.FileField(upload_to='payment_receipts/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payments'
        ordering = ['-payment_date']
    
    def __str__(self):
        return f"Payment #{self.payment_number} - ₹{self.amount} - {self.status}"
    
    def save(self, *args, **kwargs):
        if not self.payment_number:
            self.payment_number = f"PAY{timezone.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
        
        # Update customer total spent if payment is completed
        if not self.pk and self.status == 'completed':
            self.customer.total_spent += self.amount
            self.customer.save()
        
        # Update delivery payment status
        if self.delivery:
            self.delivery.payment_status = 'paid' if self.status == 'completed' else 'pending'
            self.delivery.save()
        
        super().save(*args, **kwargs)


class BottlePrice(models.Model):
    bottle_size = models.DecimalField(max_digits=5, decimal_places=2, unique=True, help_text="Size in liters")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    deposit_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Refundable deposit")
    image = models.ImageField(upload_to='bottle_images/', blank=True, null=True, help_text="Product image")
    is_active = models.BooleanField(default=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'bottle_prices'
        ordering = ['bottle_size']
    
    def __str__(self):
        return f"{self.bottle_size}L - ₹{self.price}"


class Complaint(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('rejected', 'Rejected'),
    )
    
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )
    
    complaint_number = models.CharField(max_length=50, unique=True, editable=False)
    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE, related_name='complaints')
    agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='complaints', null=True, blank=True)
    delivery = models.ForeignKey(DeliveryRecord, on_delete=models.CASCADE, related_name='complaints', null=True, blank=True)
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=100, blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    
    attachment = models.FileField(upload_to='complaints/', blank=True, null=True)
    
    resolved_date = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'complaints'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Complaint #{self.complaint_number} - {self.title}"
    
    def save(self, *args, **kwargs):
        if not self.complaint_number:
            self.complaint_number = f"COMP{timezone.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)


class Notification(models.Model):
    NOTIFICATION_TYPE_CHOICES = (
        ('delivery', 'Delivery Update'),
        ('payment', 'Payment Update'),
        ('promotion', 'Promotion'),
        ('alert', 'Alert'),
        ('system', 'System Notification'),
    )
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPE_CHOICES, default='system')
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.recipient.username}"
    
    def mark_as_read(self):
        self.is_read = True
        self.save()


class DeliverySlot(models.Model):
    SLOT_STATUS_CHOICES = (
        ('available', 'Available'),
        ('booked', 'Booked'),
        ('full', 'Full'),
    )
    
    agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='delivery_slots')
    slot_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    max_capacity = models.IntegerField(default=20)
    booked_count = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=SLOT_STATUS_CHOICES, default='available')
    
    class Meta:
        db_table = 'delivery_slots'
        unique_together = ['agency', 'slot_date', 'start_time']
        ordering = ['slot_date', 'start_time']
    
    def __str__(self):
        return f"{self.agency.agency_name} - {self.slot_date} {self.start_time}-{self.end_time}"
    
    @property
    def available_slots(self):
        return self.max_capacity - self.booked_count


class Subscription(models.Model):
    SUBSCRIPTION_TYPE_CHOICES = (
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly'),
    )
    
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    )
    
    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE, related_name='subscriptions')
    agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='subscriptions')
    subscription_type = models.CharField(max_length=20, choices=SUBSCRIPTION_TYPE_CHOICES, default='monthly')
    bottle_quantity = models.IntegerField(default=2)
    bottle_size = models.DecimalField(max_digits=5, decimal_places=2, default=20.00)
    
    start_date = models.DateField()
    end_date = models.DateField()
    delivery_days = models.CharField(max_length=100, help_text="Comma separated days (e.g., Mon,Wed,Fri)")
    delivery_time = models.TimeField(null=True, blank=True)
    
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    auto_renew = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'subscriptions'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.customer.user.get_full_name()} - {self.subscription_type} Subscription"


class Route(models.Model):
    agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='routes')
    name = models.CharField(max_length=200)
    delivery_person = models.ForeignKey(DeliveryPersonProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='routes')
    pincodes = models.TextField(help_text="Comma separated pincodes")
    sequence = models.IntegerField(default=1)
    estimated_duration = models.IntegerField(default=120, help_text="Estimated duration in minutes")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'routes'
        ordering = ['sequence']
    
    def __str__(self):
        return f"{self.name} - {self.agency.agency_name}"


class Inventory(models.Model):
    agency = models.OneToOneField(AgencyProfile, on_delete=models.CASCADE, related_name='inventory')
    total_bottles = models.IntegerField(default=0)
    available_bottles = models.IntegerField(default=0)
    damaged_bottles = models.IntegerField(default=0)
    returned_bottles = models.IntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'inventories'
    
    def __str__(self):
        return f"Inventory - {self.agency.agency_name}"
    
    def update_stock(self, quantity, operation='add'):
        """Update inventory stock"""
        if operation == 'add':
            self.available_bottles += quantity
            self.total_bottles += quantity
        elif operation == 'remove':
            self.available_bottles -= quantity
        elif operation == 'damage':
            self.damaged_bottles += quantity
            self.available_bottles -= quantity
        elif operation == 'return':
            self.returned_bottles += quantity
            self.available_bottles += quantity
        self.save()


class PromoCode(models.Model):
    DISCOUNT_TYPE_CHOICES = (
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    )
    
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, null=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES, default='percentage')
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    maximum_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    usage_limit = models.IntegerField(default=1)
    used_count = models.IntegerField(default=0)
    per_user_limit = models.IntegerField(default=1)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'promo_codes'
    
    def __str__(self):
        return self.code
    
    def is_valid(self):
        now = timezone.now()
        return (self.is_active and 
                self.valid_from <= now <= self.valid_to and 
                self.used_count < self.usage_limit)
    
    def calculate_discount(self, amount):
        if not self.is_valid():
            return 0
        
        if self.discount_type == 'percentage':
            discount = amount * self.discount_value / 100
            if self.maximum_discount:
                discount = min(discount, self.maximum_discount)
        else:
            discount = self.discount_value
        
        return min(discount, amount)


class Wallet(models.Model):
    customer = models.OneToOneField(CustomerProfile, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_credited = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_debited = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'wallets'
    
    def __str__(self):
        return f"Wallet - {self.customer.user.get_full_name()}"
    
    def add_balance(self, amount, description=""):
        self.balance += amount
        self.total_credited += amount
        self.save()
        
        WalletTransaction.objects.create(
            wallet=self,
            amount=amount,
            transaction_type='credit',
            description=description,
            balance_after=self.balance
        )
    
    def deduct_balance(self, amount, description=""):
        if self.balance >= amount:
            self.balance -= amount
            self.total_debited += amount
            self.save()
            
            WalletTransaction.objects.create(
                wallet=self,
                amount=amount,
                transaction_type='debit',
                description=description,
                balance_after=self.balance
            )
            return True
        return False


class WalletTransaction(models.Model):
    TRANSACTION_TYPE_CHOICES = (
        ('credit', 'Credit'),
        ('debit', 'Debit'),
    )
    
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPE_CHOICES)
    description = models.CharField(max_length=255, blank=True, null=True)
    reference_id = models.CharField(max_length=100, blank=True, null=True)
    balance_after = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'wallet_transactions'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.transaction_type} - ₹{self.amount}"