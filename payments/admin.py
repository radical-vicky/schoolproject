from django.contrib import admin
from django.utils.html import format_html
from .models import (
    PaymentMethod, Transaction, DepositRequest, 
    WithdrawalRequest, ConversionRate, PaymentGateway
)

class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ('user', 'method_type', 'is_default', 'is_active', 'created_at')
    list_filter = ('method_type', 'is_default', 'is_active')
    search_fields = ('user__username', 'user__email', 'mpesa_phone', 'paypal_email')
    list_editable = ('is_default', 'is_active')
    
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'method_type', 'is_default', 'is_active')
        }),
        ('M-Pesa', {
            'fields': ('mpesa_phone',),
            'classes': ('collapse',),
        }),
        ('PayPal', {
            'fields': ('paypal_email',),
            'classes': ('collapse',),
        }),
        ('Cryptocurrency', {
            'fields': ('crypto_address', 'crypto_network'),
            'classes': ('collapse',),
        }),
        ('Bank Transfer', {
            'fields': ('bank_name', 'bank_account_name', 'bank_account_number', 
                      'bank_swift_code', 'bank_branch', 'bank_branch_code'),
            'classes': ('collapse',),
        }),
    )

class TransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'transaction_type', 'amount', 'currency', 'status', 'created_at')
    list_filter = ('transaction_type', 'status', 'currency', 'created_at')
    search_fields = ('user__username', 'user__email', 'payment_reference', 'mpesa_receipt', 'crypto_txid')
    readonly_fields = ('payment_reference', 'created_at', 'updated_at', 'completed_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'transaction_type', 'status', 'description')
        }),
        ('Amounts', {
            'fields': ('amount', 'fee', 'net_amount', 'currency')
        }),
        ('Currency Conversion', {
            'fields': ('from_currency', 'to_currency', 'conversion_rate'),
            'classes': ('collapse',),
        }),
        ('Payment Details', {
            'fields': ('payment_method', 'payment_reference')
        }),
        ('M-Pesa Details', {
            'fields': ('mpesa_receipt', 'mpesa_phone'),
            'classes': ('collapse',),
        }),
        ('PayPal Details', {
            'fields': ('paypal_payment_id', 'paypal_payer_id', 'paypal_email'),
            'classes': ('collapse',),
        }),
        ('Crypto Details', {
            'fields': ('crypto_address', 'crypto_txid', 'crypto_network'),
            'classes': ('collapse',),
        }),
        ('Bank Details', {
            'fields': ('bank_reference',),
            'classes': ('collapse',),
        }),
        ('Metadata', {
            'fields': ('notes', 'metadata'),
            'classes': ('collapse',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',),
        }),
    )
    
    actions = ['mark_as_completed', 'mark_as_failed', 'mark_as_processing']
    
    def mark_as_completed(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='COMPLETED', completed_at=timezone.now())
    mark_as_completed.short_description = "Mark selected transactions as completed"
    
    def mark_as_failed(self, request, queryset):
        queryset.update(status='FAILED')
    mark_as_failed.short_description = "Mark selected transactions as failed"
    
    def mark_as_processing(self, request, queryset):
        queryset.update(status='PROCESSING')
    mark_as_processing.short_description = "Mark selected transactions as processing"

class DepositRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'currency', 'method', 'status', 'created_at')
    list_filter = ('method', 'status', 'currency', 'created_at')
    search_fields = ('user__username', 'user__email', 'mpesa_reference', 'crypto_txid')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Deposit Details', {
            'fields': ('amount', 'currency', 'method', 'status')
        }),
        ('M-Pesa Details', {
            'fields': ('mpesa_phone', 'mpesa_reference'),
            'classes': ('collapse',),
        }),
        ('PayPal Details', {
            'fields': ('paypal_payment_id', 'paypal_payer_id'),
            'classes': ('collapse',),
        }),
        ('Crypto Details', {
            'fields': ('crypto_address', 'crypto_network', 'crypto_txid'),
            'classes': ('collapse',),
        }),
        ('Bank Details', {
            'fields': ('bank_slip', 'bank_reference'),
            'classes': ('collapse',),
        }),
        ('Verification', {
            'fields': ('verification_image', 'verified_by', 'verified_at')
        }),
        ('Transaction', {
            'fields': ('transaction',)
        }),
        ('Additional Info', {
            'fields': ('notes', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    
    actions = ['approve_deposit', 'reject_deposit']
    
    def approve_deposit(self, request, queryset):
        from django.utils import timezone
        for deposit in queryset:
            deposit.status = 'COMPLETED'
            deposit.verified_by = request.user
            deposit.verified_at = timezone.now()
            deposit.save()
            
            # Create transaction
            from .models import Transaction
            transaction = Transaction.objects.create(
                user=deposit.user,
                transaction_type='DEPOSIT',
                amount=deposit.amount,
                currency=deposit.currency,
                status='COMPLETED',
                payment_method=None,
                completed_at=timezone.now(),
                description=f"Deposit via {deposit.get_method_display()}"
            )
            deposit.transaction = transaction
            deposit.save()
            
            # Update user balance
            deposit.user.available_balance += deposit.amount
            deposit.user.save()
            
    approve_deposit.short_description = "Approve selected deposits"
    
    def reject_deposit(self, request, queryset):
        queryset.update(status='FAILED', notes='Rejected by admin')
    reject_deposit.short_description = "Reject selected deposits"

class WithdrawalRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'currency', 'method', 'status', 'created_at')
    list_filter = ('method', 'status', 'currency', 'created_at')
    search_fields = ('user__username', 'user__email', 'mpesa_phone', 'crypto_address')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Withdrawal Details', {
            'fields': ('amount', 'currency', 'method', 'status', 'fee', 'net_amount')
        }),
        ('M-Pesa Details', {
            'fields': ('mpesa_phone',),
            'classes': ('collapse',),
        }),
        ('PayPal Details', {
            'fields': ('paypal_email',),
            'classes': ('collapse',),
        }),
        ('Crypto Details', {
            'fields': ('crypto_address', 'crypto_network'),
            'classes': ('collapse',),
        }),
        ('Bank Details', {
            'fields': ('bank_name', 'bank_account_name', 'bank_account_number', 
                      'bank_swift_code', 'bank_branch'),
            'classes': ('collapse',),
        }),
        ('Processing', {
            'fields': ('processed_by', 'processed_at')
        }),
        ('Transaction', {
            'fields': ('transaction',)
        }),
        ('Additional Info', {
            'fields': ('notes', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    
    actions = ['approve_withdrawal', 'reject_withdrawal', 'mark_as_processing']
    
    def approve_withdrawal(self, request, queryset):
        from django.utils import timezone
        for withdrawal in queryset:
            withdrawal.status = 'COMPLETED'
            withdrawal.processed_by = request.user
            withdrawal.processed_at = timezone.now()
            withdrawal.save()
            
            # Create transaction
            from .models import Transaction
            transaction = Transaction.objects.create(
                user=withdrawal.user,
                transaction_type='WITHDRAWAL',
                amount=withdrawal.amount,
                fee=withdrawal.fee,
                net_amount=withdrawal.net_amount,
                currency=withdrawal.currency,
                status='COMPLETED',
                completed_at=timezone.now(),
                description=f"Withdrawal via {withdrawal.get_method_display()}"
            )
            withdrawal.transaction = transaction
            withdrawal.save()
            
    approve_withdrawal.short_description = "Approve selected withdrawals"
    
    def reject_withdrawal(self, request, queryset):
        queryset.update(status='FAILED', notes='Rejected by admin')
    reject_withdrawal.short_description = "Reject selected withdrawals"
    
    def mark_as_processing(self, request, queryset):
        queryset.update(status='PROCESSING')
    mark_as_processing.short_description = "Mark as processing"

class ConversionRateAdmin(admin.ModelAdmin):
    list_display = ('from_currency', 'to_currency', 'rate', 'is_crypto_to_fiat', 'updated_at')
    list_filter = ('from_currency', 'to_currency', 'is_crypto_to_fiat')
    search_fields = ('from_currency', 'to_currency')
    list_editable = ('rate', 'is_crypto_to_fiat')
    
    fieldsets = (
        (None, {
            'fields': ('from_currency', 'to_currency', 'rate', 'is_crypto_to_fiat')
        }),
    )

class PaymentGatewayAdmin(admin.ModelAdmin):
    list_display = ('name', 'gateway_type', 'is_active', 'mode', 'updated_at')
    list_filter = ('gateway_type', 'is_active', 'mode')
    search_fields = ('name',)
    list_editable = ('is_active',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'gateway_type', 'is_active')
        }),
        ('API Credentials', {
            'fields': ('api_key', 'api_secret', 'merchant_id'),
            'classes': ('collapse',),
        }),
        ('M-Pesa Settings', {
            'fields': ('business_shortcode', 'passkey'),
            'classes': ('collapse',),
        }),
        ('PayPal Settings', {
            'fields': ('client_id', 'client_secret', 'mode'),
            'classes': ('collapse',),
        }),
        ('Webhook Settings', {
            'fields': ('webhook_secret', 'webhook_url'),
            'classes': ('collapse',),
        }),
    )
    
# payments/admin.py

from django.contrib import admin
from .models import AdminRevenue

class AdminRevenueAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'revenue_type', 'amount', 'from_user']
    list_filter = ['revenue_type']
    date_hierarchy = 'created_at'
    
    def changelist_view(self, request, extra_context=None):
        from django.db.models import Sum
        
        total = AdminRevenue.objects.aggregate(total=Sum('amount'))['total'] or 0
        signal_revenue = AdminRevenue.objects.filter(revenue_type='SIGNAL_SALE').aggregate(total=Sum('amount'))['total'] or 0
        subscription_revenue = AdminRevenue.objects.filter(revenue_type='SUBSCRIPTION').aggregate(total=Sum('amount'))['total'] or 0
        fee_revenue = AdminRevenue.objects.filter(revenue_type__in=['ACTIVATION_FEE', 'WITHDRAWAL_FEE']).aggregate(total=Sum('amount'))['total'] or 0
        
        extra_context = extra_context or {}
        extra_context['total_revenue'] = total
        extra_context['signal_revenue'] = signal_revenue
        extra_context['subscription_revenue'] = subscription_revenue
        extra_context['fee_revenue'] = fee_revenue
        
        return super().changelist_view(request, extra_context=extra_context)

admin.site.register(AdminRevenue, AdminRevenueAdmin)

admin.site.register(PaymentMethod, PaymentMethodAdmin)
admin.site.register(Transaction, TransactionAdmin)
admin.site.register(DepositRequest, DepositRequestAdmin)
admin.site.register(WithdrawalRequest, WithdrawalRequestAdmin)
admin.site.register(ConversionRate, ConversionRateAdmin)
admin.site.register(PaymentGateway, PaymentGatewayAdmin)