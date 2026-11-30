# Automotive Service Management System

Rozwiązanie zadania praktycznego (M2 Databases — SQLite, SQL, Python `service.py`, FastAPI, testy jednostkowe).

## Struktura projektu

- `database/schema.sql` — schemat bazy danych SQLite wraz z więzami integralności (`PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK`), indeksami oraz włączeniem `PRAGMA foreign_keys = ON`.
- `queries.sql` — zapytania SQL do zadań 1–7 wraz z komentarzami zawierającymi numer i treść zadania.
- `service.py` — warstwa logiki biznesowej oparta wyłącznie na wbudowanym module `sqlite3` (bez ORM).
- `models.py` — modele żądań i odpowiedzi Pydantic dla FastAPI.
- `main.py` — aplikacja FastAPI udostępniająca endpointy `/orders`, `/orders/{order_id}/services`, `/orders/{order_id}/complete` oraz `/orders/{order_id}` (delegująca logikę do `service.py`).
- `test_service.py` — testy jednostkowe w bazie w pamięci (`:memory:`) z pełną izolacją i weryfikacją nienaruszalności danych przy błędach.

## Uruchamianie testów

```bash
python3 -m unittest discover -v
```

## Uruchamianie API (FastAPI)

```bash
uvicorn main:app --reload
```
