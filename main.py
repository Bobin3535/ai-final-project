# -*- coding: utf-8 -*-
"""CSV 기록을 정제해 분류별 통계를 출력하거나 CSV로 내보내는 프로그램."""
import argparse
import csv
from datetime import datetime

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    with open(경로, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        if 설정.get("수치형식") == "시간구간" and "~" in 원값:
            try:
                시작문자, 종료문자 = 원값.split("~")
                시작 = datetime.strptime(시작문자.strip(), "%H:%M")
                종료 = datetime.strptime(종료문자.strip(), "%H:%M")
            except ValueError:
                버림["숫자가 아님"] += 1
                continue

            시작분 = 시작.hour * 60 + 시작.minute
            종료분 = 종료.hour * 60 + 종료.minute
            if 종료분 <= 시작분:
                종료분 += 24 * 60
            경과분 = 종료분 - 시작분
            값 = 경과분 // 60 if 경과분 % 60 == 0 else 경과분 / 60
        else:
            try:
                값 = int(원값)
            except ValueError:
                버림["숫자가 아님"] += 1
                continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별 합계, 건수, 최댓값을 한 번에 계산한다."""
    통계 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 통계:
            통계[분류] = [0, 0, 값]
        통계[분류][0] += 값
        통계[분류][1] += 1
        if 값 > 통계[분류][2]:
            통계[분류][2] = 값
    return 통계


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    통계 = 묶기(남김)

    print()
    print("[분류별 합계]")
    for 분류 in sorted(통계, key=lambda k: -통계[k][0]):
        print("  %-12s %10s %s" % (분류, format(통계[분류][0], ","), 단위))

    print()
    print("[분류별 건수]")
    for 분류 in sorted(통계, key=lambda k: -통계[k][1]):
        print("  %-12s %10s 건" % (분류, format(통계[분류][1], ",")))

    print()
    print("[분류별 최댓값]")
    for 분류 in sorted(통계, key=lambda k: -통계[k][2]):
        print("  %-12s %10s %s" % (분류, format(통계[분류][2], ","), 단위))

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 결과내보내기(남김, 설정, 경로):
    """분류별 합계, 건수, 최댓값을 CSV 파일로 저장한다."""
    통계 = 묶기(남김)

    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["분류", "합계", "건수", "최댓값", "단위"])
        for 분류 in sorted(통계, key=lambda 항목: -통계[항목][0]):
            합계, 건수, 최댓값 = 통계[분류]
            writer.writerow([
                분류,
                합계,
                건수,
                최댓값,
                설정["단위"],
            ])


def main():
    parser = argparse.ArgumentParser(description="기록 CSV를 분류별로 분석합니다.")
    parser.add_argument("--export", metavar="PATH", help="분류별 결과를 CSV로 저장")
    args = parser.parse_args()

    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    if args.export:
        결과내보내기(남김, 설정, args.export)
        print("결과 저장: %s" % args.export)


if __name__ == "__main__":
    main()
