# AutoContract

Generator simplu pentru contracte de vânzare-cumpărare auto în limba română. Aplicația citește un fișier JSON cu datele părților
 și ale vehiculului și produce un contract gata de tipărire, structurat similar modelului tipizat ITL 054 (include spații dedicate pentru ștampilele organelor fiscale și ale serviciului public comunitar regim permise de conducere și înmatriculare).

## Utilizare rapidă

1. Rulează generatorul cu un fișier de intrare JSON (nu sunt necesare dependențe externe, doar Python standard library):

```bash
python -m autocontract.cli sample_contract.json --output contract.txt
```

Dacă nu specifici `--output`, contractul este afișat direct în consolă.

### Cum verific că funcționează

1. Generează contractul de probă folosind fișierul inclus:

   ```bash
   python -m autocontract.cli sample_contract.json
   ```

   Vei vedea în consolă textul complet al contractului, inclusiv spațiile dedicate pentru ștampile.

2. Dacă vrei să păstrezi rezultatul într-un fișier, adaugă opțiunea `--output` și deschide fișierul generat pentru a-l imprima sau trimite mai departe:

   ```bash
   python -m autocontract.cli sample_contract.json --output contract.txt
   cat contract.txt | head -n 20
   ```

3. Poți confirma că formatul rămâne stabil rulând testele unitare:

   ```bash
   python -m unittest discover -s tests
   ```

## Structura fișierului JSON

```json
{
  "seller": {
    "full_name": "Nume Prenume Vânzător",
    "address": "Adresă completă",
    "id_series": "CI/BI/PAS",
    "id_number": "Număr document",
    "cnp": "CNP/CUI (opțional)",
    "phone": "Telefon (opțional)"
  },
  "buyer": {
    "full_name": "Nume Prenume Cumpărător",
    "address": "Adresă completă",
    "id_series": "CI/BI/PAS",
    "id_number": "Număr document",
    "cnp": "CNP/CUI (opțional)",
    "phone": "Telefon (opțional)"
  },
  "vehicle": {
    "make": "Marcă",
    "model": "Model",
    "year": 2020,
    "vin": "VIN",
    "registration_number": "Număr înmatriculare",
    "mileage": 120000
  },
  "price": 15000,
  "currency": "EUR",
  "payment_method": "numerar / transfer bancar",
  "contract_date": "2024-11-15",
  "location": "Localitate",
  "additional_terms": "Clauze suplimentare (opțional)"
}
```

Un exemplu complet este disponibil în `sample_contract.json`.

## Testare

Rularea testelor unitare:

```bash
python -m unittest discover -s tests
```

### Interfață web, conturi și export PDF cu Stripe

Aplicația include o interfață web simplă (server WSGI din standard library) care poate:

* genera contractul în browser;
* crea un cont de membru (primești 1 credit gratuit);
* iniția top-up de credite prin Stripe (dacă `STRIPE_SECRET_KEY` este prezentă, altfel se folosește o simulare locală);
* exporta contractul în PDF (consumă 1 credit).

```bash
python -m autocontract.web
```

Deschide `http://localhost:5000` și parcurge pașii:

1. Creează un cont rapid (primul buton din secțiunea „Creează cont”).
2. Dacă ai un cont Stripe configurat, setează `STRIPE_SECRET_KEY` în mediu pentru sesiuni reale de plată; fără ea aplicația adaugă credite printr-o simulare.
3. Completează formularul de contract și apasă „Generează PDF (1 credit)” pentru a descărca fișierul PDF.
