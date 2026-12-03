"""서울 ASOS 108의 KST 한 시간 구간. 입력 시각은 구간 종료 시각이다."""
from datetime import timedelta
from math import acos, atan2, cos, degrees, pi, radians, sin


def sun(end):
    middle = end - timedelta(minutes=30)
    hour = middle.hour + middle.minute / 60
    phase = 2 * pi / 365 * (middle.timetuple().tm_yday - 1 + (hour - 12) / 24)
    eq = 229.18 * (0.000075 + 0.001868*cos(phase) - 0.032077*sin(phase)
                   - 0.014615*cos(2*phase) - 0.040849*sin(2*phase))
    decl = (0.006918 - 0.399912*cos(phase) + 0.070257*sin(phase)
            - 0.006758*cos(2*phase) + 0.000907*sin(2*phase)
            - 0.002697*cos(3*phase) + 0.00148*sin(3*phase))
    lat = radians(37.5714)
    angle = radians(15 * (hour - 12) + (126.9658 - 135) + eq/4)
    vertical = sin(lat)*sin(decl) + cos(lat)*cos(decl)*cos(angle)
    altitude = 90 - degrees(acos(max(-1, min(1, vertical))))
    azimuth = degrees(atan2(sin(angle)*cos(decl),
                            cos(angle)*sin(lat)*cos(decl) - sin(decl)*cos(lat))) + 180
    return altitude, azimuth % 360


def features(end, cloud):
    altitude, _ = sun(end)
    if end.tzinfo or end.minute or end.second or end.microsecond or not 0 <= cloud <= 10 or altitude <= 0:
        raise ValueError("주간의 정시(KST) 및 전운량 0~10을 입력하세요.")
    height = sin(radians(altitude))
    return [height, cloud / 10, height * (1 - (cloud / 10)**2)]
