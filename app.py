import argparse
from datetime import datetime, timedelta
from pathlib import Path

import joblib

from daylight import features, sun


def predict(model, end, cloud):
    return max(0., float(model.predict([features(end, cloud)])[0]))


def main():
    parser = argparse.ArgumentParser(description="서울 야외 촬영 자연광 도우미 (KST)")
    modes = parser.add_subparsers(dest="mode", required=True)
    one = modes.add_parser("predict", help="직전 한 시간 일사량 예측")
    one.add_argument("end", type=datetime.fromisoformat)
    one.add_argument("cloud", type=float, help="전운량 0~10")
    args = parser.parse_args()
    try:
        model = joblib.load(Path(__file__).with_name("daylight.joblib"))
        if args.mode == "predict":
            print(f"{predict(model, args.end, args.cloud):.2f} MJ/m²")
    except FileNotFoundError:
        parser.exit(1, "모델이 없습니다. 서울 ASOS CSV로 train.py를 먼저 실행하세요.\n")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
