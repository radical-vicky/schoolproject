from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from allauth.account.forms import SignupForm
from .models import User, UserProfile

class CustomSignupForm(SignupForm):
    phone_number = forms.CharField(max_length=15, required=True)
    
    def save(self, request):
        user = super().save(request)
        user.phone_number = self.cleaned_data['phone_number']
        user.save()
        
        # Create profile
        UserProfile.objects.create(user=user)
        
        # Generate referral code
        import random
        import string
        user.referral_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        user.save()
        
        return user

class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'phone_number', 'usdt_wallet', 'usdc_wallet')

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = (
            'profile_picture', 'bio', 'date_of_birth', 'country', 'city',
            'twitter', 'telegram', 'discord', 'mpesa_phone',
            'bank_name', 'bank_account_name', 'bank_account_number'
        )
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'bio': forms.Textarea(attrs={'rows': 4}),
        }

class PhoneVerificationForm(forms.Form):
    phone_number = forms.CharField(max_length=15, required=True)
    verification_code = forms.CharField(max_length=6, required=False)

class WalletAddressForm(forms.Form):
    usdt_wallet = forms.CharField(max_length=255, required=False)
    usdc_wallet = forms.CharField(max_length=255, required=False)