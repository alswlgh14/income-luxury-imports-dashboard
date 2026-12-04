# 국민소득과 고급 수입차 대시보드

국민소득이 늘어난 해, 고급 수입차도 더 많이 등록됐을까?

1인당 실질 국민총소득(GNI)과 16개 고급 수입 브랜드의 연간 신규등록(2022–2025년)을 비교하는 Streamlit 대시보드입니다.

- 앱: https://income-luxury-imports.streamlit.app
- 페이지(사이드바 맨 위 메뉴)
  - **기존 대시보드**: 처음 화면
  - **기존 대시보드 개선본** (`/income`): 소득이 늘면 수입차도 늘까? 수입 승용차 전체 · 2000–2025년
  - **전기차 대시보드**: 수입 BEV 신규등록
- 데이터: `data/ev_registrations.csv`, `data/income_imports_annual.csv` · 출처·분류 기준·검증은 [`data/EV_DATA.md`](data/EV_DATA.md)
- 출처: KAIDA(한국수입자동차협회), 국가지표체계, 국토교통부·국회예산정책처

```powershell
pip install -r requirements.txt
streamlit run app.py

# 전기차 정제 데이터를 다시 만들 때(원자료: data/raw/)
python scripts/build_ev_data.py
```

Streamlit Community Cloud에서는 Python 3.13으로 배포합니다(Streamlit 1.51이 요구하는 pyarrow<22에는 Python 3.14용 패키지가 없음).
