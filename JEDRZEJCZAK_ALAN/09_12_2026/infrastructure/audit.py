import json
from datetime import datetime, timezone
from pathlib import Path

from application.order_events import OrderPlaced


def append_order_audit(event: OrderPlaced, *, path: Path) -> None:
    entry = {
        "event": "OrderPlaced",
        "order_id": event.order_id,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    with path.open("a", encoding="utf-8") as stream:
        print(json.dumps(entry), file=stream)
