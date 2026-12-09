# Wzorce projektowe w ShopFlow

## Simple Factory – tworzenie kanału powiadomień

### Problem

Wcześniej `main.py` bezpośrednio wybierał konkretną implementację powiadomień, np. `SmsSender()`. Wraz z dodawaniem kolejnych kanałów (e-mail, SMS, push) logika wyboru mogłaby rozrastać się w miejscu konfiguracji aplikacji.

### Rozwiązanie

`NotificationSenderFactory` centralizuje tworzenie obiektów implementujących `INotificationSender`.

```python
notifier = NotificationSenderFactory.create("sms")
```

Fabryka obsługuje obecnie kanały `sms` i `email`. Nieznany kanał powoduje czytelny `ValueError`. Wybór można skonfigurować zmienną środowiskową `SHOPFLOW_NOTIFICATION_CHANNEL`; domyślnie używany jest SMS.

### Korzyści

- kod uruchomieniowy nie musi znać klas konkretnych nadawców;
- tworzenie i wybór implementacji są w jednym miejscu;
- dodanie kolejnego kanału wymaga rozszerzenia fabryki;
- `PlaceOrderUseCase` pozostaje zależny od abstrakcji `INotificationSender`, a nie od konkretnego dostawcy;
- fabrykę można testować niezależnie od procesu składania zamówienia.

### Dodanie nowego kanału

1. Utwórz klasę implementującą `INotificationSender`.
2. Dodaj ją do mapy `senders` w `NotificationSenderFactory`.
3. Wybierz nowy kanał przez `SHOPFLOW_NOTIFICATION_CHANNEL`.

Przykład uruchomienia:

```powershell
$env:SHOPFLOW_NOTIFICATION_CHANNEL = "email"
python main.py
```

## Testy

Testy fabryki sprawdzają tworzenie obu obsługiwanych nadawców, normalizację wielkości liter i białych znaków oraz odrzucanie nieobsługiwanej nazwy kanału.
