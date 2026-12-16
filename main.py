# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import re
from pathlib import Path

import config


def 읽기(경로, 설정):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    기준 = Path(__file__).resolve().parent
    파일 = Path(경로)
    if not 파일.is_absolute():
        파일 = 기준 / 파일

    if not 파일.is_file():
        기대_열 = {설정["날짜열"], 설정["분류열"], 설정["수치열"]}
        후보들 = []
        for 후보 in (기준 / "data").glob("*.csv"):
            with 후보.open(encoding="utf-8-sig", newline="") as f:
                열 = csv.DictReader(f).fieldnames or []
            if 기대_열.issubset(열):
                후보들.append(후보)

        if not 후보들:
            raise FileNotFoundError(
                "설정된 파일을 찾을 수 없고 열 이름이 일치하는 CSV도 없습니다: %s"
                % 파일
            )
        if len(후보들) > 1:
            raise ValueError(
                "열 이름이 일치하는 CSV가 여러 개입니다: %s"
                % ", ".join(str(후보) for 후보 in 후보들)
            )
        파일 = 후보들[0]
        print("설정 파일 대신 열 이름이 일치하는 파일을 사용합니다: %s" % 파일)

    행들 = []
    with 파일.open(encoding="utf-8-sig", newline="") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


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

        try:
            숫자문자열 = 원값.strip()
            if "," in 숫자문자열 and not re.fullmatch(
                r"[+-]?\d{1,3}(,\d{3})+", 숫자문자열
            ):
                raise ValueError
            값 = int(숫자문자열.replace(",", ""))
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
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]
        결과[분류][0] += 값
        결과[분류][1] += 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위=""):
    """분류별 값을 큰 순서로 출력한다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)

    표_찍기("분류별 합계", {k: v[0] for k, v in 묶음.items()}, 단위)
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 단위)

    print()
    if len(남김) > 0:
        전체합 = sum(값[0] for 값 in 묶음.values())
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 검색하고_출력하기(남김, 검색어, 단위):
    """분류 이름에 검색어가 포함된 행을 출력한다."""
    if not 검색어:
        return

    일치하는_행 = [행 for 행 in 남김 if 검색어 in 행[1]]
    if not 일치하는_행:
        print("검색 결과가 없습니다.")
        return

    print("[검색 결과]")
    for 날짜, 분류, 값 in 일치하는_행:
        print("  %s  %-12s %10s %s" % (날짜, 분류, format(값, ","), 단위))


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"], 설정)
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    검색어 = input("분류 검색어 (건너뛰려면 Enter): ")
    검색하고_출력하기(남김, 검색어, 설정["단위"])


if __name__ == "__main__":
    main()
