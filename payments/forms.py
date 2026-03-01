from django import forms
from .models import PaymentMethod, DepositRequest, WithdrawalRequest, Transaction
from django.core.validators import MinValueValidator
from decimal import Decimal

class PaymentMethodForm(forms.ModelForm):
    class Meta:
        model = PaymentMethod
        fields = [
            'method_type', 'mpesa_phone', 'paypal_email',
            'crypto_address', 'crypto_network',
            'bank_name', 'bank_account_name', 'bank_account_number',
            'bank_swift_code', 'bank_branch', 'bank_branch_code'
        ]
        widgets = {
            'method_type': forms.Select(attrs={'class': 'form-control', 'id': 'method_type'}),
            'mpesa_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '0712345678',
                'data-method': 'MPESA'
            }),
            'paypal_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'email@example.com',
                'data-method': 'PAYPAL'
            }),
            'crypto_address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '0x...',
                'data-method': 'CRYPTO'
            }),
            'crypto_network': forms.Select(attrs={
                'class': 'form-control',
                'data-method': 'CRYPTO'
            }),
            'bank_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Equity Bank',
                'data-method': 'BANK'
            }),
            'bank_account_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'John Doe',
                'data-method': 'BANK'
            }),
            'bank_account_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '1234567890',
                'data-method': 'BANK'
            }),
            'bank_swift_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'EQBLKENA',
                'data-method': 'BANK'
            }),
            'bank_branch': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Main Branch',
                'data-method': 'BANK'
            }),
            'bank_branch_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '001',
                'data-method': 'BANK'
            }),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        method_type = cleaned_data.get('method_type')
        
        if method_type == 'MPESA' and not cleaned_data.get('mpesa_phone'):
            raise forms.ValidationError('M-Pesa phone number is required')
        
        if method_type == 'PAYPAL' and not cleaned_data.get('paypal_email'):
            raise forms.ValidationError('PayPal email is required')
        
        if method_type == 'CRYPTO':
            if not cleaned_data.get('crypto_address'):
                raise forms.ValidationError('Crypto address is required')
            if not cleaned_data.get('crypto_network'):
                raise forms.ValidationError('Crypto network is required')
        
        if method_type == 'BANK':
            required_fields = ['bank_name', 'bank_account_name', 'bank_account_number']
            for field in required_fields:
                if not cleaned_data.get(field):
                    raise forms.ValidationError(f'{field.replace("_", " ").title()} is required')
        
        return cleaned_data

class DepositForm(forms.Form):
    METHOD_CHOICES = [
        ('MPESA', 'M-Pesa'),
        ('PAYPAL', 'PayPal'),
        ('CRYPTO', 'Cryptocurrency'),
        ('BANK', 'Bank Transfer'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('KES', 'KES'),
        ('USDT', 'USDT'),
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
    ]
    
    method = forms.ChoiceField(choices=METHOD_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    amount = forms.DecimalField(
        max_digits=20, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('10.00'))],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    currency = forms.ChoiceField(
        choices=CURRENCY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    # M-Pesa specific
    mpesa_phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0712345678'})
    )
    
    # PayPal specific
    paypal_email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'})
    )
    
    # Crypto specific
    crypto_address = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your wallet address'})
    )
    crypto_network = forms.ChoiceField(
        choices=PaymentMethod.CRYPTO_NETWORKS,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    # Bank specific
    bank_slip = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'})
    )
    bank_reference = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Transaction reference'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        method = cleaned_data.get('method')
        
        if method == 'MPESA' and not cleaned_data.get('mpesa_phone'):
            raise forms.ValidationError('M-Pesa phone number is required')
        
        if method == 'PAYPAL' and not cleaned_data.get('paypal_email'):
            raise forms.ValidationError('PayPal email is required')
        
        if method == 'CRYPTO':
            if not cleaned_data.get('crypto_address'):
                raise forms.ValidationError('Crypto address is required')
            if not cleaned_data.get('crypto_network'):
                raise forms.ValidationError('Crypto network is required')
        
        if method == 'BANK' and not cleaned_data.get('bank_slip'):
            raise forms.ValidationError('Bank slip image is required')
        
        return cleaned_data

class WithdrawalForm(forms.Form):
    METHOD_CHOICES = [
        ('MPESA', 'M-Pesa'),
        ('PAYPAL', 'PayPal'),
        ('CRYPTO', 'Cryptocurrency'),
        ('BANK', 'Bank Transfer'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('KES', 'KES'),
        ('USDT', 'USDT'),
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
    ]
    
    method = forms.ChoiceField(choices=METHOD_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    amount = forms.DecimalField(
        max_digits=20, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('10.00'))],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    currency = forms.ChoiceField(
        choices=CURRENCY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    # M-Pesa specific
    mpesa_phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0712345678'})
    )
    
    # PayPal specific
    paypal_email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'})
    )
    
    # Crypto specific
    crypto_address = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter destination wallet address'})
    )
    crypto_network = forms.ChoiceField(
        choices=PaymentMethod.CRYPTO_NETWORKS,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    # Bank specific
    bank_name = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Bank name'})
    )
    bank_account_name = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Account name'})
    )
    bank_account_number = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Account number'})
    )
    bank_swift_code = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'SWIFT code'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        method = cleaned_data.get('method')
        
        if method == 'MPESA' and not cleaned_data.get('mpesa_phone'):
            raise forms.ValidationError('M-Pesa phone number is required')
        
        if method == 'PAYPAL' and not cleaned_data.get('paypal_email'):
            raise forms.ValidationError('PayPal email is required')
        
        if method == 'CRYPTO':
            if not cleaned_data.get('crypto_address'):
                raise forms.ValidationError('Crypto address is required')
            if not cleaned_data.get('crypto_network'):
                raise forms.ValidationError('Crypto network is required')
        
        if method == 'BANK':
            required_fields = ['bank_name', 'bank_account_name', 'bank_account_number']
            for field in required_fields:
                if not cleaned_data.get(field):
                    raise forms.ValidationError(f'{field.replace("_", " ").title()} is required')
        
        return cleaned_data

class ConversionForm(forms.Form):
    CURRENCY_CHOICES = [
        ('USD', 'USD'),
        ('KES', 'KES'),
        ('USDT', 'USDT'),
        ('USDC', 'USDC'),
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
    ]
    
    from_currency = forms.ChoiceField(
        choices=CURRENCY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    to_currency = forms.ChoiceField(
        choices=CURRENCY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    amount = forms.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        from_curr = cleaned_data.get('from_currency')
        to_curr = cleaned_data.get('to_currency')
        
        if from_curr == to_curr:
            raise forms.ValidationError('Cannot convert to the same currency')
        
        return cleaned_data

class DateRangeForm(forms.Form):
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError('End date must be after start date')
        
        return cleaned_data