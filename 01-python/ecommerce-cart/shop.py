import argparse
import base64
from itertools import product
import json
from pathlib import Path
import tempfile
import webbrowser

from cart import PRODUCTS, SELLERS, SAMPLE, quote


def seller_options():
    options = {}
    for seller in SELLERS:
        # 판매자마다 상품 2종, 각각 0~8개
        first, second = [sku for sku, item in PRODUCTS.items() if item["seller"] == seller]
        levels = range(PRODUCTS[first]["stock"] + 1)
        others = range(PRODUCTS[second]["stock"] + 1)
        for a, b in product(levels, others):
            if a == b == 0:
                continue
            cart = {}
            if a:
                cart[first] = a
            if b:
                cart[second] = b
            for used, before in product((0, 1), repeat=2):
                bill = quote(cart, [seller] if used else [], bool(before))
                # A/1/1/1/0 → A 상품 각 1개, 쿠폰 사용, 할인 후 기준
                key = f"{seller}/{a}/{b}/{used}/{before}"
                options[key] = bill["groups"][0]
    return options


def render(ui):
    products = [{"sku": sku, **item} for sku, item in PRODUCTS.items()]
    pictures = {}
    for sku in PRODUCTS:
        # HTML 한 파일로 열 수 있게 상품 그림도 같이 넣기
        image = (ui / "assets" / f"{sku}.svg").read_bytes()
        pictures[sku] = "data:image/svg+xml;base64," + base64.b64encode(image).decode("ascii")
    payload = {
        "offlineData": {"products": products, "sellers": SELLERS, "cart": SAMPLE},
        "pictures": pictures, "options": seller_options(),
    }
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    template = (ui / "index.html").read_text(encoding="utf-8")
    # 상품명에 </script>가 들어가도 스크립트가 중간에 끊기지 않게
    data = text.replace("<", "\\u003c")
    marker = "const snapshot = null;"
    if template.count(marker) != 1:
        raise ValueError("장바구니 데이터를 넣을 위치를 확인해 주세요.")
    return template.replace(marker, f"const snapshot = {data};")


def main():
    parser = argparse.ArgumentParser(description="모아마켓 오프라인 장바구니")
    parser.add_argument("--open", action="store_true", help="완성한 장바구니를 브라우저에서 열기")
    parser.add_argument("--output", type=Path, help="지정하지 않으면 임시 폴더에 생성")
    args = parser.parse_args()
    path = args.output
    if path is None:
        path = Path(tempfile.mkdtemp(prefix="moa-market-")) / "Moa_Market.html"
    path = path.expanduser().resolve()
    html = render(Path(__file__).resolve().parent / "ui")
    # x 모드로 저장해서 같은 이름의 파일은 덮어쓰지 않기
    with path.open("x", encoding="utf-8") as f:
        f.write(html)
    print("장바구니 파일", path)
    if args.open:
        webbrowser.open(path.as_uri())


if __name__ == "__main__":
    main()
