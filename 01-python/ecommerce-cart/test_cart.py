# 장바구니 수량과 판매자별 할인·배송비 계산 검증

import unittest
from copy import deepcopy
from unittest.mock import patch

from cart import PRODUCTS, SELLERS, add_item, quote


class CartTest(unittest.TestCase):
    def test_accumulate_up_to_stock(self):
        # 같은 상품을 두 번 담았을 때 재고 한도인 8개까지 수량 누적
        cart = {}
        add_item(cart, "A01", 3)
        add_item(cart, "B01", 1)
        add_item(cart, "A01", 5)
        self.assertEqual(cart, {"A01": 8, "B01": 1})

    def test_invalid_add_keeps_the_cart(self):
        # subTest로 입력별 예외 발생과 기존 수량 유지 여부 확인
        for sku, quantity in [("A01", 2), ("B01", 9), ("X01", 1), ("B01", 0),
                              ("B01", -1), ("B01", True), ("B01", 1.5), ("B01", "2")]:
            with self.subTest(sku=sku, quantity=quantity):
                cart = {"A01": 7}
                with self.assertRaises(ValueError):
                    add_item(cart, sku, quantity)
                self.assertEqual(cart, {"A01": 7})

    def test_quote_checks_input_even_without_add_item(self):
        # 장바구니를 직접 넘겨도 잘못된 입력에 ValueError가 발생하는지 검증
        for cart in [{"X01": 1}, {"A01": True}, {"A02": 1.5}, {"A01": 9},
                     {"A01": 0}, {"C02": -1}]:
            with self.subTest(cart=cart), self.assertRaises(ValueError):
                quote(cart)
        with self.assertRaises(ValueError):
            quote({"A01": 1}, coupons=["X"])

    def test_empty_cart(self):
        bill = quote({})
        self.assertEqual(bill["groups"], [])
        self.assertEqual(bill["best"], [])
        for name in ("subtotal", "discount", "shipping", "paid", "best_paid"):
            self.assertEqual(bill[name], 0)

    def test_each_seller_has_a_separate_shipping_threshold(self):
        # 전체 합계는 3만 원을 넘지만 판매자별 무료배송 기준은 모두 미달
        bill = quote({"A01": 1, "B01": 1}, coupons=["A", "B"])
        fees = {group["seller"]: group["shipping"] for group in bill["groups"]}
        self.assertEqual(fees, {"A": 3000, "B": 2500})
        self.assertEqual((bill["subtotal"], bill["discount"], bill["paid"]), (30800, 0, 36300))
        self.assertTrue(all(not group["eligible"] and not group["applied"]
                            for group in bill["groups"]))

    def test_seller_a_coupon_can_increase_payment(self):
        # 배송비가 할인액보다 420원 클 때 A 쿠폰을 추천에서 제외하는지 확인
        bill = quote({"A01": 1, "A02": 1}, coupons=["A"])
        group = bill["groups"][0]
        self.assertEqual((group["subtotal"], group["discount"], group["shipping"]),
                         (25800, 2580, 3000))
        self.assertEqual((group["without_coupon"], group["with_coupon"]), (25800, 26220))
        self.assertEqual(bill["paid"] - bill["best_paid"], 420)
        self.assertEqual(bill["best"], [])

    def test_shipping_cutoff_after_discount_includes_exact_threshold(self):
        # patch.dict로 단가를 잠시 바꿔 할인 후 19,999원과 20,000원의 배송비 비교
        for price, fee in [(21499, 2500), (21500, 0)]:
            with self.subTest(price=price), patch.dict(PRODUCTS["B01"], price=price):
                group = quote({"B01": 1}, coupons=["B"])["groups"][0]
                self.assertEqual((group["discount"], group["shipping"]), (1500, fee))
                self.assertEqual(group["paid"], price - 1500 + fee)

    def test_rate_rounds_down_and_stops_at_cap(self):
        # 정률 할인 시 원 미만 버림과 최대 할인액 4,000원 적용 여부 확인
        with patch.dict(PRODUCTS["A01"], price=29999):
            self.assertEqual(quote({"A01": 1}, coupons=["A"])["discount"], 2999)
        self.assertEqual(quote({"A01": 3}, coupons=["A"])["discount"], 4000)

    def test_repeated_quotes_leave_quantities_and_prices_unchanged(self):
        cart = {"C02": 1, "A02": 3, "A01": 1}
        coupons = ["C", "A"]
        # deepcopy로 중첩 딕셔너리까지 복사해 반복 계산 전후의 원본 비교
        original = deepcopy((cart, coupons, PRODUCTS, SELLERS))
        first = quote(cart, coupons)
        quote(cart, before=True)
        self.assertEqual(quote(cart, coupons), first)
        self.assertEqual((cart, coupons, PRODUCTS, SELLERS), original)


if __name__ == "__main__":
    unittest.main()
