# 국민소득과 고급 수입차 대시보드

국민소득이 늘어난 해, 고급 수입차도 더 많이 등록됐을까?

1인당 실질 국민총소득(GNI)과 16개 고급 수입 브랜드의 연간 신규등록(2022–2025년)을 비교하는 Streamlit 대시보드입니다.

- 앱: https://income-luxury-imports.streamlit.app
- 출처: KAIDA(한국수입자동차협회), 국가지표체계, 국토교통부·국회예산정책처

```powershell
pip install -r requirements.txt
streamlit run app.py
```

Streamlit Community Cloud에서는 Python 3.13으로 배포합니다(Streamlit 1.51이 요구하는 pyarrow<22에는 Python 3.14용 패키지가 없음).
