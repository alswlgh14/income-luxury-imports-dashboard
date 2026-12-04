"""수입 BEV 신규등록 정제 데이터(data/ev_registrations.csv)를 만들어요.

입력
- data/raw/kaida_brand_monthly_2021-01_2026-10.json
  KAIDA 통계센터 '승용 신규등록 > 브랜드 > 월별요약'(비회원 공개 화면)을 2021-01~2026-10 매월 조회해 그대로 옮긴 값.
  {"YYYY-M": {"hdr": "연도|월", "v": {브랜드: [해당 월, 1월~해당 월 누적]}}}
- data/raw/datafact_import_rank_2024-01_2026-11.json
  DataFact 월별 신규등록 순위(https://datafact.org/release/YYYY-MM/rank)의 '수입 브랜드'·'수입 모델' 표.
  국토교통부·한국교통안전공단 등록 자료 기준, 새 승용·픽업, 병행수입 포함, 5대 미만 '비공개'.
  같은 차의 연료·트림은 한 모델로 합쳐져 있어, 이름만으로 BEV가 확정되는 모델만 BEV로 써요(BEV_MODELS).
- 아래 PRESS_* 상수: KAIDA 수치를 인용한 보도(출처 URL 포함). DataFact 값을 KAIDA와 대조하는 데 써요.

규칙
- 전기차 전용 브랜드(국내 판매 라인업 전부 BEV인 기간)만 브랜드 합계를 BEV로 써요.
  BYD는 2026-08부터 PHEV(씨라이언 6 DM-i)가 함께 등록돼 그 달부터는 BEV 값을 '자료 없음'으로 둬요.
- KAIDA 표에 브랜드 행이 없는 달은 '자료 없음'(협회 미가입·미출시 구분 불가), 행이 있고 0이면 0대.
- 판매·출고 수치는 쓰지 않아요. 보도 수치는 KAIDA 신규등록 인용이고, 공개 월별 값과 대조해 같은 기준인지 확인해요.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/kaida_brand_monthly_2021-01_2026-10.json"
OUT = ROOT / "data/ev_registrations.csv"

KAIDA_PUBLIC = ("KAIDA 통계센터 승용 신규등록(브랜드 월별요약, 공개)",
                "https://www.kaida.co.kr/ko/statistics/NewRegistList.do")
FN_2025 = ("파이낸셜뉴스 2025-12-11 ‘국내 수입 전기차 판매량 추이’ 표(KAIDA 인용)",
           "https://www.fnnews.com/news/202512111438421876")
DF_RAW = ROOT / "data/raw/datafact_import_rank_2024-01_2026-11.json"
DF_LAST = "2026-10"  # 2026-11은 모델 표가 아직 없어요
# 이름만으로 BEV가 확정되는 모델. 연료가 섞인 이름(마칸, XC40, CLA, G클래스, GLC 등)과 PHEV(BYD 씨라이언 6)는 넣지 않아요.
BEV_MODELS = {
    "테슬라": ["모델 3", "모델 S", "모델 X", "모델 Y", "사이버트럭"],
    "폴스타": ["폴스타 2", "폴스타 3", "폴스타 4"],
    "BYD": ["돌핀", "씰", "씨라이언 7", "아토 3"],
    "지커": ["7X"],
    "BMW": ["i4", "i5", "i7", "iX", "iX1", "iX2", "iX3"],
    "메르세데스-벤츠": ["EQA", "EQB", "EQE", "EQE SUV", "EQS", "EQS SUV", "마이바흐 EQS"],
    "아우디": ["Q4", "Q6 e-트론", "SQ6 e-트론", "Q8 e-트론", "SQ8 e-트론", "A6 e-트론", "S6 e-트론",
             "e-트론 GT", "S e-트론 GT", "RS e-트론 GT"],
    "포르쉐": ["타이칸"],
    "볼보": ["EX30", "EX40", "EC40", "EX90", "ES90"],
}
KR_TO_EN = {"테슬라": "Tesla", "폴스타": "Polestar", "BYD": "BYD", "지커": "Zeekr", "BMW": "BMW", "아우디": "Audi",
            "포르쉐": "Porsche", "메르세데스-벤츠": "Mercedes-Benz", "볼보": "Volvo"}

EV_ONLY = {"Tesla": "테슬라", "Polestar": "폴스타", "BYD": "BYD", "Zeekr": "지커"}
LEGACY = {"BMW": "BMW", "Audi": "아우디", "Porsche": "포르쉐", "Mercedes-Benz": "메르세데스-벤츠", "Volvo": "볼보"}
# 브랜드 합계를 BEV로 볼 수 있는 마지막 달(그 뒤는 PHEV 등 혼재)
BEV_ONLY_UNTIL = {"BYD": "2026-07"}

# 1~11월 누적 BEV 신규등록(KAIDA 인용 보도). 전기차 전용 브랜드 값은 공개 월별 합계와 대조용으로도 써요.
PRESS_JAN_NOV = {
    2024: {"BMW": 5974, "Audi": 3314, "Porsche": 915, "Mercedes-Benz": 4408, "Volvo": 325,
           "Tesla": 28498, "Polestar": 480, "BYD": 0},
    2025: {"BMW": 5316, "Audi": 4352, "Porsche": 3116, "Mercedes-Benz": 1890, "Volvo": 1344,
           "Tesla": 55594, "Polestar": 2884, "BYD": 4955},
}


def num(text):
    return int(text.replace(",", ""))


def main():
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    months = sorted(raw, key=lambda k: tuple(map(int, k.split("-"))))
    rows = []

    def add(start, end, unit, brand_en, group, model, fuel, value, status, source):
        brand = EV_ONLY.get(brand_en) or LEGACY[brand_en]
        rows.append({"기간_시작": start, "기간_끝": end, "기간_단위": unit, "브랜드": brand, "브랜드_영문": brand_en,
                     "비교_그룹": group, "모델": model, "연료_유형": fuel,
                     "신규등록_대수": "" if value is None else value, "상태": status,
                     "출처": source[0], "출처_URL": source[1]})

    # 1) 전기차 전용 브랜드 · 월별 · 브랜드 합계 = BEV
    for key in months:
        year, month = map(int, key.split("-"))
        ym = f"{year}-{month:02d}"
        table = raw[key]["v"]
        for en in EV_ONLY:
            limit = BEV_ONLY_UNTIL.get(en)
            if en not in table:
                add(ym, ym, "월", en, "전기차 전용 브랜드", "(브랜드 합계)", "BEV", None,
                    "자료 없음(KAIDA 표에 브랜드 없음)", KAIDA_PUBLIC)
            elif limit and ym > limit:
                add(ym, ym, "월", en, "전기차 전용 브랜드", "(브랜드 합계)", "BEV", None,
                    f"자료 없음(브랜드 합계에 PHEV 포함 · 브랜드 {num(table[en][0]):,}대)", KAIDA_PUBLIC)
            else:
                add(ym, ym, "월", en, "전기차 전용 브랜드", "(브랜드 합계)", "BEV", num(table[en][0]),
                    "확인", KAIDA_PUBLIC)

    # 2) 1~11월 누적(보도) · 기존 수입차 브랜드는 BEV만, 전기차 전용 브랜드는 대조용
    for year, values in PRESS_JAN_NOV.items():
        for en, value in values.items():
            group = "전기차 전용 브랜드" if en in EV_ONLY else "기존 수입차 브랜드"
            add(f"{year}-01", f"{year}-11", "1~11월 누적", en, group, "(브랜드 BEV 합계)", "BEV", value, "확인", FN_2025)

    # 3) DataFact · 월별 · BEV 모델(등록 자료 기준, 병행수입 포함). '비공개'(5대 미만)는 빈 값.
    df = json.loads(DF_RAW.read_text(encoding="utf-8"))
    for ym in sorted(df):
        if ym > DF_LAST or not df[ym]["models"]:
            continue
        source = ("DataFact 월별 신규등록 순위 · 수입 모델(국토교통부·한국교통안전공단 등록 자료)",
                  f"https://datafact.org/release/{ym}/rank")
        for model, brand, count, _ in df[ym]["models"]:
            if model.endswith(" " + brand):  # '폴스타 4'처럼 모델명에 브랜드가 들어간 행
                model = f"{brand} {model[:-len(brand) - 1]}"
            if model not in BEV_MODELS.get(brand, []):
                continue
            en = KR_TO_EN[brand]
            group = "전기차 전용 브랜드" if en in EV_ONLY else "기존 수입차 브랜드"
            hidden = count == "비공개"
            add(ym, ym, "월(모델)", en, group, model, "BEV", None if hidden else num(count),
                "비공개(5대 미만)" if hidden else "확인", source)

    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{OUT.relative_to(ROOT)}: {len(rows)} rows")


if __name__ == "__main__":
    main()
