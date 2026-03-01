from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import login, authenticate
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.db import models
from django.db.models import Sum
from django.utils import timezone
from .models import User, UserProfile, AccountActivation  # Add AccountActivation here
from .forms import UserProfileForm, PhoneVerificationForm, WalletAddressForm
from payments.models import Transaction
from social.models import Post
import random

def profile_view(request, username):
    """
    View to display a user's profile
    """
    user = get_object_or_404(User, username=username)
    
    # Ensure user has a profile
    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=user)
    
    context = {
        'profile_user': user,
        'profile': profile,
    }
    return render(request, 'accounts/profile.html', context)

@login_required
def edit_profile(request):
    """
    View to edit the current user's profile
    """
    user = request.user
    
    # Ensure user has a profile
    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('accounts:profile', username=user.username)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserProfileForm(instance=profile)
    
    return render(request, 'accounts/edit_profile.html', {
        'form': form,
        'profile': profile
    })

@login_required
def dashboard(request):
    user = request.user
    
    # Check if account is activated
    if not user.account_activated:
        messages.warning(request, 'Please activate your account to access all features.')
        # Don't redirect, just show warning
    
    # Ensure user has a profile
    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=user)
        messages.info(request, 'Your profile has been created.')
    
    # Check if activation record exists
    activation, created = AccountActivation.objects.get_or_create(
        user=user,
        defaults={'activation_fee': 10.00, 'paid': user.activation_fee_paid}
    )
    
    context = {
        'user': user,
        'profile': profile,
        'activation': activation,
        'total_earnings': user.total_earnings,
        'available_balance': user.available_balance,
        'account_activated': user.account_activated,
        'subscription_active': user.subscription_active,
    }
    return render(request, 'accounts/dashboard.html', context)

@login_required
def verify_phone(request):
    if request.method == 'POST':
        form = PhoneVerificationForm(request.POST)
        if form.is_valid():
            # In production, you would send actual SMS
            phone = form.cleaned_data['phone_number']
            code = random.randint(100000, 999999)
            request.session['verification_code'] = str(code)
            request.session['phone_to_verify'] = phone
            
            # Mock sending SMS (replace with actual SMS service)
            messages.success(request, f'Verification code sent to {phone} (Code: {code})')
            return redirect('accounts:verify_phone_confirm')
    else:
        form = PhoneVerificationForm()
    
    return render(request, 'accounts/verify_phone.html', {'form': form})

@login_required
def verify_phone_confirm(request):
    if request.method == 'POST':
        entered_code = request.POST.get('code')
        stored_code = request.session.get('verification_code')
        
        if entered_code == stored_code:
            request.user.phone_verified = True
            request.user.phone_number = request.session.get('phone_to_verify')
            request.user.save()
            messages.success(request, 'Phone verified successfully!')
            return redirect('accounts:dashboard')
        else:
            messages.error(request, 'Invalid verification code')
    
    return render(request, 'accounts/verify_phone_confirm.html')
@login_required
def wallet_settings(request):
    if request.method == 'POST':
        form = WalletAddressForm(request.POST)
        if form.is_valid():
            request.user.usdt_wallet = form.cleaned_data['usdt_wallet']
            request.user.usdc_wallet = form.cleaned_data['usdc_wallet']
            request.user.save()
            messages.success(request, 'Wallet addresses updated!')
            return redirect('accounts:dashboard')
    else:
        form = WalletAddressForm(initial={
            'usdt_wallet': request.user.usdt_wallet,
            'usdc_wallet': request.user.usdc_wallet,
        })
    
    # Get user's posts with earnings info
    from social.models import Post
    my_posts = Post.objects.filter(user=request.user).order_by('-created_at')[:10]
    
    # Calculate pending earnings from posts that haven't been paid yet
    pending_earnings = 0
    total_posts_earnings = 0
    
    for post in my_posts:
        if post.reward_paid:
            total_posts_earnings += post.reward_amount
        elif not post.reward_paid and post.views >= 300:
            pending_earnings += post.earnings
    
    # Get recent earnings transactions - using transaction_type='EARNING'
    from payments.models import Transaction
    recent_earnings = Transaction.objects.filter(
        user=request.user,
        transaction_type='EARNING'
    ).order_by('-created_at')[:5]
    
    # Calculate earnings by category using the new earning_category field
    posts_earnings = Transaction.objects.filter(
        user=request.user,
        transaction_type='EARNING',
        earning_category='POST'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    trading_earnings = Transaction.objects.filter(
        user=request.user,
        transaction_type='EARNING',
        earning_category='TRADING'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    referral_earnings = Transaction.objects.filter(
        user=request.user,
        transaction_type='EARNING',
        earning_category='REFERRAL'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    tip_earnings = Transaction.objects.filter(
        user=request.user,
        transaction_type='EARNING',
        earning_category='TIP'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    signal_earnings = Transaction.objects.filter(
        user=request.user,
        transaction_type='EARNING',
        earning_category='SIGNAL'
    ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    context = {
        'form': form,
        'my_posts': my_posts,
        'pending_earnings': pending_earnings,
        'recent_earnings': recent_earnings,
        'posts_earnings': float(posts_earnings),
        'trading_earnings': float(trading_earnings),
        'referral_earnings': float(referral_earnings),
        'tip_earnings': float(tip_earnings),
        'signal_earnings': float(signal_earnings),
    }
    return render(request, 'accounts/wallet_settings.html', context)

@login_required
def referral_program(request):
    referrals = User.objects.filter(referred_by=request.user)
    context = {
        'referral_code': request.user.referral_code,
        'referrals': referrals,
        'referral_count': referrals.count(),
        'referral_earnings': sum(ref.total_earnings for ref in referrals if ref.activation_fee_paid)
    }
    return render(request, 'accounts/referral_program.html', context)

@login_required
@csrf_exempt
def update_earnings(request):
    if request.method == 'POST':
        # This would be called when user earns money
        amount = float(request.POST.get('amount', 0))
        request.user.total_earnings += amount
        request.user.available_balance += amount
        request.user.save()
        return JsonResponse({'success': True, 'new_balance': request.user.available_balance})
    return JsonResponse({'success': False, 'error': 'Invalid method'})


@login_required
def activation_required(request):
    """Middleware-like view to check if account is activated"""
    if request.user.account_activated:
        return redirect('accounts:dashboard')
    
    # Check if there's a pending activation record
    activation, created = AccountActivation.objects.get_or_create(
        user=request.user,
        defaults={'activation_fee': 10.00, 'paid': False}
    )
    
    context = {
        'activation': activation,
        'user_balance': request.user.available_balance
    }
    return render(request, 'accounts/activation_required.html', context)

@login_required
def activate_account(request):
    """Handle account activation payment"""
    # Check if already activated
    if request.user.account_activated:
        messages.info(request, 'Your account is already activated!')
        return redirect('accounts:dashboard')
    
    # Get or create activation record
    activation, created = AccountActivation.objects.get_or_create(
        user=request.user,
        defaults={'activation_fee': 10.00, 'paid': False}
    )
    
    # If already paid but not activated (shouldn't happen, but just in case)
    if activation.paid and not request.user.account_activated:
        request.user.account_activated = True
        request.user.activation_fee_paid = True
        request.user.save()
        messages.success(request, 'Your account has been activated!')
        return redirect('accounts:dashboard')
    
    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')
        
        if payment_method == 'BALANCE':
            # Check if user has sufficient balance
            if request.user.available_balance >= activation.activation_fee:
                # Deduct from balance
                request.user.available_balance -= activation.activation_fee
                request.user.save()
                
                # Mark as paid
                activation.paid = True
                activation.paid_at = timezone.now()
                activation.payment_method = 'BALANCE'
                activation.transaction_id = f"ACT_{request.user.id}_{timezone.now().timestamp()}"
                activation.save()
                
                # Activate user
                request.user.account_activated = True
                request.user.activation_fee_paid = True
                request.user.save()
                
                # Create transaction record
                Transaction.objects.create(
                    user=request.user,
                    transaction_type='ACTIVATION_FEE',
                    amount=activation.activation_fee,
                    currency='USDT',
                    status='COMPLETED',
                    description='Account activation fee',
                    payment_reference=activation.transaction_id
                )
                
                messages.success(request, 'Your account has been activated successfully!')
                return redirect('accounts:dashboard')
            else:
                messages.error(request, f'Insufficient balance. You need ${activation.activation_fee} but have ${request.user.available_balance}.')
                return redirect('payments:deposit')
        
        elif payment_method == 'MPESA':
            # Store activation intent in session
            request.session['pending_activation'] = {
                'amount': float(activation.activation_fee),
                'type': 'activation'
            }
            # Redirect to M-Pesa payment
            return redirect('payments:mpesa_payment', amount=activation.activation_fee)
        
        elif payment_method == 'PAYPAL':
            # Store activation intent in session
            request.session['pending_activation'] = {
                'amount': float(activation.activation_fee),
                'type': 'activation'
            }
            # Redirect to PayPal payment
            return redirect('payments:paypal_payment', amount=activation.activation_fee)
    
    # GET request - show activation page
    context = {
        'activation': activation,
        'user_balance': request.user.available_balance
    }
    return render(request, 'accounts/activate_account.html', context)

@login_required
def activation_success(request):
    """Callback for successful activation payment"""
    # Check if there's a pending activation in session
    pending = request.session.get('pending_activation')
    if pending and pending.get('type') == 'activation':
        # Get activation record
        activation = AccountActivation.objects.get(user=request.user)
        
        # Mark as paid
        activation.paid = True
        activation.paid_at = timezone.now()
        activation.save()
        
        # Activate user
        request.user.account_activated = True
        request.user.activation_fee_paid = True
        request.user.save()
        
        # Clear session
        del request.session['pending_activation']
        
        messages.success(request, 'Your account has been activated successfully!')
    
    return redirect('accounts:dashboard')

@login_required
def activation_cancel(request):
    """Handle cancelled activation payment"""
    messages.warning(request, 'Account activation was cancelled.')
    return redirect('accounts:activation_required')
