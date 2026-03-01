from django.contrib import admin
from django.utils.html import format_html
from .models import (
    TradingSignal, SignalComment, SignalAlert, 
    SignalPackage, SignalPurchase, SignalTip, SignalSubscription
)

class SignalPackageAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'signal_count', 'duration_days', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')
    list_editable = ('price', 'signal_count', 'duration_days', 'is_active')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Package Information', {
            'fields': ('name', 'description', 'price', 'signal_count', 'duration_days', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

class SignalPurchaseAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'signal', 'amount_paid', 'payment_method', 'status', 'access_granted', 'created_at')
    list_filter = ('status', 'payment_method', 'access_granted', 'created_at')
    search_fields = ('user__username', 'transaction_id', 'signal__symbol')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Purchase Information', {
            'fields': ('user', 'signal', 'package', 'amount_paid', 'payment_method', 'transaction_id')
        }),
        ('Status', {
            'fields': ('status', 'access_granted', 'access_expiry')
        }),
        ('Commissions', {
            'fields': ('admin_commission', 'creator_commission', 'referral_commission')
        }),
        ('Timestamps', {
            'fields': ('created_at',)
        }),
    )
    
    actions = ['approve_purchase', 'refund_purchase']
    
    def approve_purchase(self, request, queryset):
        from django.utils import timezone
        updated = queryset.update(
            status='COMPLETED', 
            access_granted=True, 
            access_expiry=timezone.now() + timezone.timedelta(days=365)
        )
        self.message_user(request, f'{updated} purchases approved successfully.')
    approve_purchase.short_description = "Approve selected purchases"
    
    def refund_purchase(self, request, queryset):
        # Refund the user
        for purchase in queryset:
            if purchase.status == 'COMPLETED':
                # Refund to user balance
                purchase.user.available_balance += purchase.amount_paid
                purchase.user.save()
                
                # Create refund transaction
                from payments.models import Transaction
                Transaction.objects.create(
                    user=purchase.user,
                    transaction_type='REFUND',
                    amount=purchase.amount_paid,
                    currency='USDT',
                    status='COMPLETED',
                    description=f"Refund for signal purchase: {purchase.signal.symbol if purchase.signal else 'Package'}"
                )
                
                # Update purchase status
                purchase.status = 'REFUNDED'
                purchase.access_granted = False
                purchase.save()
                
                # Remove user from purchased_by
                if purchase.signal:
                    purchase.signal.purchased_by.remove(purchase.user)
        
        self.message_user(request, f'{queryset.count()} purchases refunded successfully.')
    refund_purchase.short_description = "Refund selected purchases"

class SignalTipAdmin(admin.ModelAdmin):
    list_display = ('id', 'sender', 'receiver', 'signal', 'amount', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('sender__username', 'receiver__username', 'signal__symbol')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Tip Information', {
            'fields': ('sender', 'receiver', 'signal', 'amount', 'message')
        }),
        ('Timestamps', {
            'fields': ('created_at',)
        }),
    )

class SignalSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('id', 'subscriber', 'provider', 'amount', 'is_active', 'start_date', 'end_date')
    list_filter = ('is_active', 'auto_renew')
    search_fields = ('subscriber__username', 'provider__username')
    date_hierarchy = 'start_date'
    
    fieldsets = (
        ('Subscription Information', {
            'fields': ('subscriber', 'provider', 'amount', 'is_active', 'auto_renew')
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date')
        }),
    )
    
    actions = ['activate_subscriptions', 'deactivate_subscriptions']
    
    def activate_subscriptions(self, request, queryset):
        queryset.update(is_active=True)
    activate_subscriptions.short_description = "Activate selected subscriptions"
    
    def deactivate_subscriptions(self, request, queryset):
        queryset.update(is_active=False)
    deactivate_subscriptions.short_description = "Deactivate selected subscriptions"

# Register the models
admin.site.register(SignalPackage, SignalPackageAdmin)
admin.site.register(SignalPurchase, SignalPurchaseAdmin)
admin.site.register(SignalTip, SignalTipAdmin)
admin.site.register(SignalSubscription, SignalSubscriptionAdmin)