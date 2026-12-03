import argparse
from datetime import datetime, timedelta
from pathlib import Path

import joblib

from daylight import features, sun


def predict(model, end, cloud):
    return max(0., float(model.predict([features(end, cloud)])[0]))


def candidates(model, start, clouds):
    if start.tzinfo or start.minute or start.second or start.microsecond:
        raise ValueError("서울 현지 시각을 시간대 표시 없이 정시로 입력하세요.")
    if any(not 0 <= value <= 10 for value in clouds):
        raise ValueError("전운량은 0~10입니다.")
    for offset, cloud in enumerate(clouds):
        begin = start + timedelta(hours=offset)
        end = begin + timedelta(hours=1)
        altitude, azimuth = sun(end)
        if altitude > 0:
            yield begin, predict(model, end, cloud), azimuth


def match(model, args):
    if args.reference_energy < 0 or not args.reference_energy < float("inf"):
        raise ValueError("기준 일사량은 0 이상의 유한한 수여야 합니다.")
    features(args.reference_end, 0)
    direction = sun(args.reference_end)[1]
    options = []
    for begin, energy, azimuth in candidates(model, args.start, args.clouds):
        delta = abs((azimuth - direction + 180) % 360 - 180)
        if delta <= args.angle:
            options.append((abs(energy - args.reference_energy), delta, begin, energy))
    if not options:
        print("허용한 태양 방향 차이를 만족하는 주간 후보가 없습니다.")
        return
    diff, delta, begin, energy = min(options)
    print(f"{begin:%Y-%m-%d %H시} 시작 | {energy:.2f} MJ/m² | 차이 {diff:.2f} MJ/m², 방위각 차이 {delta:.1f}°")


def stable(model, args):
    if args.hours < 2 or not 0 <= args.minimum < float("inf"):
        raise ValueError("촬영 길이는 2시간 이상, 최소 일사량은 0 이상이어야 합니다.")
    slots = list(candidates(model, args.start, args.clouds))
    options = []
    for i in range(len(slots) - args.hours + 1):
        window = slots[i:i + args.hours]
        start, end = window[0][0], window[-1][0] + timedelta(hours=1)
        levels = [energy for _, energy, _ in window]
        if end - start == timedelta(hours=args.hours) and min(levels) >= args.minimum:
            options.append((max(levels) - min(levels), start, end, levels))
    if not options:
        print("최소 일사량과 연속 촬영 길이를 만족하는 구간이 없습니다.")
        return
    spread, start, end, levels = min(options)
    print(f"{start:%Y-%m-%d %H:%M} ~ {end:%H:%M} | 시간별 일사량 " +
          ", ".join(f"{level:.2f}" for level in levels) + f" MJ/m² | 변화폭 {spread:.2f} MJ/m²")


def main():
    parser = argparse.ArgumentParser(description="서울 야외 촬영 자연광 도우미 (KST)")
    modes = parser.add_subparsers(dest="mode", required=True)
    one = modes.add_parser("predict", help="직전 한 시간 일사량 예측")
    one.add_argument("end", type=datetime.fromisoformat)
    one.add_argument("cloud", type=float, help="전운량 0~10")
    matching = modes.add_parser("match", help="이어 찍기 좋은 시간 추천")
    matching.add_argument("reference_end", type=datetime.fromisoformat)
    matching.add_argument("reference_energy", type=float, help="기준 관측 일사량 MJ/m²")
    matching.add_argument("start", type=datetime.fromisoformat, help="첫 후보 시작 시각")
    matching.add_argument("clouds", nargs="+", type=float, help="이후 매시간 전운량")
    matching.add_argument("--angle", type=float, default=30, help="허용 방위각 차이(도)")
    window = modes.add_parser("stable", help="밝기 변화가 작은 연속 구간 추천")
    window.add_argument("start", type=datetime.fromisoformat, help="첫 후보 시작 시각")
    window.add_argument("hours", type=int, help="연속 촬영 시간")
    window.add_argument("minimum", type=float, help="시간별 최소 일사량 MJ/m²")
    window.add_argument("clouds", nargs="+", type=float, help="매시간 전운량")
    args = parser.parse_args()
    try:
        model = joblib.load(Path(__file__).with_name("daylight.joblib"))
        if args.mode == "stable":
            stable(model, args)
        if args.mode == "match":
            if not 0 <= args.angle <= 180:
                raise ValueError("허용 방위각은 0~180°입니다.")
            match(model, args)
        if args.mode == "predict":
            print(f"{predict(model, args.end, args.cloud):.2f} MJ/m²")
    except FileNotFoundError:
        parser.exit(1, "모델이 없습니다. 서울 ASOS CSV로 train.py를 먼저 실행하세요.\n")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
