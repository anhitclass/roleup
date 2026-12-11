from django.contrib import admin
from django import forms
from .models import Program
from .views import ProgramInput


class ProgramForm(forms.ModelForm):
    class Meta:
        model = Program
        fields = '__all__'

    def clean(self):
        cleaned = super().clean()
        if all(k in cleaned for k in ('title','description','objectives')):
            check = ProgramInput(data={k: cleaned[k] for k in ('title','description','objectives')})
            if not check.is_valid():
                raise forms.ValidationError(str(check.errors))
        return cleaned


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    form = ProgramForm
    list_display = ('title', 'creator', 'persona', 'status', 'created_at')
    list_filter = ('status','persona')
    search_fields = ('title','creator__username')
    readonly_fields = ('created_at',)
    # Review the four objectives individually before approving. No bulk approval.
