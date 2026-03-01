from rest_framework import serializers
from signals.models import TradingSignal
from social.models import Post
from trading.models import UserTrade
from payments.models import Transaction
from accounts.models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone_number', 'available_balance', 'total_earnings']
        read_only_fields = ['id', 'username', 'email']

class TradingSignalSerializer(serializers.ModelSerializer):
    created_by_username = serializers.ReadOnlyField(source='created_by.username')
    total_likes = serializers.SerializerMethodField()
    
    class Meta:
        model = TradingSignal
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'views']
    
    def get_total_likes(self, obj):
        return obj.likes.count()

class PostSerializer(serializers.ModelSerializer):
    user_username = serializers.ReadOnlyField(source='user.username')
    total_likes = serializers.SerializerMethodField()
    total_comments = serializers.SerializerMethodField()
    
    class Meta:
        model = Post
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'views']
    
    def get_total_likes(self, obj):
        return obj.likes.count()
    
    def get_total_comments(self, obj):
        return obj.comments.count()

class UserTradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserTrade
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'completed_at']