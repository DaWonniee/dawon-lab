from itertools import combinations
import argparse
from cart import SAMPLE, quote


def compare(cart, before=False):
    groups = quote(cart, before=before)["groups"]
    available = [g["seller"] for g in groups if g["eligible"]]
    results = []
    # 쿠폰 안 쓰는 경우도 있어서 0장부터
    for count in range(len(available) + 1):
        for selected in combinations(available, count):
            bill = quote(cart, selected, before)
            results.append({"coupons": list(selected), "paid": bill["paid"]})
    # 같은 금액이면 쿠폰을 적게 쓰는 쪽부터
    return sorted(results, key=lambda r: (r["paid"], len(r["coupons"]), r["coupons"]))


def main():
    parser = argparse.ArgumentParser(description="쿠폰 조합별 장바구니 결제액 비교")
    parser.add_argument("--before", action="store_true", help="할인 전 금액으로 무료배송 판정")
    parser.add_argument("--sport", action="store_true", help="워크핏 손목 보호대 2개와 양말 1개 추가")
    args = parser.parse_args()
    cart = SAMPLE.copy()
    if args.sport:
        # C 쿠폰까지 쓸 수 있으면 조합이 4개에서 8개로
        cart.update({"C01": 2, "C02": 1})
    print("무료배송 판정 ·", "할인 전" if args.before else "할인 후")
    print("쿠폰 | 결제액 | 최저가와 차이")
    choices = compare(cart, args.before)
    minimum = choices[0]["paid"]
    for row in choices:
        names = "+".join(row["coupons"]) or "없음"
        print(f"{names} | {row['paid']:,}원 | {row['paid'] - minimum:,}원")


if __name__ == "__main__":
    main()
