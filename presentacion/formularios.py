"""Formularios: validan solo la FORMA de lo capturado. Las reglas de negocio las aplican los servicios."""
from django import forms

from dominio.modelos import METODOS_PAGO

from .etiquetas import MESES


def _monto(label, **kw):
    return forms.DecimalField(label=label, max_digits=10, decimal_places=2, min_value=0, **kw)


def _fecha(label, **kw):
    return forms.DateField(label=label, widget=forms.DateInput(attrs={"type": "date"}), **kw)


def _clave(label, ayuda=None, **kw):
    return forms.CharField(label=label, max_length=128, strip=False, help_text=ayuda,
                           widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}), **kw)


class LoginForm(forms.Form):
    correo = forms.EmailField(label="Correo electrónico", max_length=100, widget=forms.EmailInput(attrs={"autofocus": True}))
    password = forms.CharField(label="Contraseña", max_length=128, strip=False, widget=forms.PasswordInput)


class CambiarPasswordForm(forms.Form):
    actual = forms.CharField(label="Contraseña actual", max_length=128, strip=False, widget=forms.PasswordInput)
    nueva = _clave("Nueva contraseña", "Mínimo 8 caracteres.")
    confirmar = _clave("Confirmar nueva contraseña")

    def clean(self):
        d = super().clean()
        if d.get("nueva") and d.get("confirmar") and d["nueva"] != d["confirmar"]:
            self.add_error("confirmar", "Las contraseñas no coinciden.")
        return d


class MiembroForm(forms.Form):
    numero_socio = forms.CharField(label="Número de socio", max_length=20, widget=forms.TextInput(attrs={"autofocus": True}))
    nombre_completo = forms.CharField(label="Nombre completo", max_length=120)
    correo = forms.EmailField(label="Correo electrónico", max_length=100)
    cuota_mensual_base = _monto("Cuota mensual (MXN)", initial="0.00")
    password = _clave("Contraseña inicial", "Mínimo 8 caracteres.")


class MiembroEdicionForm(forms.Form):
    numero_socio = forms.CharField(label="Número de socio", max_length=20)
    nombre_completo = forms.CharField(label="Nombre completo", max_length=120)
    correo = forms.EmailField(label="Correo electrónico", max_length=100)
    cuota_mensual_base = _monto("Cuota mensual (MXN)", help_text="Solo afecta a los cargos que se emitan desde ahora.")
    activo = forms.BooleanField(label="Miembro activo (desmárcalo para darlo de baja)", required=False)
    nueva_password = _clave("Nueva contraseña (opcional)", "Déjala vacía para conservar la actual.", required=False)


class CuotasForm(forms.Form):
    mes = forms.TypedChoiceField(label="Mes", coerce=int, choices=[(i + 1, m) for i, m in enumerate(MESES)])
    anio = forms.IntegerField(label="Año", min_value=2000, max_value=2100)
    fecha_vencimiento = _fecha("Fecha de vencimiento (opcional)", required=False)


class ExtraordinarioForm(forms.Form):
    concepto = forms.CharField(label="Concepto", max_length=150, widget=forms.TextInput(attrs={"autofocus": True}))
    monto = _monto("Monto (MXN)")
    id_usuario = forms.TypedChoiceField(label="Aplicar a", coerce=int, empty_value=None, required=False)
    fecha_vencimiento = _fecha("Fecha de vencimiento (opcional)", required=False)

    def __init__(self, *args, miembros=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["id_usuario"].choices = [("", "Todos los miembros activos")] + [
            (str(m["id_usuario"]), f"{m['numero_socio']} · {m['nombre_completo']}") for m in miembros]


class EgresoForm(forms.Form):
    concepto = forms.CharField(label="Concepto", max_length=150, widget=forms.TextInput(attrs={"autofocus": True}))
    categoria = forms.CharField(label="Categoría", max_length=60, widget=forms.TextInput(attrs={"list": "lista-categorias"}))
    monto = _monto("Monto (MXN)")
    fecha = _fecha("Fecha del gasto (vacío = hoy)", required=False)
    comprobante_ref = forms.CharField(label="Folio o comprobante (opcional)", max_length=100, required=False)


class PagoForm(forms.Form):
    """Un campo `abono_<id_cargo>` por cada cargo abierto del miembro: así se reparte el pago en parcialidades."""

    metodo_pago = forms.ChoiceField(label="Método de pago", choices=[(m, m.title()) for m in METODOS_PAGO])
    referencia = forms.CharField(label="Folio o referencia (obligatoria en transferencia)", max_length=80, required=False)

    def __init__(self, *args, cargos=(), **kwargs):
        super().__init__(*args, **kwargs)
        self._ids = [c["id_cargo"] for c in cargos]
        for c in cargos:
            self.fields[f"abono_{c['id_cargo']}"] = forms.DecimalField(
                label=f"Abono a {c['concepto']}", required=False, min_value=0, max_digits=10, decimal_places=2,
                widget=forms.NumberInput(attrs={"min": "0", "max": str(c["saldo_pendiente"]), "step": "0.01", "placeholder": "0.00"}))

    def abonos(self) -> dict:
        datos = ((i, self.cleaned_data.get(f"abono_{i}")) for i in self._ids)
        return {i: m for i, m in datos if m}


class RangoForm(forms.Form):
    fecha_inicio = _fecha("Fecha inicio")
    fecha_fin = _fecha("Fecha fin")


class GuardarCorteForm(RangoForm):
    observaciones = forms.CharField(max_length=255, required=False)
