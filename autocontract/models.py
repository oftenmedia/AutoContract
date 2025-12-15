from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional


@dataclass
class Party:
    full_name: str
    address: str
    id_series: str
    id_number: str
    cnp: Optional[str] = None
    phone: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Party":
        return cls(
            full_name=data["full_name"],
            address=data["address"],
            id_series=data["id_series"],
            id_number=data["id_number"],
            cnp=data.get("cnp"),
            phone=data.get("phone"),
        )


@dataclass
class Vehicle:
    make: str
    model: str
    year: int
    vin: str
    registration_number: str
    mileage: int

    @classmethod
    def from_dict(cls, data: dict) -> "Vehicle":
        return cls(
            make=data["make"],
            model=data["model"],
            year=int(data["year"]),
            vin=data["vin"],
            registration_number=data["registration_number"],
            mileage=int(data["mileage"]),
        )


@dataclass
class ContractData:
    seller: Party
    buyer: Party
    vehicle: Vehicle
    price: float
    currency: str
    payment_method: str
    contract_date: date
    location: str
    additional_terms: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "ContractData":
        contract_date = data.get("contract_date")
        if isinstance(contract_date, str):
            contract_date = datetime.fromisoformat(contract_date).date()
        return cls(
            seller=Party.from_dict(data["seller"]),
            buyer=Party.from_dict(data["buyer"]),
            vehicle=Vehicle.from_dict(data["vehicle"]),
            price=float(data["price"]),
            currency=data.get("currency", "EUR"),
            payment_method=data.get("payment_method", "transfer bancar"),
            contract_date=contract_date or date.today(),
            location=data.get("location", ""),
            additional_terms=data.get("additional_terms"),
        )

    def formatted_price(self) -> str:
        return f"{self.price:,.2f} {self.currency}".replace(",", " ")
