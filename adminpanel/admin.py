from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    User, AdminProfile, AgencyProfile, CustomerProfile, DeliveryPersonProfile,
    ServiceArea, DeliveryRecord, Payment, BottlePrice, Complaint, Notification,
    DeliverySlot, Subscription, Route, Inventory, PromoCode, Wallet, WalletTransaction
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'user_type', 'is_active')
    list_filter = ('user_type', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone')
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {'fields': ('user_type', 'phone', 'is_verified')}),
    )


@admin.register(AdminProfile)
class AdminProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'employee_id', 'department', 'designation')
    search_fields = ('user__username', 'employee_id', 'department')
    list_filter = ('department',)


@admin.register(AgencyProfile)
class AgencyProfileAdmin(admin.ModelAdmin):
    list_display = ('agency_name', 'city', 'state', 'is_active', 'total_deliveries', 'rating')
    search_fields = ('agency_name', 'email', 'license_number')
    list_filter = ('is_active', 'state', 'created_at')
    readonly_fields = ('created_at', 'updated_at', 'total_deliveries', 'rating')


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'customer_type', 'city', 'is_active', 'total_orders', 'total_spent')
    search_fields = ('user__username', 'user__email', 'city')
    list_filter = ('customer_type', 'is_active', 'created_at')
    readonly_fields = ('total_orders', 'total_spent', 'created_at', 'updated_at')


@admin.register(DeliveryPersonProfile)
class DeliveryPersonProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'agency', 'vehicle_number', 'vehicle_type', 'is_available', 'total_deliveries')
    search_fields = ('user__username', 'vehicle_number', 'phone')
    list_filter = ('vehicle_type', 'is_available', 'agency')
    readonly_fields = ('total_deliveries', 'created_at', 'updated_at')


@admin.register(ServiceArea)
class ServiceAreaAdmin(admin.ModelAdmin):
    list_display = ('area_name', 'pincode', 'agency', 'delivery_charge', 'is_active')
    search_fields = ('area_name', 'pincode', 'agency__agency_name')
    list_filter = ('is_active', 'agency')


@admin.register(DeliveryRecord)
class DeliveryRecordAdmin(admin.ModelAdmin):
    list_display = ('delivery_number', 'customer', 'delivery_date', 'status', 'payment_status', 'total_amount')
    search_fields = ('delivery_number', 'customer__user__username')
    list_filter = ('status', 'payment_status', 'delivery_date')
    readonly_fields = ('delivery_number', 'total_amount', 'created_at', 'updated_at')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_number', 'customer', 'amount', 'payment_mode', 'status', 'payment_date')
    search_fields = ('payment_number', 'customer__user__username', 'transaction_id')
    list_filter = ('status', 'payment_mode', 'payment_date')
    readonly_fields = ('payment_number', 'created_at', 'updated_at')


@admin.register(BottlePrice)
class BottlePriceAdmin(admin.ModelAdmin):
    list_display = ('bottle_size', 'price', 'deposit_amount', 'is_active', 'updated_by')
    search_fields = ('bottle_size',)
    list_filter = ('is_active',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('complaint_number', 'customer', 'title', 'status', 'priority', 'created_at')
    search_fields = ('complaint_number', 'title', 'customer__user__username')
    list_filter = ('status', 'priority', 'created_at')
    readonly_fields = ('complaint_number', 'created_at', 'updated_at')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'recipient', 'notification_type', 'is_read', 'created_at')
    search_fields = ('title', 'recipient__username')
    list_filter = ('notification_type', 'is_read', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(DeliverySlot)
class DeliverySlotAdmin(admin.ModelAdmin):
    list_display = ('agency', 'slot_date', 'start_time', 'end_time', 'booked_count', 'max_capacity', 'status')
    search_fields = ('agency__agency_name',)
    list_filter = ('status', 'slot_date', 'agency')


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('customer', 'agency', 'subscription_type', 'status', 'start_date', 'end_date')
    search_fields = ('customer__user__username', 'agency__agency_name')
    list_filter = ('status', 'subscription_type', 'created_at')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('name', 'agency', 'delivery_person', 'sequence', 'is_active')
    search_fields = ('name', 'agency__agency_name')
    list_filter = ('is_active', 'agency')


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ('agency', 'total_bottles', 'available_bottles', 'damaged_bottles', 'returned_bottles')
    search_fields = ('agency__agency_name',)
    readonly_fields = ('last_updated',)


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_type', 'discount_value', 'is_active', 'created_at')
    search_fields = ('code',)
    list_filter = ('is_active', 'discount_type')


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('customer', 'balance', 'created_at', 'updated_at')
    search_fields = ('customer__user__username',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    list_display = ('wallet', 'transaction_type', 'amount', 'created_at')
    search_fields = ('wallet__customer__user__username',)
    list_filter = ('transaction_type', 'created_at')
    readonly_fields = ('created_at',)
