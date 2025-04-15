from unittest import TestCase

from strategy import add_orders_sorted


class Test(TestCase):

    # Test inserting a buy order when the sorted order book is empty.
    # Test inserting a sell order into an empty order book.
    def test_empty_sell(self):
        orders = []
        add_orders_sorted(orders, [(100, -5)])
        self.assertEqual(orders, [[100, -5]])

    # Test adding a sell order when the order book represents a short position (is_short True).
    # The orders should be kept in descending order by price.
    def test_sell_with_short_orders(self):
        orders = [[110, -10], [100, -5]]
        add_orders_sorted(orders, [(105, -3)])
        self.assertEqual(orders, [[110, -10], [105, -3], [100, -5]])

    # Test reducing a long (buy) position with a moderate sell volume.
    # This branch removes volume from the lowest-price order.
    def test_sell_reduce_long(self):
        orders = [[90, 5], [100, 10]]
        add_orders_sorted(orders, [(95, -3)])
        # The first order (90,5) should be reduced to (90,2)
        self.assertEqual(orders, [[90, 2], [100, 10]])

    # Test reducing a long position when the sell volume removes an entire order and then part of the next.
    def test_sell_reduce_long_overflow(self):
        orders = [[90, 5], [100, 10]]
        add_orders_sorted(orders, [(95, -8)])
        # First order (90,5) is removed; then second order (100,10) becomes (100,7)
        self.assertEqual(orders, [[100, 7]])

    # Test selling when the sell volume exceeds the available orders so that a new order is appended.
    def test_sell_reduce_long_remaining(self):
        orders = [[90, 5]]
        add_orders_sorted(orders, [(80, -10)])
        # Order at 90 is completely removed, and the remaining negative volume (-5) is appended.
        self.assertEqual(orders, [[80, -5]])

    # Test covering part of a short position (buy order when is_short True).
    def test_buy_cover_short(self):
        orders = [[110, -10], [105, -5]]
        add_orders_sorted(orders, [(100, 7)])
        # For the first order: -10 + 7 = -3, so update first order.
        self.assertEqual(orders, [[110, -3], [105, -5]])

    # Test covering a short position when the buy volume is very large.
    def test_buy_cover_short_overflow(self):
        orders = [[110, -10], [105, -5]]
        add_orders_sorted(orders, [(100, 20)])
        # In this branch, the orders get popped and the remaining (buy) volume is appended.
        # Calculation: first order: -10 gets covered, remaining volume = 20 - 10 = 10;
        # second order: -5 gets covered, remaining volume = 10 - 5 = 5;
        # then append [100, 5].
        self.assertEqual(orders, [[100, 5]])

    # Test inserting a new buy order (volume > 0) when the order book is long orders (is_short False),
    # inserting it in the correct ascending order.
    def test_buy_insertion_in_long_orders(self):
        orders = [[80, 10], [90, 5]]
        add_orders_sorted(orders, [(85, 3)])
        self.assertEqual(orders, [[80, 10], [85, 3], [90, 5]])

    # Test appending a new buy order when its price is higher than any existing order.
    def test_buy_append_long_orders(self):
        orders = [[80, 10], [90, 5]]
        add_orders_sorted(orders, [(95, 3)])
        self.assertEqual(orders, [[80, 10], [90, 5], [95, 3]])

    # position_detailed [[10002, -1], [10000, -5], [10000, -3]]\nnew_trades [[9998, 3]]
    def test_buy_append_long_orders_with_trades(self):
        orders = [[10002, -1], [10000, -5], [10000, -3]]
        add_orders_sorted(orders, [(9998, 3)])
        self.assertEqual(orders, [[10000, -3], [10000, -3]])

    def test_buy_append_long_orders_with_trades_overflow(self):
        orders = [[10002, -1], [10000, -5], [10000, -3]]
        add_orders_sorted(orders, [(9998, 10)])
        self.assertEqual(orders, [[9998, 1]])

    def test_add_multiple_long_orders(self):
        orders = [[10002, -1], [10000, -5], [10000, -3]]
        add_orders_sorted(orders, [(9998, 3), (10000, 2), (9997, 1)])
        self.assertEqual(orders, [[10000, -3]])
