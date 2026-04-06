from django.contrib import admin
from django.contrib import messages
from .models import FeeConfiguration

@admin.register(FeeConfiguration)
class FeeConfigurationAdmin(admin.ModelAdmin):
    list_display = ('fee_percentage', 'updated_by', 'updated_at', 'comment')
    readonly_fields = ('updated_by', 'updated_at')
    
    fieldsets = (
        ('Configuration des frais de transaction', {
            'fields': ('fee_percentage', 'comment'),
            'description': 'Les frais sont appliqués au montant envoyé par le sender. Exemple: si frais=12%, pour que le receiver recoive 10000, le sender doit envoyer 11364.'
        }),
    )
    
    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        messages.success(request, f"✅ Frais modifiés à {obj.fee_percentage}%")
        super().save_model(request, obj, form, change)
    
    def has_add_permission(self, request):
        # Une seule configuration à la fois
        return not FeeConfiguration.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        return False
