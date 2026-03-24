from django import forms
from django.forms import inlineformset_factory
from .models import Order, OrderLine

CSS = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500 text-sm'

class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['supplier', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 2})}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.update({'class': CSS})

OrderLineFormSet = inlineformset_factory(Order, OrderLine, fields=['product', 'quantity', 'price'], extra=1, can_delete=True)
