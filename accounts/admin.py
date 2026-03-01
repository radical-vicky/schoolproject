from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserProfile, AccountActivation

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'

class AccountActivationInline(admin.StackedInline):
    model = AccountActivation
    can_delete = False
    verbose_name_plural = 'Account Activation'
    fk_name = 'user'

class CustomUserAdmin(UserAdmin):
    inlines = [UserProfileInline, AccountActivationInline]
    list_display = ('username', 'email', 'phone_number', 'role', 'account_activated', 'subscription_active', 'date_joined')
    list_filter = ('role', 'account_activated', 'subscription_active', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'email', 'phone_number')
    ordering = ('-date_joined',)
    
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {
            'fields': (
                'phone_number', 'email_verified', 'phone_verified', 'role',
                'usdt_wallet', 'usdc_wallet', 'account_activated',
                'activation_fee_paid', 'subscription_active',
                'subscription_expiry', 'total_earnings', 'available_balance',
                'admin_earnings', 'commission_rate',
                'referral_code', 'referred_by', 'referral_commission_rate',
                'total_referral_earnings'
            ),
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Custom Fields', {
            'fields': ('phone_number', 'email', 'usdt_wallet', 'usdc_wallet', 'role'),
        }),
    )

class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'country', 'city', 'total_posts', 'total_views', 'total_likes_received')
    list_filter = ('country', 'city')
    search_fields = ('user__username', 'user__email', 'bio')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Profile Information', {
            'fields': ('profile_picture', 'bio', 'date_of_birth', 'country', 'city')
        }),
        ('Social Links', {
            'fields': ('twitter', 'telegram', 'discord')
        }),
        ('Statistics', {
            'fields': ('total_posts', 'total_views', 'total_likes_received', 'total_comments_received')
        }),
        ('Payment Information', {
            'fields': ('mpesa_phone', 'bank_name', 'bank_account_name', 'bank_account_number')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

class AccountActivationAdmin(admin.ModelAdmin):
    list_display = ('user', 'activation_fee', 'paid', 'paid_at', 'payment_method')
    list_filter = ('paid', 'payment_method', 'created_at')
    search_fields = ('user__username', 'user__email', 'transaction_id')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Activation Details', {
            'fields': ('activation_fee', 'paid', 'paid_at', 'payment_method', 'transaction_id')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_paid', 'mark_as_unpaid']
    
    def mark_as_paid(self, request, queryset):
        from django.utils import timezone
        queryset.update(paid=True, paid_at=timezone.now())
    mark_as_paid.short_description = "Mark selected activations as paid"
    
    def mark_as_unpaid(self, request, queryset):
        queryset.update(paid=False, paid_at=None)
    mark_as_unpaid.short_description = "Mark selected activations as unpaid"

admin.site.register(User, CustomUserAdmin)
admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(AccountActivation, AccountActivationAdmin)