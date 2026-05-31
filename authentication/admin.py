from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm
from django import forms
from authentication.models import User, CustomerProfile, DriverProfile

class CustomerProfileInline(admin.StackedInline):
    model = CustomerProfile
    can_delete = False
    verbose_name_plural = 'Customer Profile'
    fk_name = 'user'

class DriverProfileInline(admin.StackedInline):
    model = DriverProfile
    can_delete = False
    verbose_name_plural = 'Driver Profile'
    fk_name = 'user'

class UserAdminCreationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, required=True, label="Password")
    role = forms.ChoiceField(choices=User.ROLE_CHOICES, initial='CUSTOMER', label="Role")
    
    class Meta:
        model = User
        fields = ('phone', 'password', 'role', 'is_active', 'is_staff')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user

class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = UserAdminCreationForm
    
    list_display = ('phone', 'role', 'is_active', 'is_staff', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff')
    
    fieldsets = (
        (None, {'fields': ('phone', 'password')}),
        ('Permissions', {'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('FCM Configuration', {'fields': ('fcm_token',)}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('phone', 'password', 'role', 'is_active', 'is_staff'),
        }),
    )
    
    search_fields = ('phone',)
    ordering = ('phone',)
    filter_horizontal = ('groups', 'user_permissions',)

    def get_inline_instances(self, request, obj=None):
        if not obj:
            return []
        
        inlines = []
        if obj.role == 'CUSTOMER':
            inlines.append(CustomerProfileInline(self.model, self.admin_site))
        elif obj.role == 'DRIVER':
            inlines.append(DriverProfileInline(self.model, self.admin_site))
            
        return inlines

admin.site.register(User, UserAdmin)
admin.site.register(CustomerProfile)
admin.site.register(DriverProfile)
