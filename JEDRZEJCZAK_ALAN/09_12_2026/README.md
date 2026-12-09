# ShopFlow — zamówienia i wzorzec Obserwator

ShopFlow to szkolny projekt w Pythonie. Demo sprawdza dostępność laptopa, zapisuje zamówienie w SQLite i wyświetla potwierdzenie. W tej wersji zapis zamówienia publikuje zdarzenie `OrderPlaced`. Jedna reakcja wysyła symulowane potwierdzenie, a druga, opcjonalna, dopisuje zamówienie do dziennika.

## Uruchomienie

Rozpakuj ZIP i otwórz terminal w katalogu z plikiem `main.py`. Wystarczy Python 3.11 lub nowszy. Aplikację i testy `unittest` uruchomisz bez instalowania pakietów.

| Co chcesz sprawdzić? | Polecenie |
| --- | --- |
| Złożenie zamówienia z domyślnym potwierdzeniem SMS | `python main.py` |
| Potwierdzenie e-mail i wpis do dziennika dla tego samego zamówienia | `python main.py --channel email --audit` |
| Wszystkie testy jednostkowe i integracyjne | `python -m unittest discover -v` |

Przy pierwszym uruchomieniu powstanie baza `shopflow.db`. Flaga `--audit` włącza dopisywanie do `order_audit.jsonl`. Każdy wiersz tego pliku zawiera typ zdarzenia, identyfikator zamówienia i czas UTC. Porównaj identyfikator z tym, który wyświetlił się w terminalu. Oba kanały powiadomień są symulowane i wypisują komunikaty w konsoli.

Projekt nadal można testować w pytest, instalując pakiety poleceniem `python -m pip install -r requirements.txt` i uruchamiając `python -m pytest`.

## Gdzie jest wzorzec?

| Plik | Rola |
| --- | --- |
| `application/use_cases.py` | Sprawdza stan magazynowy, zapisuje zamówienie i publikuje zdarzenie. |
| `application/order_events.py` | Definiuje dane zdarzenia oraz subskrybowanie, publikację i wypisywanie obserwatorów. |
| `application/notifications.py` | Po zdarzeniu pobiera dane kontaktowe klienta i zleca wysyłkę potwierdzenia. |
| `infrastructure/audit.py` | Dopisuje wpis do dziennika. |
| `main.py` | Wybiera kanał potwierdzenia i rejestruje obserwatorów. |

[Krótka notatka projektowa](docs/observer.md) wyjaśnia wybór wzorca, zachowanie przy błędzie i sposób dodania kolejnej reakcji.

## Projekt bazowy

Projekt oparto na [ShopFlow](https://github.com/python-projects-fernando/shopflow), przykładzie do książki *SOLID Principles in Python* autorstwa Fernando Antunes de Magalhãesa. Oryginalny opis i diagram architektury w katalogu `docs` dotyczą wersji bazowej. Ścieżka zamówienia w dostarczonym kodzie nie pobiera płatności i nie pomniejsza stanu magazynowego.

© 2025 Fernando Antunes de Magalhães. For educational and reference use. Code may be reused with attribution.
