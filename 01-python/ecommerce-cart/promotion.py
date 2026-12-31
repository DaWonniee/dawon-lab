# 상품기획·마케팅 실무에 연결해 보기
# 배송비까지 포함한 최저가 쿠폰 조합 찾기
from itertools import combinations
import argparse
from cart import SAMPLE, quote  # 기본 장바구니와 결제 계산 함수 재사용


def compare(cart, before=False):
    # 같은 장바구니에서 쿠폰 조합별 최종 결제액 비교
    groups = quote(cart, before=before)["groups"]
    # 리스트 컴프리헨션으로 쿠폰 사용 조건을 충족한 판매자만 추출
    available = [g["seller"] for g in groups if g["eligible"]]
    results = []
    # 중첩 반복문 | 쿠폰을 한 장도 쓰지 않는 경우부터 전부 쓰는 경우까지 비교
    for count in range(len(available) + 1):
        for selected in combinations(available, count):  # A+B와 B+A는 같은 조합으로 처리
            bill = quote(cart, selected, before)
            results.append({"coupons": list(selected), "paid": bill["paid"]})
    # lambda로 정렬 기준 지정 | 결제액이 같으면 쿠폰 수가 적은 순, 그다음 판매자 코드순
    return sorted(results, key=lambda r: (r["paid"], len(r["coupons"]), r["coupons"]))


def main():
    # 명령행 옵션으로 무료배송 판단 시점과 장바구니 구성 변경
    parser = argparse.ArgumentParser(description="쿠폰 조합별 장바구니 결제액 비교")
    parser.add_argument("--before", action="store_true", help="할인 전 금액으로 무료배송 판정")
    parser.add_argument("--sport", action="store_true", help="워크핏 손목 보호대 2개와 양말 1개 추가")
    args = parser.parse_args()
    cart = SAMPLE.copy()
    if args.sport:
        cart.update({"C01": 2, "C02": 1})  # 워크핏 상품 추가로 쿠폰 조합 4개 → 8개
    print("무료배송 판정 ·", "할인 전" if args.before else "할인 후")
    print("쿠폰 | 결제액 | 최저가와 차이")
    choices = compare(cart, args.before)
    minimum = choices[0]["paid"]  # 오름차순으로 정렬한 첫 항목에서 최저가 추출
    for row in choices:
        names = "+".join(row["coupons"]) or "없음"  # 빈 목록은 쿠폰 없음으로 표시
        print(f"{names} | {row['paid']:,}원 | {row['paid'] - minimum:,}원")


# 직접 실행할 때만 쿠폰 비교표 출력
if __name__ == "__main__":
    main()
