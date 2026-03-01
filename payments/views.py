from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.utils import timezone
from django.db.models.functions import TruncMonth
from .models import Transaction, DepositRequest, WithdrawalRequest, PaymentMethod, AdminRevenue, UserSubscription, SubscriptionPlan, WithdrawalFee
from .forms import DepositForm, WithdrawalForm, PaymentMethodForm, DateRangeForm
from accounts.models import User
import random
import string

@login_required
def deposit_view(request):
    """View for depositing funds"""
    recent_deposits = DepositRequest.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]
    
    if request.method == 'POST':
        form = DepositForm(request.POST, request.FILES)
        if form.is_valid():
            # Process deposit based on method
            method = form.cleaned_data['method']
            amount = form.cleaned_data['amount']
            currency = form.cleaned_data['currency']
            
            # Create deposit request
            deposit = DepositRequest.objects.create(
                user=request.user,
                amount=amount,
                currency=currency,
                method=method,
                status='PENDING'
            )
            
            # Add method-specific details
            if method == 'MPESA':
                deposit.mpesa_phone = form.cleaned_data['mpesa_phone']
            elif method == 'PAYPAL':
                deposit.paypal_email = form.cleaned_data['paypal_email']
            elif method == 'CRYPTO':
                deposit.crypto_address = form.cleaned_data['crypto_address']
                deposit.crypto_network = form.cleaned_data['crypto_network']
            elif method == 'BANK':
                deposit.bank_slip = form.cleaned_data['bank_slip']
                deposit.bank_reference = form.cleaned_data['bank_reference']
            
            deposit.save()
            
            messages.success(request, f'Deposit request created! Please complete the payment.')
            return redirect('payments:deposit')
    else:
        form = DepositForm()
    
    context = {
        'form': form,
        'recent_deposits': recent_deposits
    }
    return render(request, 'payments/deposit.html', context)

@login_required
def withdraw_view(request):
    """View for withdrawing funds"""
    recent_withdrawals = WithdrawalRequest.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]
    
    # Get withdrawal fees
    withdrawal_fees = WithdrawalFee.objects.filter(is_active=True)
    fee_dict = {fee.method: fee for fee in withdrawal_fees}
    
    if request.method == 'POST':
        form = WithdrawalForm(request.POST)
        if form.is_valid():
            method = form.cleaned_data['method']
            amount = form.cleaned_data['amount']
            currency = form.cleaned_data['currency']
            
            # Get fee for this method
            fee_config = fee_dict.get(method)
            if fee_config:
                fee = (amount * (fee_config.percentage / 100)) + fee_config.fixed_fee
            else:
                fee = amount * 0.01  # Default 1% fee
            
            net_amount = amount - fee
            
            # Check if user has sufficient balance
            if request.user.available_balance < amount:
                messages.error(request, 'Insufficient balance!')
                return redirect('payments:withdraw')
            
            # Check minimum amount
            if fee_config and amount < fee_config.min_amount:
                messages.error(request, f'Minimum withdrawal amount is ${fee_config.min_amount}')
                return redirect('payments:withdraw')
            
            # Create withdrawal request
            withdrawal = WithdrawalRequest.objects.create(
                user=request.user,
                amount=amount,
                currency=currency,
                method=method,
                fee=fee,
                net_amount=net_amount,
                status='PENDING'
            )
            
            # Add method-specific details
            if method == 'MPESA':
                withdrawal.mpesa_phone = form.cleaned_data['mpesa_phone']
            elif method == 'PAYPAL':
                withdrawal.paypal_email = form.cleaned_data['paypal_email']
            elif method == 'CRYPTO':
                withdrawal.crypto_address = form.cleaned_data['crypto_address']
                withdrawal.crypto_network = form.cleaned_data['crypto_network']
            elif method == 'BANK':
                withdrawal.bank_name = form.cleaned_data['bank_name']
                withdrawal.bank_account_name = form.cleaned_data['bank_account_name']
                withdrawal.bank_account_number = form.cleaned_data['bank_account_number']
                withdrawal.bank_swift_code = form.cleaned_data.get('bank_swift_code', '')
            
            withdrawal.save()
            
            # Reserve the funds
            request.user.available_balance -= amount
            request.user.save()
            
            messages.success(request, f'Withdrawal request submitted! Net amount: ${net_amount:.2f}')
            return redirect('payments:withdraw')
    else:
        form = WithdrawalForm()
    
    context = {
        'form': form,
        'recent_withdrawals': recent_withdrawals,
        'available_balance': request.user.available_balance,
        'withdrawal_fees': withdrawal_fees
    }
    return render(request, 'payments/withdraw.html', context)

@login_required
def transaction_history(request):
    """View transaction history"""
    transactions = Transaction.objects.filter(user=request.user).order_by('-created_at')
    
    # Calculate totals
    total_deposits = transactions.filter(
        transaction_type='DEPOSIT',
        status='COMPLETED'
    ).aggregate(total=Sum('amount'))['amount__sum'] or 0
    
    total_withdrawals = transactions.filter(
        transaction_type='WITHDRAWAL',
        status='COMPLETED'
    ).aggregate(total=Sum('amount'))['amount__sum'] or 0
    
    # Filtering
    transaction_type = request.GET.get('type')
    status = request.GET.get('status')
    search = request.GET.get('search')
    
    if transaction_type:
        transactions = transactions.filter(transaction_type=transaction_type)
    if status:
        transactions = transactions.filter(status=status)
    if search:
        transactions = transactions.filter(
            Q(description__icontains=search) |
            Q(payment_reference__icontains=search)
        )
    
    # Date range filtering
    form = DateRangeForm(request.GET)
    if form.is_valid():
        start_date = form.cleaned_data['start_date']
        end_date = form.cleaned_data['end_date']
        if start_date:
            transactions = transactions.filter(created_at__date__gte=start_date)
        if end_date:
            transactions = transactions.filter(created_at__date__lte=end_date)
    
    # Pagination
    paginator = Paginator(transactions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'transactions': page_obj,
        'total_deposits': total_deposits,
        'total_withdrawals': total_withdrawals,
        'total_pnl': total_deposits - total_withdrawals,
        'form': form
    }
    return render(request, 'payments/transactions.html', context)

@login_required
def payment_methods(request):
    """Manage payment methods"""
    methods = PaymentMethod.objects.filter(user=request.user)
    
    context = {
        'methods': methods
    }
    return render(request, 'payments/methods.html', context)

@login_required
def add_payment_method(request):
    """Add a new payment method"""
    if request.method == 'POST':
        form = PaymentMethodForm(request.POST)
        if form.is_valid():
            method = form.save(commit=False)
            method.user = request.user
            method.save()
            messages.success(request, 'Payment method added successfully!')
            return redirect('payments:payment_methods')
    else:
        form = PaymentMethodForm()
    
    return render(request, 'payments/add_method.html', {'form': form})

@login_required
def delete_payment_method(request, method_id):
    """Delete a payment method"""
    method = get_object_or_404(PaymentMethod, id=method_id, user=request.user)
    
    if request.method == 'POST':
        method.delete()
        messages.success(request, 'Payment method deleted successfully!')
        return redirect('payments:payment_methods')
    
    return render(request, 'payments/delete_method.html', {'method': method})

@login_required
def set_default_method(request, method_id):
    """Set a payment method as default"""
    method = get_object_or_404(PaymentMethod, id=method_id, user=request.user)
    
    # Remove default from other methods of same type
    PaymentMethod.objects.filter(
        user=request.user,
        method_type=method.method_type
    ).update(is_default=False)
    
    # Set this method as default
    method.is_default = True
    method.save()
    
    messages.success(request, f'{method.get_method_type_display()} set as default!')
    return redirect('payments:payment_methods')

def mpesa_callback(request):
    """M-Pesa callback URL"""
    # Handle M-Pesa callback
    pass

def paypal_success(request):
    """PayPal success redirect"""
    messages.success(request, 'Payment completed successfully!')
    return redirect('payments:deposit')

def paypal_cancel(request):
    """PayPal cancel redirect"""
    messages.warning(request, 'Payment was cancelled.')
    return redirect('payments:deposit')

@staff_member_required
def admin_revenue_dashboard(request):
    """Admin revenue dashboard"""
    # Get revenue totals
    total = AdminRevenue.objects.aggregate(total=Sum('amount'))['total'] or 0
    signal_revenue = AdminRevenue.objects.filter(revenue_type='SIGNAL_SALE').aggregate(total=Sum('amount'))['total'] or 0
    subscription_revenue = AdminRevenue.objects.filter(revenue_type='SUBSCRIPTION').aggregate(total=Sum('amount'))['total'] or 0
    activation_revenue = AdminRevenue.objects.filter(revenue_type='ACTIVATION_FEE').aggregate(total=Sum('amount'))['total'] or 0
    fee_revenue = AdminRevenue.objects.filter(revenue_type='WITHDRAWAL_FEE').aggregate(total=Sum('amount'))['total'] or 0
    
    # Get active subscriptions count
    active_subscriptions = UserSubscription.objects.filter(is_active=True).count()
    
    # Get total users
    total_users = User.objects.count()
    
    # Get recent revenue
    recent_revenue = AdminRevenue.objects.all().order_by('-created_at')[:10]
    
    # Get monthly data for chart
    monthly_data = AdminRevenue.objects.annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        total=Sum('amount')
    ).order_by('month')[:12]
    
    monthly_labels = [item['month'].strftime('%b %Y') if item['month'] else 'Unknown' for item in monthly_data]
    monthly_values = [float(item['total']) for item in monthly_data]
    
    context = {
        'total_revenue': f"${total:,.2f}",
        'signal_revenue': f"${signal_revenue:,.2f}",
        'subscription_revenue': f"${subscription_revenue:,.2f}",
        'activation_revenue': f"${activation_revenue:,.2f}",
        'fee_revenue': f"${fee_revenue:,.2f}",
        'active_subscriptions': active_subscriptions,
        'total_users': total_users,
        'recent_revenue': recent_revenue,
        'monthly_labels': monthly_labels,
        'monthly_data': monthly_values,
    }
    return render(request, 'admin/revenue_dashboard.html', context)

@staff_member_required
def admin_commissions_dashboard(request):
    from signals.models import SignalPurchase
    
    # Get signal purchases with commissions
    signal_purchases = SignalPurchase.objects.filter(status='COMPLETED').order_by('-created_at')[:50]
    
    # Get transactions with commissions
    transactions = Transaction.objects.exclude(
        Q(admin_commission=0) & Q(creator_commission=0) & Q(referral_commission=0)
    ).order_by('-created_at')[:50]
    
    # Calculate totals
    total_admin_commission = SignalPurchase.objects.filter(status='COMPLETED').aggregate(total=Sum('admin_commission'))['total'] or 0
    total_creator_commission = SignalPurchase.objects.filter(status='COMPLETED').aggregate(total=Sum('creator_commission'))['total'] or 0
    total_referral_commission = SignalPurchase.objects.filter(status='COMPLETED').aggregate(total=Sum('referral_commission'))['total'] or 0
    total_signal_sales = SignalPurchase.objects.filter(status='COMPLETED').count()
    
    context = {
        'signal_purchases': signal_purchases,
        'transactions': transactions,
        'total_admin_commission': total_admin_commission,
        'total_creator_commission': total_creator_commission,
        'total_referral_commission': total_referral_commission,
        'total_signal_sales': total_signal_sales,
    }
    return render(request, 'admin/commissions_dashboard.html', context)
@login_required
def mpesa_payment(request, amount):
    """Handle M-Pesa payment for activation or purchases"""
    # Convert amount to float
    try:
        amount = float(amount)
    except (ValueError, TypeError):
        messages.error(request, 'Invalid amount')
        return redirect('accounts:activate_account')
    
    purpose = request.GET.get('purpose', 'activation')
    
    # Store payment intent in session
    request.session['pending_payment'] = {
        'amount': amount,
        'purpose': purpose,
        'method': 'MPESA'
    }
    
    context = {
        'amount': amount,
        'purpose': purpose,
        'phone': request.user.profile.mpesa_phone if hasattr(request.user, 'profile') else ''
    }
    return render(request, 'payments/mpesa_payment.html', context)
@login_required
def mpesa_callback(request):
    """Handle M-Pesa payment callback/verification"""
    if request.method == 'POST':
        transaction_code = request.POST.get('transaction_code')
        phone = request.POST.get('phone')
        
        # Get pending payment from session
        pending = request.session.get('pending_payment')
        
        if not pending:
            messages.error(request, 'No pending payment found.')
            return redirect('accounts:activate_account')
        
        amount = pending['amount']
        purpose = pending['purpose']
        
        transaction = Transaction.objects.create(
            user=request.user,
            transaction_type='DEPOSIT',
            amount=amount,
            currency='KES',
            status='COMPLETED',
            description=f'M-Pesa payment for {purpose}',
            mpesa_receipt=transaction_code,
            mpesa_phone=phone
        )
        
        # Update user balance
        request.user.available_balance += amount
        request.user.save()
        
        # Clear pending payment
        del request.session['pending_payment']
        
        # Handle based on purpose
        if purpose == 'activation':
            # Activate account
            from accounts.models import AccountActivation
            activation = AccountActivation.objects.get(user=request.user)
            activation.paid = True
            activation.paid_at = timezone.now()
            activation.payment_method = 'MPESA'
            activation.transaction_id = transaction_code
            activation.save()
            
            request.user.account_activated = True
            request.user.activation_fee_paid = True
            request.user.save()
            
            messages.success(request, 'Payment successful! Your account is now activated.')
            return redirect('accounts:dashboard')
        
        elif purpose == 'signal':
            # Handle signal purchase
            signal_id = request.session.get('pending_purchase', {}).get('signal_id')
            if signal_id:
                from signals.models import TradingSignal, SignalPurchase
                signal = TradingSignal.objects.get(id=signal_id)
                
                SignalPurchase.objects.create(
                    user=request.user,
                    signal=signal,
                    amount_paid=amount,
                    payment_method='MPESA',
                    transaction_id=transaction_code,
                    status='COMPLETED',
                    access_granted=True,
                    access_expiry=timezone.now() + timezone.timedelta(days=365)
                )
                
                signal.purchased_by.add(request.user)
                messages.success(request, f'Payment successful! You now have access to {signal.symbol} signal.')
                return redirect('signals:detail', signal_id=signal.id)
        
        messages.success(request, 'Payment verified successfully!')
        return redirect('payments:deposit')
    
    return redirect('accounts:activate_account')