from django import forms

from .models import ConfiguracionPOS


class ConfiguracionPOSForm(forms.ModelForm):
    class Meta:
        model = ConfiguracionPOS
        fields = [
            "imprimir_comandas",
            "imprimir_cuentas",
            "imprimir_retiros",
            "imprimir_cierres",
            "abrir_cajon_en_retiros",
            "abrir_cajon_en_cierres",
        ]
        labels = {
            "imprimir_comandas": "Imprimir comandas",
            "imprimir_cuentas": "Imprimir cuentas / facturas",
            "imprimir_retiros": "Imprimir retiros de caja",
            "imprimir_cierres": "Imprimir cierres de caja",
            "abrir_cajon_en_retiros": "Abrir cajón al registrar/editar retiros",
            "abrir_cajon_en_cierres": "Abrir cajón al registrar cierres",
        }
        widgets = {
            field: forms.CheckboxInput(attrs={"class": "form-check-input"})
            for field in fields
        }
