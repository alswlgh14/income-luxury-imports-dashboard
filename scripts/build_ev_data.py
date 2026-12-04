"""수입 BEV 신규등록 정제 데이터(data/ev_registrations.csv)를 만들어요.

입력
- data/raw/kaida_brand_monthly_2021-01_2026-10.json
  KAIDA 통계센터 '승용 신규등록 > 브랜드 > 월별요약'(비회원 공개 화면)을 2021-01~2026-10 매월 조회해 그대로 옮긴 값.
  {"YYYY-M": {"hdr": "연도|월", "v": {브랜드: [해당 월, 1월~해당 월 누적]}}}
- 아래 PRESS_* 상수: KAIDA 수치를 인용한 보도(출처 URL 포함). 공개 원자료에 없는 범위만 보충해요.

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
DAUM_2025 = ("오토뷰(다음 게재) 2025년 수입차 결산(KAIDA 모델별 수치 인용)", "https://v.daum.net/v/06hHM4Kp0t")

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
# 2025년 연간 모델별(보도에 나온 모델만). 나머지는 '모델 미확인'으로 브랜드 합계에서 뺀 값.
PRESS_MODELS_2025 = {"BYD": {"아토 3": 3076, "씨라이언 7": 2662}, "Polestar": {"폴스타 4": 2611}}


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

    # 3) 2025년 연간 모델별(일부 모델만 공개) + 모델 미확인 나머지
    for en, models in PRESS_MODELS_2025.items():
        total = num(raw["2025-12"]["v"][en][1])
        for model, value in models.items():
            add("2025-01", "2025-12", "연간", en, "전기차 전용 브랜드", model, "BEV", value, "확인", DAUM_2025)
        add("2025-01", "2025-12", "연간", en, "전기차 전용 브랜드", "모델 미확인(브랜드 합계 − 확인 모델)", "BEV",
            total - sum(models.values()), "계산값", KAIDA_PUBLIC)

    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{OUT.relative_to(ROOT)}: {len(rows)} rows")


if __name__ == "__main__":
    main()
