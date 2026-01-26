from __future__ import annotations

import importlib
import os
from dataclasses import dataclass
from typing import Dict, Optional
from uuid import uuid4


stripe_spec = importlib.util.find_spec("stripe")
stripe = importlib.import_module("stripe") if stripe_spec else None


@dataclass
class Member:
    id: str
    name: str
    email: str
    credits: int = 0


class MemberStore:
    def __init__(self) -> None:
        self._members: Dict[str, Member] = {}

    def create(self, name: str, email: str, initial_credits: int = 0) -> Member:
        member_id = uuid4().hex
        member = Member(id=member_id, name=name, email=email, credits=initial_credits)
        self._members[member_id] = member
        return member

    def get(self, member_id: str) -> Optional[Member]:
        return self._members.get(member_id)

    def add_credits(self, member_id: str, amount: int) -> Member:
        if amount < 0:
            raise ValueError("amount must be positive")
        member = self._require_member(member_id)
        member.credits += amount
        return member

    def consume_credit(self, member_id: str) -> Member:
        member = self._require_member(member_id)
        if member.credits <= 0:
            raise ValueError("Nu există credite disponibile.")
        member.credits -= 1
        return member

    def _require_member(self, member_id: str) -> Member:
        member = self.get(member_id)
        if not member:
            raise ValueError("Membru inexistent")
        return member


@dataclass
class PaymentResult:
    session_id: str
    url: str
    credits: int
    simulated: bool = False


class PaymentService:
    def __init__(self, price_per_credit_cents: int = 500, currency: str = "ron") -> None:
        self.price_per_credit_cents = price_per_credit_cents
        self.currency = currency
        self.enabled = stripe is not None and bool(os.getenv("STRIPE_SECRET_KEY"))

    def create_checkout_session(
        self,
        member: Member,
        credits: int,
        success_url: str,
        cancel_url: str,
    ) -> PaymentResult:
        if credits <= 0:
            raise ValueError("Numărul de credite trebuie să fie pozitiv.")

        if not self.enabled:
            session_id = f"stub_{uuid4().hex[:8]}"
            return PaymentResult(
                session_id=session_id,
                url=f"/simulate-payment?session_id={session_id}&credits={credits}",
                credits=credits,
                simulated=True,
            )

        stripe.api_key = os.environ["STRIPE_SECRET_KEY"]
        amount = credits * self.price_per_credit_cents
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            mode="payment",
            customer_email=member.email,
            line_items=[
                {
                    "price_data": {
                        "currency": self.currency,
                        "unit_amount": amount,
                        "product_data": {
                            "name": f"Credit AutoContract x{credits}",
                        },
                    },
                    "quantity": 1,
                }
            ],
            success_url=success_url,
            cancel_url=cancel_url,
        )

        return PaymentResult(
            session_id=session["id"],
            url=session["url"],
            credits=credits,
            simulated=False,
        )
