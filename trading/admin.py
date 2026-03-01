from django.contrib import admin
from .models import TradingPair, PriceHistory, TechnicalIndicator, UserTrade, Watchlist, TradingStrategy

class TradingPairAdmin(admin.ModelAdmin):
    list_display = ('symbol', 'base_asset', 'quote_asset', 'exchange', 'is_active', 'max_leverage')
    list_filter = ('exchange', 'is_active')
    search_fields = ('symbol', 'base_asset', 'quote_asset')
    list_editable = ('is_active',)

class PriceHistoryAdmin(admin.ModelAdmin):
    list_display = ('symbol', 'timeframe', 'close', 'volume', 'timestamp')
    list_filter = ('symbol', 'timeframe')
    search_fields = ('symbol',)
    date_hierarchy = 'timestamp'

class TechnicalIndicatorAdmin(admin.ModelAdmin):
    list_display = ('symbol', 'indicator_type', 'timeframe', 'timestamp')
    list_filter = ('symbol', 'indicator_type', 'timeframe')
    search_fields = ('symbol',)

class UserTradeAdmin(admin.ModelAdmin):
    list_display = ('user', 'symbol', 'trade_type', 'entry_price', 'exit_price', 'pnl', 'status', 'created_at')
    list_filter = ('symbol', 'trade_type', 'status', 'leverage')
    search_fields = ('user__username', 'symbol')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'signal')
        }),
        ('Trade Details', {
            'fields': ('symbol', 'trade_type', 'quantity', 'leverage', 'margin')
        }),
        ('Entry/Exit', {
            'fields': ('entry_price', 'entry_time', 'exit_price', 'exit_time')
        }),
        ('Performance', {
            'fields': ('pnl', 'pnl_percentage', 'fee', 'status')
        }),
        ('Additional Info', {
            'fields': ('notes', 'created_at', 'updated_at')
        }),
    )

class WatchlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'symbols_count', 'created_at')
    list_filter = ('user',)
    search_fields = ('user__username', 'name')
    
    def symbols_count(self, obj):
        return len(obj.symbols)
    symbols_count.short_description = 'Symbols'

class TradingStrategyAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'total_trades', 'win_rate', 'total_pnl', 'is_active', 'is_public')
    list_filter = ('is_active', 'is_public')
    search_fields = ('user__username', 'name')
    readonly_fields = ('created_at', 'updated_at', 'total_trades', 'winning_trades', 'total_pnl', 'win_rate')

admin.site.register(TradingPair, TradingPairAdmin)
admin.site.register(PriceHistory, PriceHistoryAdmin)
admin.site.register(TechnicalIndicator, TechnicalIndicatorAdmin)
admin.site.register(UserTrade, UserTradeAdmin)
admin.site.register(Watchlist, WatchlistAdmin)
admin.site.register(TradingStrategy, TradingStrategyAdmin)