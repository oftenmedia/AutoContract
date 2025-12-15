import unittest
from datetime import date

from autocontract.generator import format_contract
from autocontract.models import ContractData, Party, Vehicle


class ContractGeneratorTests(unittest.TestCase):
    def build_sample_contract(self) -> ContractData:
        seller = Party(
            full_name="Popescu Mihai",
            address="Str. Lalelelor 10, București",
            id_series="RX",
            id_number="123456",
            cnp="1800101123456",
            phone="0712345678",
        )
        buyer = Party(
            full_name="Ionescu Ana",
            address="Bd. Unirii 22, Cluj-Napoca",
            id_series="AB",
            id_number="987654",
            cnp="2821212987654",
        )
        vehicle = Vehicle(
            make="Dacia",
            model="Duster",
            year=2021,
            vin="UU1XXXXXXXXXXXXX",
            registration_number="CJ-01-ABC",
            mileage=45500,
        )
        return ContractData(
            seller=seller,
            buyer=buyer,
            vehicle=vehicle,
            price=15500,
            currency="EUR",
            payment_method="transfer bancar",
            contract_date=date(2024, 11, 15),
            location="Cluj-Napoca",
            additional_terms="Taxele de înmatriculare sunt suportate de cumpărător.",
        )

    def test_format_contract_includes_core_fields(self):
        contract_data = self.build_sample_contract()
        contract = format_contract(contract_data)

        self.assertIn("CONTRACT DE ÎNSTRĂINARE - DOBÂNDIRE A UNUI MIJLOC DE TRANSPORT", contract)
        self.assertIn("Popescu Mihai", contract)
        self.assertIn("Ionescu Ana", contract)
        self.assertIn("1800101123456", contract)
        self.assertIn("Dacia", contract)
        self.assertIn("15 500.00 EUR", contract)
        self.assertIn("15.11.2024", contract)
        self.assertIn("Cluj-Napoca", contract)
        self.assertIn("Taxele de înmatriculare", contract)
        self.assertIn("ştampilă", contract)

    def test_format_contract_fills_missing_terms_with_default(self):
        contract_data = self.build_sample_contract()
        contract_data.additional_terms = None
        contract = format_contract(contract_data)

        self.assertIn("legislației rutiere, fiscale și de înmatriculare", contract)


if __name__ == "__main__":
    unittest.main()
