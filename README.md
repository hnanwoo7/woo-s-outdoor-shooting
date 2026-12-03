# woo-s-outdoor-shooting

서울 야외 영화 촬영을 위한 자연광 예측

대상은 탁 트인 야외의 주간 촬영이다. 서울 지역의 시간별 수평면 일사량(MJ/m²)을 예측한다. 건물 그림자, 카메라 방향, 피사체의 노출 및 한 시간 안의 구름 변화는 모델 범위 밖이다.

## 학습

배포 모델은 Open-Meteo가 제공하는 ECMWF ERA5 재분석 자료를 사용한다. 서울 좌표로 요청한 2025년 시간자료 8,760행의 반환 격자는 37.5°N, 127°E이다. [학습 CSV 다운로드](https://archive-api.open-meteo.com/v1/archive?latitude=37.5714&longitude=126.9658&start_date=2025-01-01&end_date=2025-12-31&hourly=cloud_cover%2Cshortwave_radiation&models=era5&timezone=Asia%2FSeoul&format=csv). 구름량(%)을 10으로 나누고 직전 한 시간 평균 일사강도(W/m²)에 0.0036을 곱해 MJ/m²로 환산한다. 서울 ASOS 시간 CSV도 별도로 학습할 수 있다.

    python -m pip install -r requirements.txt
    python train.py open-meteo-37.50N127.00E70m.csv

배포 모델의 학습 3,687행, 시험 710행(10월 20일~12월 31일). 시간순 교차검증 MAE는 Ridge 0.3830, 히스토그램 그래디언트 부스팅 0.3668 MJ/m²이다. 선택한 부스팅 모델의 시험 R²는 0.8186, MAE는 0.1729 MJ/m²이다. 이 결과는 서울 격자의 재분석 일사량에 대한 평가다.

결측값과 야간을 제외한 뒤 관측일 기준 마지막 20%를 시험용으로 보관한다. 앞선 기간에서 시간순 교차검증 MAE로 두 모델과 설정을 고른다. 출력한 시험 R²와 MAE를 보고서에 기록한다. 재분석 운량을 사용한 평가는 예보 운량의 오차를 포함하지 않는다.

## 촬영 시간 비교

다음은 입력 형식의 예이다. 예시의 전운량과 기준 일사량은 사용자가 넣는 가정값이다.

    python app.py predict 2026-12-05T14:00 5
    python app.py match 2026-12-04T14:00 1.2 2026-12-05T11:00 7 6 5 4 5 --angle 30
    python app.py stable 2026-12-05T10:00 2 0.6 7 6 5 4 5

첫 명령은 13~14시를 예측한다. 둘째 명령은 11시에 시작하는 후보부터 비교한다. 마지막 명령은 시간별 예상 일사량이 모두 0.6 이상인 연속 2시간 중 변화폭이 최소인 구간을 고른다. 모든 시각은 KST이다.

강의 안내문이 지정한 학습/응용 프로그램 분리와 joblib 저장 구조를 따른다. 강의 예제 위치: https://github.com/cgsong0730/ds_and_ai/tree/master/assignment
