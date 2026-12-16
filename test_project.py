import unittest

import config
import main


class 기록_정제_테스트(unittest.TestCase):
    def setUp(self):
        self.설정 = config.설정().copy()

    def 행_만들기(self, 금액):
        return {
            self.설정["날짜열"]: "2026-01-01",
            self.설정["분류열"]: "식비",
            self.설정["수치열"]: 금액,
        }

    def test_정상_금액_행은_그대로_남는다(self):
        행들, 버림 = main.정제([self.행_만들기("3500")], self.설정)

        self.assertEqual(행들, [("2026-01-01", "식비", 3500)])
        self.assertEqual(sum(버림.values()), 0)

    def test_빈_금액은_버리고_파일_오류는_숨기지_않는다(self):
        행들, 버림 = main.정제([self.행_만들기("")], self.설정)

        self.assertEqual(행들, [])
        self.assertEqual(버림["수치가 비어 있음"], 1)

        없는_설정 = self.설정.copy()
        없는_설정["날짜열"] = "없는_날짜열"
        없는_설정["분류열"] = "없는_분류열"
        없는_설정["수치열"] = "없는_수치열"
        with self.assertRaises(FileNotFoundError):
            main.읽기("data/없는_파일.csv", 없는_설정)

    def test_최댓값은_포함하고_초과값은_제외한다(self):
        최댓값 = self.설정["최댓값"]
        행들, 버림 = main.정제(
            [self.행_만들기(str(최댓값)), self.행_만들기(str(최댓값 + 1))],
            self.설정,
        )

        self.assertEqual(행들, [("2026-01-01", "식비", 최댓값)])
        self.assertEqual(버림["범위 밖"], 1)

    def test_천단위_쉼표_금액을_정수로_변환한다(self):
        행들, 버림 = main.정제([self.행_만들기("35,366")], self.설정)

        self.assertEqual(행들, [("2026-01-01", "식비", 35366)])
        self.assertEqual(버림["숫자가 아님"], 0)

    def test_잘못된_쉼표_표기는_숫자가_아님으로_버린다(self):
        행들, 버림 = main.정제([self.행_만들기("1,23")], self.설정)

        self.assertEqual(행들, [])
        self.assertEqual(버림["숫자가 아님"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)