from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal

class PaymentMethod(models.Model):
    METHOD_TYPES = [
        ('MPESA', 'M-Pesa'),
        ('PAYPAL', 'PayPal'),
        ('CRYPTO', 'Cryptocurrency'),
        ('BANK', 'Bank Transfer'),
    ]
    
    CRYPTO_NETWORKS = [
        ('ERC20', 'Ethereum (ERC20)'),
        ('BEP20', 'Binance (BEP20)'),
        ('TRC20', 'Tron (TRC20)'),
        ('SOL', 'Solana'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payment_methods')
    method_type = models.CharField(max_length=20, choices=METHOD_TYPES)
    
    # M-Pesa
    mpesa_phone = models.CharField(max_length=15, blank=True)
    
    # PayPal
    paypal_email = models.EmailField(blank=True)
    
    # Crypto
    crypto_address = models.CharField(max_length=255, blank=True)
    crypto_network = models.CharField(max_length=20, choices=CRYPTO_NETWORKS, blank=True)
    
    # Bank
    bank_name = models.CharField(max_length=100, blank=True)
    bank_account_name = models.CharField(max_length=100, blank=True)
    bank_account_number = models.CharField(max_length=50, blank=True)
    bank_swift_code = models.CharField(max_length=20, blank=True)
    bank_branch = models.CharField(max_length=100, blank=True)
    bank_branch_code = models.CharField(max_length=20, blank=True)
    
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'method_type', 'is_default']
        ordering = ['-is_default', 'method_type']
    
    def __str__(self):
        return f"{self.user.username} - {self.get_method_type_display()}"

class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('DEPOSIT', 'Deposit'),
        ('WITHDRAWAL', 'Withdrawal'),
        ('SIGNAL_PURCHASE', 'Signal Purchase'),
        ('SUBSCRIPTION', 'Subscription'),
        ('TIP_SENT', 'Tip Sent'),
        ('TIP_RECEIVED', 'Tip Received'),
        ('REFERRAL', 'Referral Bonus'),
        ('EARNING', 'Earning'),
        ('ACTIVATION_FEE', 'Account Activation'),
        ('CONVERSION', 'Currency Conversion'),
        ('FEE', 'Fee'),
    ]
    
    EARNING_CATEGORIES = [
        ('POST', 'Post Earnings'),
        ('SIGNAL', 'Signal Sales'),
        ('REFERRAL', 'Referral Earnings'),
        ('TIP', 'Tips Received'),
        ('TRADING', 'Trading Profits'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'Cancelled'),
        ('REFUNDED', 'Refunded'),
    ]
    
    CURRENCIES = [
        ('USDT', 'USDT'),
        ('USDC', 'USDC'),
        ('KES', 'Kenyan Shilling'),
        ('USD', 'US Dollar'),
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    earning_category = models.CharField(max_length=20, choices=EARNING_CATEGORIES, null=True, blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    fee = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=10, choices=CURRENCIES, default='USDT')
    
    # For conversions
    from_currency = models.CharField(max_length=10, blank=True)
    to_currency = models.CharField(max_length=10, blank=True)
    conversion_rate = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    
    # Payment details
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.SET_NULL, null=True, blank=True)
    payment_reference = models.CharField(max_length=100, unique=True, blank=True)
    
    # M-Pesa specific
    mpesa_receipt = models.CharField(max_length=50, blank=True)
    mpesa_phone = models.CharField(max_length=15, blank=True)
    
    # PayPal specific
    paypal_payment_id = models.CharField(max_length=100, blank=True)
    paypal_payer_id = models.CharField(max_length=100, blank=True)
    paypal_email = models.EmailField(blank=True)
    
    # Crypto specific
    crypto_address = models.CharField(max_length=255, blank=True)
    crypto_txid = models.CharField(max_length=255, blank=True)
    crypto_network = models.CharField(max_length=20, blank=True)
    
    # Bank specific
    bank_reference = models.CharField(max_length=100, blank=True)
    
    # Commission tracking
    admin_commission = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    creator_commission = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    referral_commission = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    
    # Related objects
    related_signal = models.ForeignKey('signals.TradingSignal', on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    related_post = models.ForeignKey('social.Post', on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    
    description = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['payment_reference']),
            models.Index(fields=['transaction_type']),
            models.Index(fields=['earning_category']),
        ]
    
    def __str__(self):
        if self.transaction_type == 'EARNING' and self.earning_category:
            return f"{self.user.username} - {self.get_earning_category_display()} - {self.amount} {self.currency}"
        return f"{self.user.username} - {self.transaction_type} - {self.amount} {self.currency}"
    
    def save(self, *args, **kwargs):
        if not self.payment_reference:
            self.payment_reference = self.generate_reference()
        if not self.net_amount and self.amount:
            self.net_amount = self.amount - self.fee
        super().save(*args, **kwargs)
        
        # If this is a completed purchase, create admin revenue record
        if self.status == 'COMPLETED' and self.transaction_type in ['SIGNAL_PURCHASE', 'SUBSCRIPTION', 'ACTIVATION_FEE']:
            AdminRevenue.objects.create(
                revenue_type={
                    'SIGNAL_PURCHASE': 'SIGNAL_SALE',
                    'SUBSCRIPTION': 'SUBSCRIPTION',
                    'ACTIVATION_FEE': 'ACTIVATION_FEE',
                }.get(self.transaction_type, 'COMMISSION'),
                amount=self.amount - (self.creator_commission + self.referral_commission),
                description=f"{self.transaction_type} by {self.user.username}",
                from_user=self.user,
                transaction=self,
                signal=self.related_signal
            )
    
    def generate_reference(self):
        import random
        import string
        from django.utils import timezone
        timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
        random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f"TXN{timestamp}{random_str}"

class DepositRequest(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='deposit_requests')
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=10, choices=Transaction.CURRENCIES, default='USDT')
    
    # Method
    method = models.CharField(max_length=20, choices=PaymentMethod.METHOD_TYPES)
    
    # M-Pesa
    mpesa_phone = models.CharField(max_length=15, blank=True)
    mpesa_reference = models.CharField(max_length=50, blank=True)
    
    # PayPal
    paypal_payment_id = models.CharField(max_length=100, blank=True)
    paypal_payer_id = models.CharField(max_length=100, blank=True)
    
    # Crypto
    crypto_address = models.CharField(max_length=255, blank=True)
    crypto_network = models.CharField(max_length=20, blank=True)
    crypto_txid = models.CharField(max_length=255, blank=True)
    
    # Bank
    bank_slip = models.ImageField(upload_to='deposits/bank/', null=True, blank=True)
    bank_reference = models.CharField(max_length=100, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=Transaction.STATUS_CHOICES, default='PENDING')
    
    # Verification
    verification_image = models.ImageField(upload_to='deposits/verification/', null=True, blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_deposits')
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Transaction
    transaction = models.OneToOneField(Transaction, on_delete=models.SET_NULL, null=True, blank=True, related_name='deposit_request')
    
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.amount} {self.currency} - {self.status}"

class WithdrawalRequest(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='withdrawal_requests')
    amount = models.DecimalField(max_digits=20, decimal_places=2, validators=[MinValueValidator(Decimal('10.00'))])
    currency = models.CharField(max_length=10, choices=Transaction.CURRENCIES)
    
    # Method
    method = models.CharField(max_length=20, choices=PaymentMethod.METHOD_TYPES)
    
    # M-Pesa
    mpesa_phone = models.CharField(max_length=15, blank=True)
    
    # PayPal
    paypal_email = models.EmailField(blank=True)
    
    # Crypto
    crypto_address = models.CharField(max_length=255, blank=True)
    crypto_network = models.CharField(max_length=20, blank=True)
    
    # Bank
    bank_name = models.CharField(max_length=100, blank=True)
    bank_account_name = models.CharField(max_length=100, blank=True)
    bank_account_number = models.CharField(max_length=50, blank=True)
    bank_swift_code = models.CharField(max_length=20, blank=True)
    bank_branch = models.CharField(max_length=100, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=Transaction.STATUS_CHOICES, default='PENDING')
    
    # Fees
    fee = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=20, decimal_places=2)
    
    # Processing
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_withdrawals')
    processed_at = models.DateTimeField(null=True, blank=True)
    
    transaction = models.OneToOneField(Transaction, on_delete=models.SET_NULL, null=True, blank=True, related_name='withdrawal_request')
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.amount} {self.currency} - {self.status}"
    
    def save(self, *args, **kwargs):
        if not self.net_amount and self.amount:
            self.net_amount = self.amount - self.fee
        super().save(*args, **kwargs)

class ConversionRate(models.Model):
    from_currency = models.CharField(max_length=10)
    to_currency = models.CharField(max_length=10)
    rate = models.DecimalField(max_digits=20, decimal_places=4)
    
    # For crypto to fiat
    is_crypto_to_fiat = models.BooleanField(default=False)
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['from_currency', 'to_currency']
    
    def __str__(self):
        return f"1 {self.from_currency} = {self.rate} {self.to_currency}"

class PaymentGateway(models.Model):
    GATEWAY_TYPES = [
        ('MPESA', 'M-Pesa API'),
        ('PAYPAL', 'PayPal API'),
        ('STRIPE', 'Stripe'),
        ('NOWPAYMENTS', 'NOWPayments'),
    ]
    
    name = models.CharField(max_length=50)
    gateway_type = models.CharField(max_length=20, choices=GATEWAY_TYPES)
    is_active = models.BooleanField(default=True)
    
    # API credentials (encrypted)
    api_key = models.CharField(max_length=255, blank=True)
    api_secret = models.CharField(max_length=255, blank=True)
    merchant_id = models.CharField(max_length=100, blank=True)
    
    # M-Pesa specific
    business_shortcode = models.CharField(max_length=20, blank=True)
    passkey = models.CharField(max_length=255, blank=True)
    
    # PayPal specific
    client_id = models.CharField(max_length=255, blank=True)
    client_secret = models.CharField(max_length=255, blank=True)
    mode = models.CharField(max_length=10, choices=[('sandbox', 'Sandbox'), ('live', 'Live')], default='sandbox')
    
    # Webhook settings
    webhook_secret = models.CharField(max_length=255, blank=True)
    webhook_url = models.URLField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.gateway_type}"

class AdminRevenue(models.Model):
    """Track admin revenue from various sources"""
    REVENUE_TYPES = [
        ('SIGNAL_SALE', 'Signal Sale'),
        ('SUBSCRIPTION', 'Subscription'),
        ('ACTIVATION_FEE', 'Account Activation'),
        ('WITHDRAWAL_FEE', 'Withdrawal Fee'),
        ('COMMISSION', 'Commission'),
    ]
    
    revenue_type = models.CharField(max_length=20, choices=REVENUE_TYPES)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    description = models.CharField(max_length=255)
    
    # Related objects
    from_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='revenue_contributions')
    signal = models.ForeignKey('signals.TradingSignal', on_delete=models.SET_NULL, null=True, blank=True)
    transaction = models.ForeignKey(Transaction, on_delete=models.SET_NULL, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_revenue_type_display()} - ${self.amount}"

class SubscriptionPlan(models.Model):
    """Subscription plans for users"""
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Monthly price
    yearly_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # Yearly discount price
    features = models.JSONField(default=list)  # List of features
    max_signals_per_day = models.IntegerField(default=10)
    can_create_signals = models.BooleanField(default=False)
    can_sell_signals = models.BooleanField(default=False)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # If selling signals
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} - ${self.price}/month"

class UserSubscription(models.Model):
    """User subscription tracking"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payment_subscriptions')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.SET_NULL, null=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    auto_renew = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.METHOD_TYPES)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    transaction = models.ForeignKey(Transaction, on_delete=models.SET_NULL, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.plan.name if self.plan else 'No Plan'}"

class WithdrawalFee(models.Model):
    """Fee structure for withdrawals"""
    method = models.CharField(max_length=20, choices=PaymentMethod.METHOD_TYPES)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=1.0)  # 1% default
    fixed_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    min_amount = models.DecimalField(max_digits=10, decimal_places=2, default=10)
    max_amount = models.DecimalField(max_digits=10, decimal_places=2, default=10000)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.method} - {self.percentage}% + ${self.fixed_fee}"