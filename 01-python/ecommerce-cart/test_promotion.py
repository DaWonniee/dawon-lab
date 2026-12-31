import unittest
from itertools import product

from cart import quote
from promotion import compare


class PromotionTest(unittest.TestCase):
    def setUp(self):
        self.cart = {"A01": 1, "A02": 1, "B01": 1, "B02": 1}

    def test_all_coupons_are_not_always_cheapest(self):
        self.assertEqual(compare(self.cart), [
            {"coupons": ["B"], "paid": 46100},
            {"coupons": ["A", "B"], "paid": 46520},
            {"coupons": [], "paid": 47600},
            {"coupons": ["A"], "paid": 48020},
        ])

    def test_before_discount_changes_the_cheapest_choice(self):
        # 무료배송 기준만 할인 전으로 바꾸면 B에서 A+B로
        bill = quote(self.cart, coupons=["A", "B"], before=True)
        self.assertEqual((bill["subtotal"], bill["discount"], bill["shipping"]),
                         (47600, 4080, 0))
        self.assertEqual(bill["paid"], 43520)
        self.assertEqual(compare(self.cart, before=True)[0],
                         {"coupons": ["A", "B"], "paid": 43520})

    def test_no_eligible_coupon(self):
        self.assertEqual(compare({}), [{"coupons": [], "paid": 0}])
        self.assertEqual(compare({"C01": 2}), [{"coupons": [], "paid": 29800}])

    def test_free_shipping_and_fixed_coupon(self):
        cart = {"C01": 2, "C02": 1}
        self.assertEqual(compare(cart), [
            {"coupons": ["C"], "paid": 34700},
            {"coupons": [], "paid": 36700},
        ])
        self.assertEqual(quote({"C02": 1})["shipping"], 0)

    def test_only_eligible_sellers_are_in_combinations(self):
        # C는 29,800원이라 쿠폰 쓰기엔 200원 부족
        cart = {"C01": 2, "B02": 1, "B01": 1}
        self.assertEqual(compare(cart), [
            {"coupons": ["B"], "paid": 50100},
            {"coupons": [], "paid": 51600},
        ])

    def test_three_sellers_independent_of_input_order(self):
        cart = {"C01": 3, "B02": 1, "B01": 1, "A02": 1, "A01": 1}
        rows = compare(cart)
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[0], {"coupons": ["B", "C"], "paid": 88800})
        self.assertEqual(rows, compare(dict(reversed(list(cart.items())))))
        self.assertEqual(quote(cart)["best"], ["B", "C"])

    def test_best_matches_minimum_across_shipping_rules_and_carts(self):
        baskets_a = [{}, {"A01": 1}, {"A01": 1, "A02": 1}, {"A02": 6}]
        baskets_b = [{}, {"B01": 1}, {"B01": 1, "B02": 1}]
        baskets_c = [{}, {"C01": 2}, {"C01": 3}]
        # 장바구니 36개 × 배송 기준 2가지로 추천가와 전체 조합 최저가 비교
        for a, b, c, before in product(baskets_a, baskets_b, baskets_c, (False, True)):
            cart = {**a, **b, **c}
            with self.subTest(cart=cart, before=before):
                bill = quote(cart, before=before)
                rows = compare(cart, before=before)
                minimum = min(rows, key=lambda row: (row["paid"], len(row["coupons"]), row["coupons"]))
                self.assertEqual(bill["best_paid"], minimum["paid"])
                self.assertEqual(bill["best"], minimum["coupons"])
                self.assertEqual(quote(cart, bill["best"], before=before)["paid"], bill["best_paid"])


if __name__ == "__main__":
    unittest.main()
