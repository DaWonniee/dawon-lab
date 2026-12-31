import argparse

PRODUCTS = {
    "A01": {"name": "수납 바스켓 2개입", "price": 17900, "seller": "A", "stock": 8},
    "A02": {"name": "서랍 칸막이 4개입", "price": 7900, "seller": "A", "stock": 8},
    "B01": {"name": "대용량 샴푸", "price": 12900, "seller": "B", "stock": 8},
    "B02": {"name": "핸드워시", "price": 8900, "seller": "B", "stock": 8},
    "C01": {"name": "손목 보호대", "price": 14900, "seller": "C", "stock": 8},
    "C02": {"name": "스포츠 양말 3켤레", "price": 6900, "seller": "C", "stock": 8},
}

SELLERS = {
    "A": {"name": "모아리빙", "threshold": 25000, "fee": 3000,
          "coupon": "10% 할인 · 최대 4,000원", "min_amount": 20000, "rate": 10, "cap": 4000},
    "B": {"name": "매일케어", "threshold": 20000, "fee": 2500,
          "coupon": "1,500원 할인", "min_amount": 20000, "amount": 1500},
    "C": {"name": "워크핏", "threshold": 0, "fee": 0,
          "coupon": "2,000원 할인", "min_amount": 30000, "amount": 2000},
}

SAMPLE = {"A01": 1, "A02": 1, "B01": 1, "B02": 1}


def check_item(sku, quantity):
    if not isinstance(sku, str) or sku not in PRODUCTS:
        raise ValueError("목록에 없는 상품 코드입니다.")
    # isinstance(True, int)도 True라 여기선 type으로 확인
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("수량은 1 이상의 정수로 입력해 주세요.")
    if quantity > PRODUCTS[sku]["stock"]:
        raise ValueError(f"{sku} 재고는 {PRODUCTS[sku]['stock']}개입니다.")


def add_item(cart, sku, quantity):
    check_item(sku, quantity)
    total = cart.get(sku, 0) + quantity
    # 7개 담고 2개 더 담으면? 합친 수량으로 한 번 더 체크
    check_item(sku, total)
    cart[sku] = total


def seller_totals(cart):
    # 묶음배송이라 같은 판매자끼리 먼저 합산
    totals = {}
    for sku, quantity in cart.items():
        check_item(sku, quantity)
        product = PRODUCTS[sku]
        seller = product["seller"]
        totals[seller] = totals.get(seller, 0) + product["price"] * quantity
    return totals


def coupon_value(rule, subtotal):
    # 쿠폰 사용 조건은 항상 할인 전 금액
    if subtotal < rule["min_amount"]:
        return 0
    if "rate" in rule:
        # A는 원 미만 버림, 최대 4천 원까지
        return min(subtotal * rule["rate"] // 100, rule["cap"])
    return rule["amount"]


def shipping_fee(rule, subtotal, discount, before):
    # before가 True면 할인 전, 기본값은 할인 후
    basis = subtotal if before else subtotal - discount
    return 0 if basis >= rule["threshold"] else rule["fee"]


def quote(cart, coupons=(), before=False):
    if not isinstance(cart, dict) or type(before) is not bool:
        raise ValueError("장바구니 또는 배송 기준을 확인해 주세요.")
    if not isinstance(coupons, (list, tuple, set, frozenset)) or any(
        not isinstance(s, str) or s not in SELLERS for s in coupons
    ):
        raise ValueError("쿠폰은 판매자 코드 목록으로 선택해 주세요.")
    totals = seller_totals(cart)
    groups = []
    best = []
    for seller, subtotal in sorted(totals.items()):
        rule = SELLERS[seller]
        value = coupon_value(rule, subtotal)
        # A 쿠폰을 쓰면 배송비가 다시 붙는 경우도 있음
        original_fee = shipping_fee(rule, subtotal, 0, before)
        coupon_fee = shipping_fee(rule, subtotal, value, before)
        without_coupon = subtotal + original_fee
        with_coupon = subtotal - value + coupon_fee
        # 결제액이 같으면 쿠폰은 남겨 두기
        if with_coupon < without_coupon:
            best.append(seller)
        applied = seller in coupons and value > 0
        groups.append({
            "seller": seller, "subtotal": subtotal, "eligible": value > 0,
            "applied": applied, "discount": value if applied else 0,
            "shipping": coupon_fee if applied else original_fee,
            "paid": with_coupon if applied else without_coupon,
            "without_coupon": without_coupon, "with_coupon": with_coupon,
        })
    return {
        "groups": groups,
        "subtotal": sum(g["subtotal"] for g in groups),
        "discount": sum(g["discount"] for g in groups),
        "shipping": sum(g["shipping"] for g in groups),
        "paid": sum(g["paid"] for g in groups),
        "best": best,
        # 판매자끼리 쿠폰이나 배송비가 묶이지 않을 때만 가능
        "best_paid": sum(min(g["without_coupon"], g["with_coupon"]) for g in groups),
    }


def receipt(cart, coupons, before=False):
    bill = quote(cart, coupons, before)
    print("판매자 | 상품 합계 | 할인 | 배송비 | 결제액")
    for g in bill["groups"]:
        name = SELLERS[g["seller"]]["name"]
        print(f"{name} | {g['subtotal']:,} | {g['discount']:,} | {g['shipping']:,} | {g['paid']:,}")
    print(f"결제액 {bill['paid']:,}원 · 추천 쿠폰 {', '.join(bill['best']) or '없음'}"
          f" · 최저 결제액 {bill['best_paid']:,}원")


def interactive():
    # while 안에 두면 다음 상품 담을 때 앞에 담은 게 사라짐
    cart = {}
    print("상품 코드와 수량을 입력하거나 아래 명령을 선택해 주세요.")
    for sku, p in PRODUCTS.items():
        print(sku, SELLERS[p['seller']]['name'], p['name'], f"{p['price']:,}원")
    print("예시 A01 1 / 삭제 A01 / 비교 / 예시 / 초기화 / 종료")
    while True:
        parts = input("장바구니 > ").strip().upper().split()
        if parts == ["종료"]:
            break
        if parts == ["초기화"]:
            cart.clear()
        elif parts == ["예시"]:
            # 수량 바꿔도 예시 장바구니는 그대로
            cart = SAMPLE.copy()
        elif parts == ["비교"]:
            for title, coupons in (("쿠폰 없음", []), ("사용 가능한 쿠폰 모두 적용", list(SELLERS))):
                print(title)
                receipt(cart, coupons)
            continue
        elif len(parts) == 2 and parts[0] == "삭제":
            cart.pop(parts[1], None)
        elif len(parts) == 2:
            try:
                quantity = int(parts[1])
            except ValueError:
                print("정수 수량을 입력해 주세요.")
                continue
            try:
                add_item(cart, parts[0], quantity)
            except ValueError as error:
                print(error)
        else:
            print("상품 코드와 수량 또는 명령어를 확인해 주세요.")
        print(cart)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="모아마켓 장바구니")
    parser.add_argument("--demo", action="store_true", help="예시 장바구니로 계산")
    if parser.parse_args().demo:
        receipt(SAMPLE, ["A", "B"])
    else:
        try:
            interactive()
        except (EOFError, KeyboardInterrupt):
            print()
