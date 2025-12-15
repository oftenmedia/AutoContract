from __future__ import annotations

import json
from pathlib import Path
from textwrap import dedent

from .models import ContractData


CONTRACT_TEMPLATE = dedent(
    """
    CONTRACT DE ÎNSTRĂINARE - DOBÂNDIRE A UNUI MIJLOC DE TRANSPORT

    Model tipizat pentru România. Se recomandă imprimarea pe o singură pagină și aplicarea ștampilelor organelor abilitate.

    -- Înscriere organ fiscal local (ştampilă şi semnătură) --
    {fiscal_stamp}

    -- Înscriere serviciul public comunitar regim permise de conducere şi înmatriculare a vehiculelor (ştampilă şi semnătură) --
    {traffic_stamp}

    1) PERSOANA CARE ÎNSTRĂINEAZĂ (VÂNZĂTOR)
    Nume şi prenume / Denumire: {seller.full_name}
    CNP/CUI: {seller_cnp}
    Domiciliat(ă)/Sediu: {seller.address}
    Act identitate: {seller.id_series} {seller.id_number}{seller_phone}

    2) PERSOANA CARE DOBÂNDEŞTE (CUMPĂRĂTOR)
    Nume şi prenume / Denumire: {buyer.full_name}
    CNP/CUI: {buyer_cnp}
    Domiciliat(ă)/Sediu: {buyer.address}
    Act identitate: {buyer.id_series} {buyer.id_number}{buyer_phone}

    3) MIJLOC DE TRANSPORT
    Marca: {vehicle.make}
    Model/Tip: {vehicle.model}
    An fabricaţie: {vehicle.year}
    Serie şasiu (VIN): {vehicle.vin}
    Număr de înmatriculare: {vehicle.registration_number}
    Rulaj declarat: {vehicle.mileage} km

    4) DECLARAŢIE ŞI PREŢ
    Părţile declară că au convenit transmiterea dreptului de proprietate asupra mijlocului de transport descris mai sus.
    Preţ convenit: {price}, achitat prin {payment_method}.
    Locul şi data încheierii: {location}, {contract_date}

    5) PREDARE - PRIMIRE
    Predarea mijlocului de transport către Cumpărător şi primirea preţului de către Vânzător au loc la data semnării prezentului contract, împreună cu documentele aferente (carte identitate vehicul, certificat de înmatriculare, ITP, poliţă RCA după caz).

    6) ALTE CLAUZE / MENŢIUNI
    {additional_terms}

    7) ŞTAMPILA ORGANULUI FISCAL LOCAL AL VÂNZĂTORULUI
    {fiscal_stamp_seller}

    8) ŞTAMPILA ORGANULUI FISCAL LOCAL AL CUMPĂRĂTORULUI
    {fiscal_stamp_buyer}

    9) ÎNREGISTRARE LA SERVICIUL PUBLIC COMUNITAR REGIM PERMISE DE CONDUCERE ŞI ÎNMATRICULARE A VEHICULELOR
    {traffic_stamp_footer}

    Semnături:
    Vânzător: ___________________________
    Cumpărător: _________________________
    """
).strip()


def _format_phone(phone: str | None) -> str:
    return f", telefon {phone}" if phone else ""


def _format_cnp(value: str | None) -> str:
    return value if value else "____________________"


def format_contract(data: ContractData) -> str:
    additional_terms = data.additional_terms or "Părțile agreează respectarea legislației rutiere, fiscale și de înmatriculare aplicabile."  # noqa: E501
    empty_stamp = "____________________________________ (ştampilă)"
    context = {
        "contract_date": data.contract_date.strftime("%d.%m.%Y"),
        "location": data.location or "________________",
        "seller": data.seller,
        "buyer": data.buyer,
        "vehicle": data.vehicle,
        "price": data.formatted_price(),
        "payment_method": data.payment_method,
        "additional_terms": additional_terms,
        "seller_phone": _format_phone(data.seller.phone),
        "buyer_phone": _format_phone(data.buyer.phone),
        "seller_cnp": _format_cnp(data.seller.cnp),
        "buyer_cnp": _format_cnp(data.buyer.cnp),
        "fiscal_stamp": empty_stamp,
        "traffic_stamp": empty_stamp,
        "fiscal_stamp_seller": empty_stamp,
        "fiscal_stamp_buyer": empty_stamp,
        "traffic_stamp_footer": empty_stamp,
    }
    return CONTRACT_TEMPLATE.format(**context)


def load_contract_data(path: str | Path) -> ContractData:
    content = Path(path).read_text(encoding="utf-8")
    data = json.loads(content)
    return ContractData.from_dict(data)
