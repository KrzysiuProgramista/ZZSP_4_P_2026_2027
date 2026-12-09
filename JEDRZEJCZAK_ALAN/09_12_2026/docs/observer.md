# Dlaczego Obserwator?

**Co się zmienia?** Lista czynności wykonywanych po zapisie zamówienia. W bazowym ShopFlow metoda `execute()` zapisywała zamówienie, pobierała adres klienta i bezpośrednio wywoływała `send_confirmation()`. Dopisanie w tym miejscu audytu wiązałoby proces składania zamówienia z kolejnym szczegółem infrastruktury.

**Co zmieniono?** Zastosowano wzorzec Observer z lekcji 12 (slajdy 13–16). Po udanym zapisie `execute()` publikuje niemodyfikowalne zdarzenie `OrderPlaced(order_id, customer_id)`. Potwierdzenie i audyt mają osobne funkcje obsługi. Tylko potwierdzenie wymaga odczytu adresu e-mail. Kolejną reakcję można dopisać w `main.py` w kilku liniach.

```python
def show_order(event: OrderPlaced) -> None:
    print(f"Zapisano zamówienie {event.order_id}")

events.subscribe(show_order)
```

**Co pozostaje bez zmian?** Wywołanie `execute(customer_id, items)`, zwracany identyfikator, walidacja dostępności i domyślny komunikat SMS. Zmieniło się składanie obiektów w `main.py`. Drugim argumentem konstruktora `PlaceOrderUseCase` jest teraz obiekt `OrderPlacedEvents`. Wcześniej przekazywano obiekt wysyłający potwierdzenie.

**Jaki jest koszt?** Pełną listę skutków trzeba odczytać z rejestracji w `main.py`. Obserwatorzy działają w tym samym wątku, w kolejności rejestracji. Pierwszy wyjątek przerywa obsługę i trafia do wywołującego. Zamówienie pozostaje zapisane, a dalsi obserwatorzy nie zostają uruchomieni. Nie ma ponowień ani gwarancji dostarczenia po awarii programu. Przy braku towaru lub błędzie samego zapisu zdarzenie w ogóle nie powstaje.

**Jak to sprawdzić?** Testy w `tests/test_place_order.py` porównują identyfikator w zapisanym zamówieniu, potwierdzeniu i zdarzeniu oraz sprawdzają przypadki błędów. `tests/test_order_events.py` sprawdza rejestrację, wyrejestrowanie i wyjątki obserwatorów. `tests/test_demo.py` uruchamia aplikację w tymczasowym katalogu i sprawdza wynik w konsoli, SQLite oraz pliku audytu.
