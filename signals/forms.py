from django import forms
from .models import TradingSignal, SignalComment, SignalAlert
from django.core.validators import MinValueValidator, MaxValueValidator

class TradingSignalForm(forms.ModelForm):
    class Meta:
        model = TradingSignal
        fields = [
            'symbol', 'position_type', 'timeframe', 'entry_min', 'entry_max',
            'tp1', 'tp2', 'tp3', 'stop_loss', 'leverage', 'recommended_margin',
            'signal_strength', 'analysis', 'chart_image', 'expires_at'
        ]
        widgets = {
            'symbol': forms.Select(attrs={'class': 'form-control'}),
            'position_type': forms.Select(attrs={'class': 'form-control'}),
            'timeframe': forms.Select(attrs={'class': 'form-control'}),
            'entry_min': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.000001', 
                'placeholder': '0.00'
            }),
            'entry_max': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.000001', 
                'placeholder': '0.00 (optional)'
            }),
            'tp1': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.000001', 
                'placeholder': '0.00'
            }),
            'tp2': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.000001', 
                'placeholder': '0.00 (optional)'
            }),
            'tp3': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.000001', 
                'placeholder': '0.00 (optional)'
            }),
            'stop_loss': forms.NumberInput(attrs={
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
            'recommended_margin': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.01', 
                'placeholder': '100.00'
            }),
            'signal_strength': forms.Select(attrs={'class': 'form-control'}),
            'analysis': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 5, 
                'placeholder': 'Enter your technical and fundamental analysis here...'
            }),
            'chart_image': forms.FileInput(attrs={'class': 'form-control'}),
            'expires_at': forms.DateTimeInput(attrs={
                'class': 'form-control', 
                'type': 'datetime-local'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make certain fields optional
        self.fields['entry_max'].required = False
        self.fields['tp2'].required = False
        self.fields['tp3'].required = False
        self.fields['chart_image'].required = False
        self.fields['analysis'].required = False
        self.fields['expires_at'].required = False
        
        # Add help text
        self.fields['leverage'].help_text = "Leverage from 1x to 125x"
        self.fields['recommended_margin'].help_text = "Minimum recommended margin in USDT"
        self.fields['signal_strength'].help_text = "Rate the confidence level of this signal (1 = Low, 5 = High)"
    
    def clean(self):
        cleaned_data = super().clean()
        entry_min = cleaned_data.get('entry_min')
        entry_max = cleaned_data.get('entry_max')
        tp1 = cleaned_data.get('tp1')
        tp2 = cleaned_data.get('tp2')
        tp3 = cleaned_data.get('tp3')
        stop_loss = cleaned_data.get('stop_loss')
        position_type = cleaned_data.get('position_type')
        leverage = cleaned_data.get('leverage')
        
        # Validate entry range
        if entry_max and entry_max <= entry_min:
            raise forms.ValidationError("Entry max must be greater than entry min")
        
        # Validate TP levels are in correct order
        if tp2 and tp2 <= tp1:
            raise forms.ValidationError("TP2 must be greater than TP1")
        if tp3 and tp3 <= tp2:
            raise forms.ValidationError("TP3 must be greater than TP2")
        
        # Validate based on position type
        if position_type == 'LONG':
            if tp1 <= entry_min:
                raise forms.ValidationError("For LONG positions, TP1 must be above entry price")
            if stop_loss >= entry_min:
                raise forms.ValidationError("For LONG positions, stop loss must be below entry price")
            if tp2 and tp2 <= tp1:
                raise forms.ValidationError("For LONG positions, TP2 must be above TP1")
            if tp3 and tp3 <= tp2:
                raise forms.ValidationError("For LONG positions, TP3 must be above TP2")
        else:  # SHORT
            if tp1 >= entry_min:
                raise forms.ValidationError("For SHORT positions, TP1 must be below entry price")
            if stop_loss <= entry_min:
                raise forms.ValidationError("For SHORT positions, stop loss must be above entry price")
            if tp2 and tp2 >= tp1:
                raise forms.ValidationError("For SHORT positions, TP2 must be below TP1")
            if tp3 and tp3 >= tp2:
                raise forms.ValidationError("For SHORT positions, TP3 must be below TP2")
        
        # Validate leverage
        if leverage < 1 or leverage > 125:
            raise forms.ValidationError("Leverage must be between 1x and 125x")
        
        # Calculate and validate risk/reward ratio
        try:
            if position_type == 'LONG':
                risk = float(entry_min) - float(stop_loss)
                reward = float(tp1) - float(entry_min)
            else:
                risk = float(stop_loss) - float(entry_min)
                reward = float(entry_min) - float(tp1)
            
            if risk <= 0:
                raise forms.ValidationError("Invalid risk calculation")
            
            rrr = reward / risk
            if rrr < 1.5:
                raise forms.ValidationError(
                    f"Risk/Reward ratio is too low: 1:{rrr:.2f}. Minimum recommended is 1:1.5"
                )
        except (TypeError, ZeroDivisionError):
            pass
        
        return cleaned_data
class SignalCommentForm(forms.ModelForm):
    class Meta:
        model = SignalComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Write your comment...'
            }),
        }
        
        

class SignalAlertForm(forms.ModelForm):
    class Meta:
        model = SignalAlert
        fields = ['symbol', 'price', 'condition']
        widgets = {
            'symbol': forms.Select(attrs={'class': 'form-control'}),
            'price': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.000001',
                'placeholder': '0.00'
            }),
            'condition': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price <= 0:
            raise forms.ValidationError("Price must be greater than 0")
        return price

class SignalSearchForm(forms.Form):
    symbol = forms.ChoiceField(
        choices=[('', 'All Symbols')] + TradingSignal.SYMBOLS,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    position_type = forms.ChoiceField(
        choices=[('', 'All Types')] + TradingSignal.POSITION_TYPES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    timeframe = forms.ChoiceField(
        choices=[('', 'All Timeframes')] + TradingSignal.TIMEFRAMES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    status = forms.ChoiceField(
        choices=[('', 'All Status')] + TradingSignal.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    min_strength = forms.IntegerField(
        min_value=1, 
        max_value=5, 
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Min strength (1-5)'
        })
    )
    sort_by = forms.ChoiceField(
        choices=[
            ('-created_at', 'Latest'),
            ('-views', 'Most Viewed'),
            ('-likes', 'Most Liked'),
            ('-signal_strength', 'Highest Strength'),
        ],
        required=False,
        initial='-created_at',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

class SignalUpdateStatusForm(forms.Form):
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('TP1_HIT', 'TP1 Hit'),
        ('TP2_HIT', 'TP2 Hit'),
        ('TP3_HIT', 'TP3 Hit'),
        ('SL_HIT', 'Stop Loss Hit'),
        ('EXPIRED', 'Expired'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    hit_price = forms.DecimalField(
        max_digits=20, 
        decimal_places=8, 
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control', 
            'step': '0.000001',
            'placeholder': 'Price at which target/stop was hit'
        })
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 3,
            'placeholder': 'Additional notes about the status change'
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        hit_price = cleaned_data.get('hit_price')
        
        if status in ['TP1_HIT', 'TP2_HIT', 'TP3_HIT', 'SL_HIT'] and not hit_price:
            raise forms.ValidationError("Hit price is required when target or stop loss is hit")
        
        return cleaned_data

class SignalBatchCreateForm(forms.Form):
    signals_data = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 10,
            'placeholder': '''Paste multiple signals in format:
BTCUSDT,LONG,50000,51000,49000,10,100
ETHUSDT,SHORT,3000,2900,3100,5,50'''
        })
    )
    
    def clean_signals_data(self):
        data = self.cleaned_data['signals_data']
        lines = data.strip().split('\n')
        valid_signals = []
        errors = []
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            parts = line.split(',')
            if len(parts) < 7:
                errors.append(f"Line {i}: Invalid format. Expected at least 7 fields")
                continue
            
            try:
                signal = {
                    'symbol': parts[0].strip(),
                    'position_type': parts[1].strip(),
                    'entry_min': float(parts[2].strip()),
                    'tp1': float(parts[3].strip()),
                    'stop_loss': float(parts[4].strip()),
                    'leverage': int(parts[5].strip()),
                    'recommended_margin': float(parts[6].strip()),
                }
                
                # Optional fields
                if len(parts) > 7:
                    signal['entry_max'] = float(parts[7].strip())
                if len(parts) > 8:
                    signal['tp2'] = float(parts[8].strip())
                if len(parts) > 9:
                    signal['tp3'] = float(parts[9].strip())
                if len(parts) > 10:
                    signal['timeframe'] = parts[10].strip()
                
                valid_signals.append(signal)
            except ValueError as e:
                errors.append(f"Line {i}: Invalid number format - {str(e)}")
        
        if errors:
            raise forms.ValidationError("\n".join(errors))
        
        return valid_signals