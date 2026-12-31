# 마켓 장바구니에 상품을 담고 판매자별 결제액 계산
# 상품 선택 > 상품 코드와 수량 확인 > 장바구니에 상품 추가 > 판매자별 상품 금액 합산 > 쿠폰 할인액 계산 > 배송비 계산 > 최종 결제 금액과 추천 쿠폰 비교 > 영수증

import argparse

# 데이터 정의 | 상품 정보와 판매자 정보, 샘플 장바구니 구성
# 중첩 딕셔너리 | 상품 코드를 키로 상품명, 단가, 판매자, 재고 관리
PRODUCTS = {
    "A01": {"name": "수납 바스켓 2개입", "price": 17900, "seller": "A", "stock": 8},
    "A02": {"name": "서랍 칸막이 4개입", "price": 7900, "seller": "A", "stock": 8},
    "B01": {"name": "대용량 샴푸", "price": 12900, "seller": "B", "stock": 8},
    "B02": {"name": "핸드워시", "price": 8900, "seller": "B", "stock": 8},
    "C01": {"name": "손목 보호대", "price": 14900, "seller": "C", "stock": 8},
    "C02": {"name": "스포츠 양말 3켤레", "price": 6900, "seller": "C", "stock": 8},
}

# 판매자별 쿠폰 사용 조건과 무료배송 기준을 따로 설정
SELLERS = {
    "A": {"name": "모아리빙", "threshold": 25000, "fee": 3000,
          "coupon": "10% 할인 · 최대 4,000원", "min_amount": 20000, "rate": 10, "cap": 4000},
    "B": {"name": "매일케어", "threshold": 20000, "fee": 2500,
          "coupon": "1,500원 할인", "min_amount": 20000, "amount": 1500},
    "C": {"name": "워크핏", "threshold": 0, "fee": 0,
          "coupon": "2,000원 할인", "min_amount": 30000, "amount": 2000},
}

SAMPLE = {"A01": 1, "A02": 1, "B01": 1, "B02": 1}  # 상품 코드별 주문 수량


def check_item(sku, quantity): # 상품 코드와 수량 검사
    # 조건문과 예외 처리 | 등록된 상품 코드만 허용
    if not isinstance(sku, str) or sku not in PRODUCTS:
        raise ValueError("목록에 없는 상품 코드입니다.")
    # 자료형 검사 | True와 False를 수량에서 제외하고 양의 정수만 허용
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("수량은 1 이상의 정수로 입력해 주세요.")
    if quantity > PRODUCTS[sku]["stock"]:
        raise ValueError(f"{sku} 재고는 {PRODUCTS[sku]['stock']}개입니다.")


def add_item(cart, sku, quantity): # 장바구니에 상품 추가
    check_item(sku, quantity)  # 이번에 입력한 수량 검사
    total = cart.get(sku, 0) + quantity  # 딕셔너리 get으로 기존 수량 조회, 기본값 0
    check_item(sku, total)  # 저장 전에 기존 수량까지 합쳐 재고 초과 확인
    cart[sku] = total


def seller_totals(cart):
    # 묶음배송 계산을 위해 같은 판매자의 상품 금액부터 합산
    totals = {}
    for sku, quantity in cart.items():  # for 반복문으로 상품 코드와 수량을 한 쌍씩 조회
        check_item(sku, quantity)
        product = PRODUCTS[sku]
        seller = product["seller"]
        totals[seller] = totals.get(seller, 0) + product["price"] * quantity
    return totals


def coupon_value(rule, subtotal):
    # 할인 전 상품 금액으로 쿠폰 사용 가능 여부 판단
    if subtotal < rule["min_amount"]:
        return 0
    if "rate" in rule:
        # 정률 할인 | 정수 나눗셈으로 원 미만 버림, min으로 할인 한도 적용
        return min(subtotal * rule["rate"] // 100, rule["cap"])
    return rule["amount"]  # 정액 할인


def shipping_fee(rule, subtotal, discount, before):
    # 조건 표현식으로 무료배송 기준을 할인 전(True)과 할인 후(False)로 전환
    basis = subtotal if before else subtotal - discount
    return 0 if basis >= rule["threshold"] else rule["fee"]  # 기준 금액과 같아도 무료배송


def quote(cart, coupons=(), before=False):
    # 장바구니와 쿠폰 선택을 받아 판매자별 결제 내역 계산
    if not isinstance(cart, dict) or type(before) is not bool:
        raise ValueError("장바구니 또는 배송 기준을 확인해 주세요.")
    # any로 잘못된 판매자 코드가 하나라도 있는지 검사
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
        # 쿠폰을 쓰면 무료배송이 해제될 수 있어 두 경우의 배송비를 각각 계산
        original_fee = shipping_fee(rule, subtotal, 0, before)
        coupon_fee = shipping_fee(rule, subtotal, value, before)
        without_coupon = subtotal + original_fee
        with_coupon = subtotal - value + coupon_fee
        # 배송비까지 포함한 결제액이 줄어들 때만 쿠폰 추천
        if with_coupon < without_coupon:
            best.append(seller)
        # 선택한 쿠폰 중 사용 조건을 충족한 쿠폰만 결제액에 반영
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
        "paid": sum(g["paid"] for g in groups),  # 선택한 쿠폰 기준 총 결제액
        "best": best,
        # 판매자별로 더 저렴한 금액을 골라 장바구니 최저가 계산
        "best_paid": sum(min(g["without_coupon"], g["with_coupon"]) for g in groups),
    }


def receipt(cart, coupons, before=False):
    # 판매자별 영수증과 추천 쿠폰 적용 시 최저 결제액 출력
    bill = quote(cart, coupons, before)
    print("판매자 | 상품 합계 | 할인 | 배송비 | 결제액")
    for g in bill["groups"]:
        name = SELLERS[g["seller"]]["name"]
        print(f"{name} | {g['subtotal']:,} | {g['discount']:,} | {g['shipping']:,} | {g['paid']:,}")
    print(f"결제액 {bill['paid']:,}원 · 추천 쿠폰 {', '.join(bill['best']) or '없음'}"
          f" · 최저 결제액 {bill['best_paid']:,}원")


def interactive():
    cart = {}  # 입력을 반복해도 수량이 유지되도록 반복문 밖에서 한 번만 생성
    print("상품 코드와 수량을 입력하거나 아래 명령을 선택해 주세요.")
    for sku, p in PRODUCTS.items():
        print(sku, SELLERS[p['seller']]['name'], p['name'], f"{p['price']:,}원")
    print("예시 A01 1 / 삭제 A01 / 비교 / 예시 / 초기화 / 종료")
    while True:
        # 문자열 처리 | 소문자 상품 코드를 대문자로 바꾸고 공백 기준으로 입력 분리
        parts = input("장바구니 > ").strip().upper().split()
        if parts == ["종료"]:
            break  # 입력 반복 종료
        if parts == ["초기화"]:
            cart.clear()
        elif parts == ["예시"]:
            cart = SAMPLE.copy()  # 예시 원본을 보존하기 위해 딕셔너리 복사
        elif parts == ["비교"]:
            # 같은 장바구니에서 쿠폰 미사용과 전체 적용 비교
            for title, coupons in (("쿠폰 없음", []), ("사용 가능한 쿠폰 모두 적용", list(SELLERS))):
                print(title)
                receipt(cart, coupons)
            continue
        elif len(parts) == 2 and parts[0] == "삭제":
            cart.pop(parts[1], None)  # 해당 상품 전체 삭제, 없는 코드는 무시
        elif len(parts) == 2:
            # 형 변환과 예외 처리 | 수량을 정수로 바꿀 수 없으면 다시 입력
            try:
                quantity = int(parts[1])
            except ValueError:
                print("정수 수량을 입력해 주세요.")
                continue
            try:
                add_item(cart, parts[0], quantity)
            except ValueError as error:  # 상품 코드나 재고 검사에서 발생한 오류 처리
                print(error)
        else:
            print("상품 코드와 수량 또는 명령어를 확인해 주세요.")
        print(cart)


# 이 파일을 직접 실행할 때만 예시 계산 또는 장바구니 입력 시작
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
