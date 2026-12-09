from unittest import TestCase
from unittest.mock import Mock

from application.order_events import OrderPlaced, OrderPlacedEvents


class OrderPlacedEventsTests(TestCase):
    def setUp(self):
        self.events = OrderPlacedEvents()
        self.event = OrderPlaced("order-1", "customer-1")

    def test_publish_without_subscribers(self):
        self.assertIsNone(self.events.publish(self.event))

    def test_subscribe_twice_delivers_once_and_unsubscribe_stops_delivery(self):
        first, second = Mock(), Mock()
        self.events.subscribe(first)
        self.events.subscribe(first)
        self.events.subscribe(second)
        self.events.publish(self.event)
        self.events.unsubscribe(first)
        next_event = OrderPlaced("order-2", "customer-2")
        self.events.publish(next_event)
        first.assert_called_once_with(self.event)
        self.assertEqual([call.args[0] for call in second.call_args_list], [self.event, next_event])

    def test_unsubscribing_during_delivery_takes_effect_on_next_event(self):
        second = Mock()

        def first(event):
            self.events.unsubscribe(first)
            self.events.unsubscribe(second)

        self.events.subscribe(first)
        self.events.subscribe(second)
        self.events.publish(self.event)
        self.events.publish(self.event)
        second.assert_called_once_with(self.event)

    def test_failure_is_propagated_and_later_subscriber_is_skipped(self):
        broken, later = Mock(side_effect=RuntimeError("offline")), Mock()
        self.events.subscribe(broken)
        self.events.subscribe(later)
        with self.assertRaisesRegex(RuntimeError, "offline"):
            self.events.publish(self.event)
        broken.assert_called_once_with(self.event)
        later.assert_not_called()
