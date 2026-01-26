from __future__ import annotations

import json
from http import cookies
from pathlib import Path
from typing import Any, Callable, Dict, Iterable
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
from wsgiref.util import setup_testing_defaults

from .billing import Member, MemberStore, PaymentService
from .generator import format_contract
from .models import ContractData
from .pdf import create_pdf

ResponseStart = Callable[[str, list[tuple[str, str]]], None]

COOKIE_NAME = "member_id"


BASE_TEMPLATE = """
<!doctype html>
<html lang="ro">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>AutoContract - Generator web</title>
    <style>
      body { font-family: Arial, sans-serif; margin: 1.5rem; background: #f6f7fb; }
      h1 { margin-bottom: 0.2rem; }
      .container { max-width: 1080px; margin: 0 auto; background: white; padding: 1.5rem; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
      form { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; }
      fieldset { border: 1px solid #ddd; border-radius: 8px; padding: 1rem; background: #fafafa; }
      legend { font-weight: bold; }
      label { display: block; margin-bottom: 0.35rem; font-size: 0.9rem; color: #333; }
      input, textarea { width: 100%; padding: 0.6rem 0.7rem; border-radius: 6px; border: 1px solid #ccc; font-size: 0.95rem; box-sizing: border-box; }
      textarea { min-height: 120px; resize: vertical; }
      .actions { grid-column: 1 / -1; text-align: right; display: flex; gap: 0.5rem; justify-content: flex-end; }
      button { background: #0b6cfb; color: white; border: none; padding: 0.8rem 1.4rem; border-radius: 6px; cursor: pointer; font-size: 1rem; }
      button.secondary { background: #6c757d; }
      button:hover { background: #095ad3; }
      button.secondary:hover { background: #565e64; }
      .output { margin-top: 1.5rem; white-space: pre-wrap; font-family: "Courier New", monospace; background: #111; color: #f0f0f0; padding: 1rem; border-radius: 10px; box-shadow: inset 0 0 0 1px #222; }
      .subtitle { color: #555; margin-bottom: 1rem; }
      .panel { margin: 1rem 0; padding: 1rem; border-radius: 10px; background: #eef2ff; border: 1px solid #cdd5ff; }
      .alerts { margin: 1rem 0; }
      .alert { padding: 0.75rem 1rem; border-radius: 8px; margin-bottom: 0.75rem; }
      .alert.info { background: #e9f5ff; border: 1px solid #b5ddff; color: #0c5460; }
      .alert.error { background: #ffe9e9; border: 1px solid #ffc2c2; color: #721c24; }
      .muted { color: #555; font-size: 0.95rem; }
      .membership { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 0.75rem; }
    </style>
  </head>
  <body>
    <div class="container">
      <h1>AutoContract</h1>
      <div class="subtitle">Completează formularul pentru a genera contractul în format ITL 054 (România). Exportul PDF consumă 1 credit.</div>

      <div class="panel">
        <div class="muted">Status membru: {{ member_status }}</div>
        <div class="membership">
          <form method="post" action="/signup">
            <h3>Creează cont</h3>
            <label>Nume<input name="member_name" value="{{ member_name }}" required /></label>
            <label>Email<input name="member_email" value="{{ member_email }}" required /></label>
            <button type="submit">Creează și primește 1 credit</button>
          </form>

          <form method="post" action="/credits">
            <h3>Încarcă credite (Stripe)</h3>
            <label>Număr credite<input type="number" min="1" step="1" name="credits" value="{{ purchase_credits }}" required /></label>
            <button type="submit">Inițiază plată</button>
            <div class="muted">{{ checkout_hint }}</div>
            {{ checkout_block }}
          </form>
        </div>
      </div>

      <div class="alerts">
        {{ alerts }}
      </div>

      <form method="post" action="/generate">
        <fieldset>
          <legend>Vânzător</legend>
          <label>Nume complet<input name="seller_full_name" value="{{ seller_full_name }}" required /></label>
          <label>Adresă<input name="seller_address" value="{{ seller_address }}" required /></label>
          <label>Serie act<input name="seller_id_series" value="{{ seller_id_series }}" required /></label>
          <label>Număr act<input name="seller_id_number" value="{{ seller_id_number }}" required /></label>
          <label>CNP/CUI<input name="seller_cnp" value="{{ seller_cnp }}" /></label>
          <label>Telefon<input name="seller_phone" value="{{ seller_phone }}" /></label>
        </fieldset>

        <fieldset>
          <legend>Cumpărător</legend>
          <label>Nume complet<input name="buyer_full_name" value="{{ buyer_full_name }}" required /></label>
          <label>Adresă<input name="buyer_address" value="{{ buyer_address }}" required /></label>
          <label>Serie act<input name="buyer_id_series" value="{{ buyer_id_series }}" required /></label>
          <label>Număr act<input name="buyer_id_number" value="{{ buyer_id_number }}" required /></label>
          <label>CNP/CUI<input name="buyer_cnp" value="{{ buyer_cnp }}" /></label>
          <label>Telefon<input name="buyer_phone" value="{{ buyer_phone }}" /></label>
        </fieldset>

        <fieldset>
          <legend>Vehicul</legend>
          <label>Marcă<input name="vehicle_make" value="{{ vehicle_make }}" required /></label>
          <label>Model<input name="vehicle_model" value="{{ vehicle_model }}" required /></label>
          <label>An fabricație<input type="number" name="vehicle_year" value="{{ vehicle_year }}" required /></label>
          <label>VIN<input name="vehicle_vin" value="{{ vehicle_vin }}" required /></label>
          <label>Număr înmatriculare<input name="vehicle_registration_number" value="{{ vehicle_registration_number }}" required /></label>
          <label>Rulaj (km)<input type="number" name="vehicle_mileage" value="{{ vehicle_mileage }}" required /></label>
        </fieldset>

        <fieldset>
          <legend>Contract</legend>
          <label>Preț<input type="number" step="0.01" name="price" value="{{ price }}" required /></label>
          <label>Monedă<input name="currency" value="{{ currency }}" required /></label>
          <label>Metodă plată<input name="payment_method" value="{{ payment_method }}" required /></label>
          <label>Data contract<input type="date" name="contract_date" value="{{ contract_date }}" required /></label>
          <label>Locație<input name="location" value="{{ location }}" required /></label>
          <label>Clauze suplimentare<textarea name="additional_terms">{{ additional_terms }}</textarea></label>
        </fieldset>

        <div class="actions">
          <button type="submit" name="download" value="text" class="secondary">Generează text</button>
          <button type="submit" name="download" value="pdf">Generează PDF (1 credit)</button>
        </div>
      </form>

      {{ contract_block }}
    </div>
  </body>
</html>
"""


def _load_default_data() -> ContractData:
    sample_path = Path(__file__).parent.parent / "sample_contract.json"
    if sample_path.exists():
        return ContractData.from_dict(json.loads(sample_path.read_text(encoding="utf-8")))
    return _fallback_data()


def _fallback_data() -> ContractData:
    return ContractData.from_dict(
        {
            "seller": {
                "full_name": "Vânzător Exemplu",
                "address": "Str. Exemplu 1, București",
                "id_series": "CI",
                "id_number": "123456",
                "cnp": "",
                "phone": "",
            },
            "buyer": {
                "full_name": "Cumpărător Exemplu",
                "address": "Str. Cumpărător 2, Brașov",
                "id_series": "CI",
                "id_number": "654321",
                "cnp": "",
                "phone": "",
            },
            "vehicle": {
                "make": "Dacia",
                "model": "Logan",
                "year": 2015,
                "vin": "UU1ABCDEF12345678",
                "registration_number": "B-00-XYZ",
                "mileage": 150000,
            },
            "price": 10000,
            "currency": "EUR",
            "payment_method": "transfer bancar",
            "contract_date": "2024-01-01",
            "location": "București",
            "additional_terms": "",
        }
    )


def _render(template: str, context: Dict[str, Any]) -> str:
    rendered = template
    for key, value in context.items():
        rendered = rendered.replace(f"{{{{ {key} }}}}", str(value))
    return rendered


def _context_from_contract(data: ContractData, contract_text: str | None = None) -> Dict[str, Any]:
    return {
        "seller_full_name": data.seller.full_name,
        "seller_address": data.seller.address,
        "seller_id_series": data.seller.id_series,
        "seller_id_number": data.seller.id_number,
        "seller_cnp": data.seller.cnp or "",
        "seller_phone": data.seller.phone or "",
        "buyer_full_name": data.buyer.full_name,
        "buyer_address": data.buyer.address,
        "buyer_id_series": data.buyer.id_series,
        "buyer_id_number": data.buyer.id_number,
        "buyer_cnp": data.buyer.cnp or "",
        "buyer_phone": data.buyer.phone or "",
        "vehicle_make": data.vehicle.make,
        "vehicle_model": data.vehicle.model,
        "vehicle_year": data.vehicle.year,
        "vehicle_vin": data.vehicle.vin,
        "vehicle_registration_number": data.vehicle.registration_number,
        "vehicle_mileage": data.vehicle.mileage,
        "price": data.price,
        "currency": data.currency,
        "payment_method": data.payment_method,
        "contract_date": data.contract_date.isoformat(),
        "location": data.location,
        "additional_terms": data.additional_terms or "",
        "contract": contract_text or "",
    }


def _member_context(member: Member | None) -> Dict[str, Any]:
    if member:
        status = f"{member.name} ({member.email}) • {member.credits} credite"
    else:
        status = "Niciun cont activ. Creează unul pentru a exporta PDF."
    return {
        "member_name": member.name if member else "",
        "member_email": member.email if member else "",
        "member_status": status,
        "member_credits": member.credits if member else 0,
    }


def _alerts_block(notice: str, error: str) -> str:
    blocks: list[str] = []
    if notice:
        blocks.append(f'<div class="alert info">{notice}</div>')
    if error:
        blocks.append(f'<div class="alert error">{error}</div>')
    return "".join(blocks)


def _contract_block(contract: str | None) -> str:
    if not contract:
        return ""
    return f'<div class="output">\n{contract}\n      </div>'


def _form_to_contract_data(params: Dict[str, list[str]]) -> ContractData:
    def _get(name: str, default: str = "") -> str:
        return params.get(name, [default])[0]

    return ContractData.from_dict(
        {
            "seller": {
                "full_name": _get("seller_full_name"),
                "address": _get("seller_address"),
                "id_series": _get("seller_id_series"),
                "id_number": _get("seller_id_number"),
                "cnp": _get("seller_cnp") or None,
                "phone": _get("seller_phone") or None,
            },
            "buyer": {
                "full_name": _get("buyer_full_name"),
                "address": _get("buyer_address"),
                "id_series": _get("buyer_id_series"),
                "id_number": _get("buyer_id_number"),
                "cnp": _get("buyer_cnp") or None,
                "phone": _get("buyer_phone") or None,
            },
            "vehicle": {
                "make": _get("vehicle_make"),
                "model": _get("vehicle_model"),
                "year": int(_get("vehicle_year", "0")),
                "vin": _get("vehicle_vin"),
                "registration_number": _get("vehicle_registration_number"),
                "mileage": int(_get("vehicle_mileage", "0")),
            },
            "price": float(_get("price", "0")),
            "currency": _get("currency"),
            "payment_method": _get("payment_method"),
            "contract_date": _get("contract_date"),
            "location": _get("location"),
            "additional_terms": _get("additional_terms") or None,
        }
    )


def _load_body(environ: dict) -> Dict[str, list[str]]:
    length = int(environ.get("CONTENT_LENGTH") or 0)
    form_data = environ["wsgi.input"].read(length).decode("utf-8") if length > 0 else ""
    return parse_qs(form_data)


def _member_from_cookie(environ: dict, store: MemberStore) -> Member | None:
    cookie_header = environ.get("HTTP_COOKIE", "")
    jar = cookies.SimpleCookie()
    jar.load(cookie_header)
    member_cookie = jar.get(COOKIE_NAME)
    if not member_cookie:
        return None
    return store.get(member_cookie.value)


def create_app(
    member_store: MemberStore | None = None,
    payment_service: PaymentService | None = None,
) -> Callable[[dict, ResponseStart], Iterable[bytes]]:
    default_payload = _load_default_data()
    store = member_store or MemberStore()
    payments = payment_service or PaymentService()

    def app(environ: dict, start_response: ResponseStart) -> Iterable[bytes]:
        setup_testing_defaults(environ)
        path = environ.get("PATH_INFO", "/")
        method = environ.get("REQUEST_METHOD", "GET").upper()
        member = _member_from_cookie(environ, store)
        notice = ""
        error = ""
        checkout_url = ""
        status = "200 OK"
        headers: list[tuple[str, str]] = []

        if path == "/health":
            start_response("200 OK", [("Content-Type", "text/plain; charset=utf-8")])
            return [b"ok"]

        if path == "/signup" and method == "POST":
            params = _load_body(environ)
            name = params.get("member_name", [""])[0]
            email = params.get("member_email", [""])[0]
            member = store.create(name=name, email=email, initial_credits=1)
            notice = "Cont creat și 1 credit gratuit adăugat."
            headers.append(("Set-Cookie", f"{COOKIE_NAME}={member.id}; Path=/; HttpOnly"))
            context = _context_from_contract(default_payload)
        elif path == "/credits" and method == "POST":
            if not member:
                error = "Trebuie să ai cont pentru a iniția plata."
                context = _context_from_contract(default_payload)
            else:
                params = _load_body(environ)
                requested = int(params.get("credits", ["1"])[0] or "1")
                result = payments.create_checkout_session(
                    member=member,
                    credits=requested,
                    success_url="http://localhost:5000/",
                    cancel_url="http://localhost:5000/",
                )
                if result.simulated:
                    store.add_credits(member.id, result.credits)
                    notice = f"Plată Stripe simulată: {result.credits} credite adăugate instant."
                else:
                    notice = (
                        "Sesiune Stripe creată. Finalizează plata folosind link-ul generat pentru a primi creditele."
                    )
                    checkout_url = result.url
                context = _context_from_contract(default_payload)
        elif path == "/generate" and method == "POST":
            params = _load_body(environ)
            download = params.get("download", ["text"])[0]
            contract_data = _form_to_contract_data(params)
            contract_text = format_contract(contract_data)

            if download == "pdf":
                if not member:
                    error = "Ai nevoie de cont și credite pentru a descărca PDF-ul."
                    status = "403 Forbidden"
                else:
                    try:
                        store.consume_credit(member.id)
                    except ValueError as exc:
                        error = str(exc)
                        status = "402 Payment Required"
                    else:
                        pdf_bytes = create_pdf(contract_text)
                        headers.extend(
                            [
                                ("Content-Type", "application/pdf"),
                                ("Content-Disposition", "attachment; filename=contract.pdf"),
                                ("Content-Length", str(len(pdf_bytes))),
                            ]
                        )
                        start_response("200 OK", headers)
                        return [pdf_bytes]
            context = _context_from_contract(contract_data, contract_text)
        else:
            context = _context_from_contract(default_payload)

        context.update(_member_context(member))
        context.update(
            {
                "notice": notice,
                "error": error,
                "alerts": _alerts_block(notice, error),
                "checkout_block": checkout_url
                and f'<div class="muted">Link plată: <a href="{checkout_url}">{checkout_url}</a></div>'
                or "",
                "checkout_url": checkout_url,
                "checkout_hint": "Stripe live este folosit dacă STRIPE_SECRET_KEY este setat; altfel se simulează plata.",
                "purchase_credits": 3,
                "contract_block": _contract_block(context.get("contract")),
            }
        )

        body = _render(BASE_TEMPLATE, context).encode("utf-8")
        headers.extend([("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(body)))])
        start_response(status, headers)
        return [body]

    return app


def main() -> None:
    app = create_app()
    with make_server("0.0.0.0", 5000, app) as httpd:
        print("Server pornit pe http://localhost:5000")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
