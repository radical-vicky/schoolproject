from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings

class SignalPackage(models.Model):
    """Package of signals that can be purchased"""
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Price in USD
    signal_count = models.IntegerField(default=1)  # Number of signals included
    duration_days = models.IntegerField(default=30)  # Access duration in days
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} - ${self.price}"
    
    class Meta:
        ordering = ['price']

class SignalPurchase(models.Model):
    """Record of signal purchases"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='signal_purchases')
    package = models.ForeignKey(SignalPackage, on_delete=models.SET_NULL, null=True, blank=True)
    signal = models.ForeignKey('TradingSignal', on_delete=models.CASCADE, null=True, blank=True)  # For single signal purchases
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    PAYMENT_METHODS = [
        ('MPESA', 'M-Pesa'),
        ('PAYPAL', 'PayPal'),
        ('CRYPTO', 'Cryptocurrency'),
        ('BALANCE', 'Account Balance'),
        ('CARD', 'Credit/Debit Card'),
    ]
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    transaction_id = models.CharField(max_length=100, unique=True)
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    access_granted = models.BooleanField(default=False)
    access_expiry = models.DateTimeField(null=True, blank=True)
    
    # Commission tracking
    admin_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    creator_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    referral_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.package.name if self.package else 'Signal'} - ${self.amount_paid}"

class TradingSignal(models.Model):
    SYMBOLS = [
        ('BTCUSDT', 'Bitcoin/USDT'),
        ('ETHUSDT', 'Ethereum/USDT'),
        ('BNBUSDT', 'BNB/USDT'),
        ('SOLUSDT', 'Solana/USDT'),
        ('ADAUSDT', 'Cardano/USDT'),
        ('DOTUSDT', 'Polkadot/USDT'),
        ('LINKUSDT', 'Chainlink/USDT'),
        ('AVAXUSDT', 'Avalanche/USDT'),
        ('MATICUSDT', 'Polygon/USDT'),
        ('ATOMUSDT', 'Cosmos/USDT'),
    ]
    
    TIMEFRAMES = [
        ('1m', '1 Minute'),
        ('5m', '5 Minutes'),
        ('15m', '15 Minutes'),
        ('30m', '30 Minutes'),
        ('1h', '1 Hour'),
        ('4h', '4 Hours'),
        ('1d', '1 Day'),
        ('1w', '1 Week'),
    ]
    
    POSITION_TYPES = [
        ('LONG', 'Long 📈'),
        ('SHORT', 'Short 📉'),
    ]
    
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('TP1_HIT', 'TP1 Hit'),
        ('TP2_HIT', 'TP2 Hit'),
        ('TP3_HIT', 'TP3 Hit'),
        ('SL_HIT', 'Stop Loss Hit'),
        ('EXPIRED', 'Expired'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    # Basic info
    symbol = models.CharField(max_length=20, choices=SYMBOLS)
    position_type = models.CharField(max_length=10, choices=POSITION_TYPES)
    timeframe = models.CharField(max_length=10, choices=TIMEFRAMES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    
    # Entry points
    entry_min = models.DecimalField(max_digits=20, decimal_places=8)
    entry_max = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    entry_avg = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    
    # Take profit levels
    tp1 = models.DecimalField(max_digits=20, decimal_places=8)
    tp2 = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    tp3 = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    tp4 = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    
    # Stop loss
    stop_loss = models.DecimalField(max_digits=20, decimal_places=8)
    
    # Risk management
    leverage = models.IntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(125)])
    recommended_margin = models.DecimalField(max_digits=20, decimal_places=2, default=100)
    risk_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=2)  # % of account to risk
    
    # Additional info
    signal_strength = models.IntegerField(choices=[(i, f"{i}/5") for i in range(1, 6)], default=3)
    analysis = models.TextField(blank=True)
    technical_analysis = models.TextField(blank=True)
    fundamental_analysis = models.TextField(blank=True)
    key_levels = models.JSONField(default=list, blank=True)  # Support/resistance levels
    chart_image = models.ImageField(upload_to='charts/', null=True, blank=True)
    
    # Target hits tracking
    tp1_hit_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    tp1_hit_time = models.DateTimeField(null=True, blank=True)
    tp2_hit_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    tp2_hit_time = models.DateTimeField(null=True, blank=True)
    tp3_hit_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    tp3_hit_time = models.DateTimeField(null=True, blank=True)
    sl_hit_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    sl_hit_time = models.DateTimeField(null=True, blank=True)
    
    # Statistics
    views = models.IntegerField(default=0)
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_signals', blank=True)
    tips_total = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    
    # Pricing and Monetization
    is_premium = models.BooleanField(default=False)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Price if sold individually
    package = models.ForeignKey(SignalPackage, on_delete=models.SET_NULL, null=True, blank=True)  # Package this signal belongs to
    
    # Track who has purchased access
    purchased_by = models.ManyToManyField(settings.AUTH_USER_MODEL, through='SignalPurchase', related_name='purchased_signals', blank=True)
    
    # Commission tracking
    admin_commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=100)  # % for admin (100% by default)
    creator_commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # % for signal creator
    
    # Meta
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='signals_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['symbol', 'status']),
            models.Index(fields=['is_premium']),
        ]
    
    def __str__(self):
        return f"{self.symbol} {self.position_type} @ {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def total_likes(self):
        return self.likes.count()
    
    @property
    def total_comments(self):
        return self.comments.count()
    
    @property
    def risk_reward_ratio(self):
        try:
            if self.position_type == 'LONG':
                risk = float(self.entry_min) - float(self.stop_loss)
                reward = float(self.tp1) - float(self.entry_min)
            else:
                risk = float(self.stop_loss) - float(self.entry_max or self.entry_min)
                reward = float(self.entry_min) - float(self.tp1)
            
            if risk > 0:
                return round(reward / risk, 2)
            return 0
        except:
            return 0
    
    @property
    def potential_profit_percentage(self):
        try:
            if self.position_type == 'LONG':
                profit = ((float(self.tp1) - float(self.entry_min)) / float(self.entry_min)) * 100 * self.leverage
            else:
                profit = ((float(self.entry_min) - float(self.tp1)) / float(self.entry_min)) * 100 * self.leverage
            return round(profit, 2)
        except:
            return 0
    
    @property
    def potential_loss_percentage(self):
        try:
            if self.position_type == 'LONG':
                loss = ((float(self.entry_min) - float(self.stop_loss)) / float(self.entry_min)) * 100 * self.leverage
            else:
                loss = ((float(self.stop_loss) - float(self.entry_min)) / float(self.entry_min)) * 100 * self.leverage
            return round(abs(loss), 2)
        except:
            return 0
    
    @property
    def position_size_calculation(self):
        """Calculate position size based on risk percentage"""
        try:
            if self.position_type == 'LONG':
                risk_per_unit = float(self.entry_min) - float(self.stop_loss)
            else:
                risk_per_unit = float(self.stop_loss) - float(self.entry_min)
            
            # For a $1000 account with 2% risk ($20 risk)
            example_account = 1000
            risk_amount = example_account * (float(self.risk_percentage) / 100)
            position_size = risk_amount / abs(risk_per_unit)
            
            return {
                'example_account': example_account,
                'risk_amount': round(risk_amount, 2),
                'position_size': round(position_size, 4),
                'margin_required': round(position_size * float(self.entry_min) / self.leverage, 2)
            }
        except:
            return None

class SignalComment(models.Model):
    signal = models.ForeignKey(TradingSignal, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    content = models.TextField()
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_signal_comments', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Comment by {self.user.username} on {self.signal}"
    
    @property
    def total_likes(self):
        return self.likes.count()

class SignalTip(models.Model):
    """Tips given on signals"""
    signal = models.ForeignKey(TradingSignal, on_delete=models.CASCADE, related_name='tips')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='signal_tips_sent')
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='signal_tips_received')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.sender.username} tipped {self.receiver.username} ${self.amount} on {self.signal}"

class SignalAlert(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='signal_alerts')
    symbol = models.CharField(max_length=20, choices=TradingSignal.SYMBOLS)
    price = models.DecimalField(max_digits=20, decimal_places=8)
    condition = models.CharField(max_length=10, choices=[('ABOVE', 'Above'), ('BELOW', 'Below')])
    is_active = models.BooleanField(default=True)
    triggered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.symbol} {self.condition} {self.price}"

class SignalSubscription(models.Model):
    """User subscriptions to signal providers"""
    subscriber = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscribed_to')
    provider = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscribers')
    amount = models.DecimalField(max_digits=10, decimal_places=2)  # Monthly subscription amount
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    auto_renew = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.subscriber.username} subscribed to {self.provider.username}"
    
class SignalTip(models.Model):
    """Tips given on signals"""
    signal = models.ForeignKey('TradingSignal', on_delete=models.CASCADE, related_name='tips')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='signal_tips_sent')
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='signal_tips_received')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.sender.username} tipped {self.receiver.username} ${self.amount} on {self.signal}"