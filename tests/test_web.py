from __future__ import annotations

import io
import json
import unittest
from pathlib import Path
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults

from autocontract.billing import MemberStore, PaymentService
from autocontract.web import create_app


def _sample_payload() -> dict:
    sample_path = Path(__file__).parent.parent / "sample_contract.json"
    return json.loads(sample_path.read_text(encoding="utf-8"))


def _call_app(app, method: str, path: str, data: dict | None = None, headers: dict | None = None):
    environ = {}
    setup_testing_defaults(environ)
    environ["REQUEST_METHOD"] = method
    environ["PATH_INFO"] = path

    if headers:
        environ.update(headers)

    body = b""
    if data:
        body = urlencode(data).encode("utf-8")
        environ["CONTENT_LENGTH"] = str(len(body))
    else:
        environ["CONTENT_LENGTH"] = "0"

    environ["wsgi.input"] = io.BytesIO(body)

    status_headers: dict[str, object] = {}

    def start_response(status, hdrs):
        status_headers["status"] = status
        status_headers["headers"] = hdrs

    result = b"".join(app(environ, start_response))
    return status_headers["status"], dict(status_headers["headers"]), result


class WebAppTests(unittest.TestCase):
    def test_index_loads(self):
        app = create_app()

        status, _, body = _call_app(app, "GET", "/")

        self.assertTrue(status.startswith("200"))
        self.assertIn(b"AutoContract", body)
        self.assertIn("Genereaz".lower().encode(), body.lower())

    def test_generate_contract(self):
        app = create_app()
        payload = _sample_payload()

        form_data = {
            "seller_full_name": payload["seller"]["full_name"],
            "seller_address": payload["seller"]["address"],
            "seller_id_series": payload["seller"]["id_series"],
            "seller_id_number": payload["seller"]["id_number"],
            "seller_cnp": payload["seller"].get("cnp", ""),
            "seller_phone": payload["seller"].get("phone", ""),
            "buyer_full_name": payload["buyer"]["full_name"],
            "buyer_address": payload["buyer"]["address"],
            "buyer_id_series": payload["buyer"]["id_series"],
            "buyer_id_number": payload["buyer"]["id_number"],
            "buyer_cnp": payload["buyer"].get("cnp", ""),
            "buyer_phone": payload["buyer"].get("phone", ""),
            "vehicle_make": payload["vehicle"]["make"],
            "vehicle_model": payload["vehicle"]["model"],
            "vehicle_year": str(payload["vehicle"]["year"]),
            "vehicle_vin": payload["vehicle"]["vin"],
            "vehicle_registration_number": payload["vehicle"]["registration_number"],
            "vehicle_mileage": str(payload["vehicle"]["mileage"]),
            "price": str(payload["price"]),
            "currency": payload["currency"],
            "payment_method": payload["payment_method"],
            "contract_date": payload["contract_date"],
            "location": payload["location"],
            "additional_terms": payload.get("additional_terms", ""),
        }

        status, _, body = _call_app(app, "POST", "/generate", form_data)

        self.assertTrue(status.startswith("200"))
        text = body.decode("utf-8")
        self.assertIn(payload["seller"]["full_name"], text)
        self.assertIn(payload["buyer"]["full_name"], text)
        self.assertIn(payload["vehicle"]["vin"], text)

    def test_signup_sets_cookie_and_credits(self):
        store = MemberStore()
        app = create_app(member_store=store, payment_service=PaymentService())

        status, headers, _ = _call_app(
            app,
            "POST",
            "/signup",
            {"member_name": "Tester", "member_email": "tester@example.com"},
        )

        self.assertTrue(status.startswith("200"))
        self.assertIn("Set-Cookie", headers)
        cookie_value = headers["Set-Cookie"].split("=")[1].split(";")[0]
        member = store.get(cookie_value)
        self.assertIsNotNone(member)
        self.assertEqual(member.credits, 1)

    def test_credit_topup_simulation_adds_credits(self):
        store = MemberStore()
        app = create_app(member_store=store, payment_service=PaymentService())
        member = store.create("Top Up", "top@up.test")

        status, _, body = _call_app(
            app,
            "POST",
            "/credits",
            {"credits": "3"},
            headers={"HTTP_COOKIE": f"member_id={member.id}"},
        )

        self.assertTrue(status.startswith("200"))
        self.assertIn(b"3 credite", body)
        self.assertEqual(store.get(member.id).credits, 3)

    def test_pdf_generation_consumes_credit(self):
        store = MemberStore()
        app = create_app(member_store=store, payment_service=PaymentService())
        member = store.create("PDF User", "pdf@example.com", initial_credits=1)
        payload = _sample_payload()

        form_data = {
            "seller_full_name": payload["seller"]["full_name"],
            "seller_address": payload["seller"]["address"],
            "seller_id_series": payload["seller"]["id_series"],
            "seller_id_number": payload["seller"]["id_number"],
            "seller_cnp": payload["seller"].get("cnp", ""),
            "seller_phone": payload["seller"].get("phone", ""),
            "buyer_full_name": payload["buyer"]["full_name"],
            "buyer_address": payload["buyer"]["address"],
            "buyer_id_series": payload["buyer"]["id_series"],
            "buyer_id_number": payload["buyer"]["id_number"],
            "buyer_cnp": payload["buyer"].get("cnp", ""),
            "buyer_phone": payload["buyer"].get("phone", ""),
            "vehicle_make": payload["vehicle"]["make"],
            "vehicle_model": payload["vehicle"]["model"],
            "vehicle_year": str(payload["vehicle"]["year"]),
            "vehicle_vin": payload["vehicle"]["vin"],
            "vehicle_registration_number": payload["vehicle"]["registration_number"],
            "vehicle_mileage": str(payload["vehicle"]["mileage"]),
            "price": str(payload["price"]),
            "currency": payload["currency"],
            "payment_method": payload["payment_method"],
            "contract_date": payload["contract_date"],
            "location": payload["location"],
            "additional_terms": payload.get("additional_terms", ""),
            "download": "pdf",
        }

        status, headers, body = _call_app(
            app,
            "POST",
            "/generate",
            form_data,
            headers={"HTTP_COOKIE": f"member_id={member.id}"},
        )

        self.assertTrue(status.startswith("200"))
        self.assertEqual(headers.get("Content-Type"), "application/pdf")
        self.assertGreater(len(body), 50)
        self.assertEqual(store.get(member.id).credits, 0)
