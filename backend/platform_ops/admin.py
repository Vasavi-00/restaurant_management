from django.contrib import admin

from .models import (
    AuditLog,
    CommissionHistory,
    PlatformSettingHistory,
    PlatformSettings,
    RestaurantSettlement,
    SettlementOrder,
    SupportTicket,
)

admin.site.register(PlatformSettings)
admin.site.register(PlatformSettingHistory)
admin.site.register(AuditLog)
admin.site.register(SupportTicket)
admin.site.register(CommissionHistory)
admin.site.register(RestaurantSettlement)
admin.site.register(SettlementOrder)
