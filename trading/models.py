from django.db import models
from django.conf import settings
from decimal import Decimal

class TradingPair(models.Model):
    EXCHANGES = [
        ('BINANCE', 'Binance'),
        ('BYBIT', 'Bybit'),
        ('OKX', 'OKX'),
        ('KUCOIN', 'Kucoin'),
    ]
    
    symbol = models.CharField(max_length=20, unique=True)
    base_asset = models.CharField(max_length=10)
    quote_asset = models.CharField(max_length=10)
    exchange = models.CharField(max_length=20, choices=EXCHANGES, default='BINANCE')
    min_qty = models.DecimalField(max_digits=20, decimal_places=8, default=0.00001)
    max_qty = models.DecimalField(max_digits=20, decimal_places=8, default=1000000)
    tick_size = models.DecimalField(max_digits=20, decimal_places=8, default=0.01)
    is_active = models.BooleanField(default=True)
    
    # Fees
    maker_fee = models.DecimalField(max_digits=5, decimal_places=4, default=0.001)
    taker_fee = models.DecimalField(max_digits=5, decimal_places=4, default=0.001)
    
    # Leverage limits
    max_leverage = models.IntegerField(default=125)
    min_leverage = models.IntegerField(default=1)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.symbol} ({self.exchange})"

class PriceHistory(models.Model):
    TIMEFRAMES = [
        ('1m', '1 Minute'),
        ('5m', '5 Minutes'),
        ('15m', '15 Minutes'),
        ('1h', '1 Hour'),
        ('4h', '4 Hours'),
        ('1d', '1 Day'),
    ]
    
    symbol = models.CharField(max_length=20)
    timeframe = models.CharField(max_length=10, choices=TIMEFRAMES)
    open = models.DecimalField(max_digits=20, decimal_places=8)
    high = models.DecimalField(max_digits=20, decimal_places=8)
    low = models.DecimalField(max_digits=20, decimal_places=8)
    close = models.DecimalField(max_digits=20, decimal_places=8)
    volume = models.DecimalField(max_digits=20, decimal_places=2)
    timestamp = models.DateTimeField(db_index=True)
    
    class Meta:
        unique_together = ['symbol', 'timeframe', 'timestamp']
        indexes = [
            models.Index(fields=['symbol', 'timeframe', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.symbol} {self.timeframe} @ {self.timestamp}"

class TechnicalIndicator(models.Model):
    INDICATOR_TYPES = [
        ('RSI', 'RSI'),
        ('MACD', 'MACD'),
        ('MA', 'Moving Average'),
        ('BOLL', 'Bollinger Bands'),
        ('FIB', 'Fibonacci'),
        ('SUP_RES', 'Support/Resistance'),
    ]
    
    symbol = models.CharField(max_length=20)
    timeframe = models.CharField(max_length=10, choices=PriceHistory.TIMEFRAMES)
    indicator_type = models.CharField(max_length=20, choices=INDICATOR_TYPES)
    value = models.JSONField()  # Store indicator values as JSON
    timestamp = models.DateTimeField()
    
    class Meta:
        indexes = [
            models.Index(fields=['symbol', 'indicator_type', '-timestamp']),
        ]

class UserTrade(models.Model):
    TRADE_TYPES = [
        ('LONG', 'Long'),
        ('SHORT', 'Short'),
    ]
    
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('CLOSED', 'Closed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='trades')
    symbol = models.CharField(max_length=20)
    trade_type = models.CharField(max_length=10, choices=TRADE_TYPES)
    
    # Entry
    entry_price = models.DecimalField(max_digits=20, decimal_places=8)
    entry_time = models.DateTimeField(auto_now_add=True)
    
    # Exit
    exit_price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    exit_time = models.DateTimeField(null=True, blank=True)
    
    # Position details
    quantity = models.DecimalField(max_digits=20, decimal_places=8)
    leverage = models.IntegerField(default=1)
    margin = models.DecimalField(max_digits=20, decimal_places=2)
    
    # PnL
    pnl = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    pnl_percentage = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Fees
    fee = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    
    # Reference to signal (if from signal)
    signal = models.ForeignKey('signals.TradingSignal', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Notes
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.symbol} {self.trade_type} @ {self.entry_price}"
    
    def calculate_pnl(self, exit_price):
        if self.trade_type == 'LONG':
            pnl = (exit_price - self.entry_price) * self.quantity
            pnl_percentage = ((exit_price - self.entry_price) / self.entry_price) * 100 * self.leverage
        else:
            pnl = (self.entry_price - exit_price) * self.quantity
            pnl_percentage = ((self.entry_price - exit_price) / self.entry_price) * 100 * self.leverage
        
        return pnl, pnl_percentage

class Watchlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='watchlists')
    name = models.CharField(max_length=100, default='Default')
    symbols = models.JSONField(default=list)  # List of symbols
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'name']
    
    def __str__(self):
        return f"{self.user.username}'s {self.name} Watchlist"

class TradingStrategy(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='strategies')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    # Strategy parameters
    entry_conditions = models.JSONField(default=dict)
    exit_conditions = models.JSONField(default=dict)
    risk_parameters = models.JSONField(default=dict)
    
    # Performance
    total_trades = models.IntegerField(default=0)
    winning_trades = models.IntegerField(default=0)
    total_pnl = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    win_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    is_active = models.BooleanField(default=True)
    is_public = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.name}"
    
    def update_stats(self):
        trades = UserTrade.objects.filter(strategy=self)
        self.total_trades = trades.count()
        self.winning_trades = trades.filter(pnl__gt=0).count()
        if self.total_trades > 0:
            self.win_rate = (self.winning_trades / self.total_trades) * 100
        self.save()