from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from .models import Base, Mesa, Pedido


class PedidoSoftDeleteTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="test-user", password="password")
        self.client.force_login(self.user)
        Base.objects.create(base_dia=0)
        self.mesa = Mesa.objects.create(numero_mesa=1)
        self.pedido = Pedido.objects.create(mesa=self.mesa, total_pedido=100)

    def test_eliminar_pedido_desactiva_sin_borrar(self):
        response = self.client.get(
            reverse("eliminar_pedido", args=[self.pedido.numero_pedido])
        )

        self.assertRedirects(response, reverse("gestionar_pedidos"))
        self.pedido.refresh_from_db()
        self.assertFalse(self.pedido.activo)
        self.assertTrue(Pedido.objects.filter(pk=self.pedido.pk).exists())

    def test_gestionar_pedidos_no_muestra_pedidos_inactivos(self):
        self.pedido.activo = False
        self.pedido.save(update_fields=["activo"])
        pedido_activo = Pedido.objects.create(mesa=self.mesa, total_pedido=200)

        response = self.client.get(reverse("gestionar_pedidos"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["pedidos"]), [pedido_activo])

    @patch(
        "Nora.views.connection.introspection.get_table_description",
        return_value=[SimpleNamespace(name="numero_pedido")],
    )
    def test_gestionar_pedidos_avisa_si_falta_columna_activo(self, _get_table_description):
        response = self.client.get(reverse("gestionar_pedidos"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["pedidos"]), [self.pedido])
        self.assertTrue(
            any(
                str(message).startswith(
                    "La base de datos no tiene la columna 'activo'."
                )
                for message in get_messages(response.wsgi_request)
            )
        )