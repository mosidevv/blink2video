"""Régressions de sécurité du tableau de bord HTTP."""

import base64
import io
import json
import unittest
from unittest import mock

import serve


class TestsSecuriteHTTP(unittest.TestCase):
    def handler(self):
        handler = serve.Handler.__new__(serve.Handler)
        handler.path = "/api/arm"
        handler.rfile = io.BytesIO(b"{}")
        handler.headers = {"Content-Length": "2", "Content-Type": "application/json"}
        handler.send_json = mock.Mock()
        return handler

    def test_post_refuse_un_content_type_simple(self):
        handler = self.handler()
        handler.headers["Content-Type"] = "text/plain"
        handler.do_POST()
        handler.send_json.assert_called_once_with(
            {"error": "Content-Type application/json requis"}, 415)
        self.assertTrue(handler.close_connection)

    def test_post_refuse_un_corps_trop_volumineux(self):
        handler = self.handler()
        handler.headers["Content-Length"] = str(serve.MAX_JSON_BODY + 1)
        handler.do_POST()
        handler.send_json.assert_called_once_with(
            {"error": "corps JSON trop volumineux"}, 413)

    def test_post_refuse_une_page_intersite(self):
        handler = self.handler()
        handler.headers["Sec-Fetch-Site"] = "cross-site"
        handler.do_POST()
        handler.send_json.assert_called_once_with(
            {"error": "requête intersite refusée"}, 403)
        self.assertTrue(handler.close_connection)

    def test_basic_auth_compare_les_deux_champs(self):
        handler = self.handler()
        token = base64.b64encode(b"mosi:correct-horse").decode("ascii")
        handler.headers["Authorization"] = f"Basic {token}"
        with mock.patch.object(serve, "WEB_AUTH_ENABLED", True), \
             mock.patch.object(serve, "WEB_USERNAME", "mosi"), \
             mock.patch.object(serve, "WEB_PASSWORD", "correct-horse"):
            self.assertTrue(handler.autoriser())

    def test_health_reste_disponible_sans_auth(self):
        handler = self.handler()
        handler.path = "/api/health"
        handler.headers.pop("Authorization", None)
        with mock.patch.object(serve, "WEB_AUTH_ENABLED", True):
            handler.do_GET()
        handler.send_json.assert_called_once_with({"ok": True, "version": serve.runtime.VERSION})

    def test_hub_peut_venir_de_l_environnement_du_conteneur(self):
        with mock.patch.dict(serve.os.environ, {"BLINK_HUB": "Little Falls (Outdoor)"}), \
             mock.patch.object(serve.sys, "argv", ["serve"]):
            self.assertEqual(serve.parse_args().hub, "Little Falls (Outdoor)")

    def test_option_hub_garde_priorite_sur_l_environnement(self):
        with mock.patch.dict(serve.os.environ, {"BLINK_HUB": "Maison"}), \
             mock.patch.object(
                 serve.sys, "argv", ["serve", "--hub", "Little Falls (Outdoor)"]):
            self.assertEqual(serve.parse_args().hub, "Little Falls (Outdoor)")


if __name__ == "__main__":
    unittest.main()
