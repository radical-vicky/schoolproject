from django import forms
from .models import UserTrade, Watchlist, TradingStrategy, TradingPair
from decimal import Decimal

class UserTradeForm(forms.ModelForm):
    class Meta:
        model = UserTrade
        fields = ['symbol', 'trade_type', 'entry_price', 'quantity', 'leverage', 'margin', 'notes', 'signal']
        widgets = {
            'symbol': forms.Select(attrs={'class': 'form-control'}),
            'trade_type': forms.Select(attrs={'class': 'form-control'}),
            'entry_price': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.000001',
                'placeholder': '0.00'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.000001',
                'placeholder': '0.00'
            }),
            'leverage': forms.NumberInput(attrs={
                'class': 'form-control', 
                'min': '1', 
                'max': '125', 
                'value': '1'
            }),
            'margin': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.01',
                'placeholder': '100.00'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3,
                'placeholder': 'Add any notes about this trade...'
            }),
            'signal': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['signal'].required = False
        self.fields['notes'].required = False
        
        # Add help text
        self.fields['leverage'].help_text = "Leverage from 1x to 125x"
        self.fields['margin'].help_text = "Margin amount in USDT"
    
    def clean(self):
        cleaned_data = super().clean()
        entry_price = cleaned_data.get('entry_price')
        quantity = cleaned_data.get('quantity')
        leverage = cleaned_data.get('leverage')
        margin = cleaned_data.get('margin')
        
        # Validate that quantity * entry_price ≈ margin * leverage
        if entry_price and quantity and margin and leverage:
            position_value = float(entry_price) * float(quantity)
            expected_value = float(margin) * float(leverage)
            
            # Allow 1% tolerance for rounding differences
            if abs(position_value - expected_value) > (expected_value * 0.01):
                raise forms.ValidationError(
                    f"Position value (${position_value:.2f}) does not match "
                    f"margin * leverage (${expected_value:.2f})"
                )
        
        return cleaned_data

class CloseTradeForm(forms.Form):
    exit_price = forms.DecimalField(
        max_digits=20, 
        decimal_places=8,
        widget=forms.NumberInput(attrs={
            'class': 'form-control', 
            'step': '0.000001',
            'placeholder': '0.00'
        })
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 2,
            'placeholder': 'Add closing notes...'
        })
    )
    
    def clean_exit_price(self):
        exit_price = self.cleaned_data.get('exit_price')
        if exit_price <= 0:
            raise forms.ValidationError("Exit price must be greater than 0")
        return exit_price

class WatchlistForm(forms.ModelForm):
    class Meta:
        model = Watchlist
        fields = ['name', 'symbols']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., My Favorite Coins'
            }),
            'symbols': forms.SelectMultiple(attrs={
                'class': 'form-control', 
                'size': '10'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # You might want to populate symbols from TradingPair or TradingSignal
        self.fields['symbols'].choices = [
            ('BTCUSDT', 'BTC/USDT'),
            ('ETHUSDT', 'ETH/USDT'),
            ('BNBUSDT', 'BNB/USDT'),
            ('SOLUSDT', 'SOL/USDT'),
            ('ADAUSDT', 'ADA/USDT'),
            ('DOTUSDT', 'DOT/USDT'),
            ('LINKUSDT', 'LINK/USDT'),
            ('AVAXUSDT', 'AVAX/USDT'),
            ('MATICUSDT', 'MATIC/USDT'),
            ('ATOMUSDT', 'ATOM/USDT'),
        ]

class TradingStrategyForm(forms.ModelForm):
    class Meta:
        model = TradingStrategy
        fields = ['name', 'description', 'entry_conditions', 'exit_conditions', 'risk_parameters', 'is_public']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., RSI Divergence Strategy'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 4,
                'placeholder': 'Describe your strategy...'
            }),
            'entry_conditions': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 4,
                'placeholder': '''JSON format example:
{
    "rsi": {"max": 30, "min": 0},
    "macd": {"cross": "above"},
    "volume": {"multiplier": 1.5}
}'''
            }),
            'exit_conditions': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 4,
                'placeholder': '''JSON format example:
{
    "rsi": {"min": 70},
    "profit_target": 20,
    "trailing_stop": 5
}'''
            }),
            'risk_parameters': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 4,
                'placeholder': '''JSON format example:
{
    "max_risk_per_trade": 2,
    "max_daily_trades": 5,
    "stop_loss_percentage": 3
}'''
            }),
        }
    
    def clean_entry_conditions(self):
        data = self.cleaned_data.get('entry_conditions')
        if data:
            try:
                import json
                if isinstance(data, str):
                    return json.loads(data)
            except json.JSONDecodeError:
                raise forms.ValidationError("Invalid JSON format for entry conditions")
        return data
    
    def clean_exit_conditions(self):
        data = self.cleaned_data.get('exit_conditions')
        if data:
            try:
                import json
                if isinstance(data, str):
                    return json.loads(data)
            except json.JSONDecodeError:
                raise forms.ValidationError("Invalid JSON format for exit conditions")
        return data
    
    def clean_risk_parameters(self):
        data = self.cleaned_data.get('risk_parameters')
        if data:
            try:
                import json
                if isinstance(data, str):
                    return json.loads(data)
            except json.JSONDecodeError:
                raise forms.ValidationError("Invalid JSON format for risk parameters")
        return data

class BacktestForm(forms.Form):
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
    
    symbol = forms.ChoiceField(
        choices=[
            ('BTCUSDT', 'BTC/USDT'),
            ('ETHUSDT', 'ETH/USDT'),
            ('BNBUSDT', 'BNB/USDT'),
            ('SOLUSDT', 'SOL/USDT'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    timeframe = forms.ChoiceField(
        choices=TIMEFRAMES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    start_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local', 
            'class': 'form-control'
        })
    )
    end_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local', 
            'class': 'form-control'
        })
    )
    initial_capital = forms.DecimalField(
        max_digits=20, 
        decimal_places=2, 
        initial=1000,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'placeholder': '1000.00'
        })
    )
    
    # Strategy parameters (can be JSON)
    strategy_params = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': '''Strategy parameters in JSON format:
{
    "entry_rsi_max": 30,
    "exit_rsi_min": 70,
    "use_macd": true
}'''
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise forms.ValidationError("End date must be after start date")
        
        return cleaned_data
    
    def clean_strategy_params(self):
        data = self.cleaned_data.get('strategy_params')
        if data:
            try:
                import json
                return json.loads(data)
            except json.JSONDecodeError:
                raise forms.ValidationError("Invalid JSON format for strategy parameters")
        return {}

class PositionSizeCalculatorForm(forms.Form):
    account_balance = forms.DecimalField(
        max_digits=20, 
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'placeholder': '10000.00'
        })
    )
    risk_percentage = forms.DecimalField(
        max_digits=5, 
        decimal_places=2,
        initial=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.1',
            'placeholder': '2.0'
        })
    )
    entry_price = forms.DecimalField(
        max_digits=20, 
        decimal_places=8,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.000001',
            'placeholder': '0.00'
        })
    )
    stop_loss_price = forms.DecimalField(
        max_digits=20, 
        decimal_places=8,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.000001',
            'placeholder': '0.00'
        })
    )
    position_type = forms.ChoiceField(
        choices=[('LONG', 'Long'), ('SHORT', 'Short')],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        entry_price = cleaned_data.get('entry_price')
        stop_loss = cleaned_data.get('stop_loss_price')
        position_type = cleaned_data.get('position_type')
        
        if entry_price and stop_loss:
            if position_type == 'LONG' and stop_loss >= entry_price:
                raise forms.ValidationError("For LONG positions, stop loss must be below entry price")
            elif position_type == 'SHORT' and stop_loss <= entry_price:
                raise forms.ValidationError("For SHORT positions, stop loss must be above entry price")
        
        return cleaned_data

class TradingPairForm(forms.ModelForm):
    class Meta:
        model = TradingPair
        fields = ['symbol', 'base_asset', 'quote_asset', 'exchange', 'min_qty', 'max_qty', 
                 'tick_size', 'maker_fee', 'taker_fee', 'max_leverage', 'min_leverage', 'is_active']
        widgets = {
            'symbol': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'BTCUSDT'}),
            'base_asset': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'BTC'}),
            'quote_asset': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'USDT'}),
            'exchange': forms.Select(attrs={'class': 'form-control'}),
            'min_qty': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.00000001'}),
            'max_qty': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.00000001'}),
            'tick_size': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.00000001'}),
            'maker_fee': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'taker_fee': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'max_leverage': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '125'}),
            'min_leverage': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }

class TechnicalAnalysisForm(forms.Form):
    INDICATORS = [
        ('rsi', 'RSI'),
        ('macd', 'MACD'),
        ('ma', 'Moving Average'),
        ('bollinger', 'Bollinger Bands'),
        ('fibonacci', 'Fibonacci'),
        ('support_resistance', 'Support/Resistance'),
    ]
    
    symbol = forms.ChoiceField(
        choices=[
            ('BTCUSDT', 'BTC/USDT'),
            ('ETHUSDT', 'ETH/USDT'),
            ('BNBUSDT', 'BNB/USDT'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    timeframe = forms.ChoiceField(
        choices=BacktestForm.TIMEFRAMES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    indicators = forms.MultipleChoiceField(
        choices=INDICATORS,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        required=False
    )
    
    # Indicator parameters
    rsi_period = forms.IntegerField(
        initial=14,
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '14'})
    )
    ma_period = forms.IntegerField(
        initial=20,
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '20'})
    )
    bb_period = forms.IntegerField(
        initial=20,
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '20'})
    )
    bb_std = forms.FloatField(
        initial=2.0,
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': '2.0'})
    )