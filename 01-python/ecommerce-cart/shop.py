# 상품 이미지와 판매자별 계산 결과를 하나의 HTML 파일로 구성
import argparse
import base64
from itertools import product
import json
from pathlib import Path
import tempfile
import webbrowser

from cart import PRODUCTS, SELLERS, SAMPLE, quote


def seller_options():
    # 화면에서 수량과 쿠폰을 바꿀 때 조회할 계산표 생성
    options = {}
    for seller in SELLERS:
        # 리스트 컴프리헨션과 언패킹 | 판매자별 상품 코드 두 개 추출
        first, second = [sku for sku, item in PRODUCTS.items() if item["seller"] == seller]
        # range의 끝값은 제외되므로 재고 수량까지 포함하려면 1 추가
        levels = range(PRODUCTS[first]["stock"] + 1)
        others = range(PRODUCTS[second]["stock"] + 1)
        # product로 두 상품의 가능한 수량 조합 생성
        for a, b in product(levels, others):
            if a == b == 0:
                continue  # 두 상품 모두 담지 않은 판매자는 계산에서 제외
            cart = {}
            if a:
                cart[first] = a
            if b:
                cart[second] = b
            # 쿠폰 선택 여부와 무료배송 판단 시점을 조합한 네 가지 경우
            for used, before in product((0, 1), repeat=2):
                bill = quote(cart, [seller] if used else [], bool(before))
                # f-string으로 조회 키 생성 | A/1/1/1/0은 각 1개, 쿠폰 사용, 할인 후 기준
                key = f"{seller}/{a}/{b}/{used}/{before}"
                options[key] = bill["groups"][0]
    return options


def render(ui):
    # 딕셔너리 언패킹으로 상품 코드와 상세 정보 합치기
    products = [{"sku": sku, **item} for sku, item in PRODUCTS.items()]
    pictures = {}
    for sku in PRODUCTS:
        # 별도 이미지 파일 없이 표시할 수 있도록 SVG를 Base64 문자열로 변환
        image = (ui / "assets" / f"{sku}.svg").read_bytes()
        pictures[sku] = "data:image/svg+xml;base64," + base64.b64encode(image).decode("ascii")
    payload = {
        "offlineData": {"products": products, "sellers": SELLERS, "cart": SAMPLE},
        "pictures": pictures, "options": seller_options(),
    }
    # 브라우저에서 읽을 수 있도록 상품 정보와 계산표를 JSON 문자열로 변환
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    template = (ui / "index.html").read_text(encoding="utf-8")
    # 상품명 등의 꺾쇠가 HTML 태그로 해석되지 않도록 치환한 뒤 템플릿에 삽입
    return template.replace("/*MARKET_DATA*/null", text.replace("<", "\\u003c"))


def main():
    parser = argparse.ArgumentParser(description="모아마켓 오프라인 장바구니")
    parser.add_argument("--open", action="store_true", help="완성한 장바구니를 브라우저에서 열기")
    parser.add_argument("--output", type=Path, help="지정하지 않으면 임시 폴더에 생성")
    args = parser.parse_args()
    path = args.output
    if path is None:
        # 저장 경로를 지정하지 않으면 실행할 때마다 새 임시 폴더 생성
        path = Path(tempfile.mkdtemp(prefix="moa-market-")) / "Moa_Market.html"
    path = path.expanduser().resolve()
    html = render(Path(__file__).resolve().parent / "ui")
    # 파일 입출력 | x 모드로 덮어쓰기 방지, with 블록을 벗어나면 자동 닫기
    with path.open("x", encoding="utf-8") as f:
        f.write(html)
    print("장바구니 파일", path)
    if args.open:
        webbrowser.open(path.as_uri())  # --open 선택 시 기본 브라우저에서 장바구니 열기


if __name__ == "__main__":
    main()
