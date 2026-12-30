"""Unit tests for the pure parts of tools/legalize/law_lookup.py (no network, no git).
Ported from ajinnetworks/legalize-kr legalize-tools/test_law_lookup.py (pytest) to unittest.
Run: python3 -m unittest discover -s tests"""
import importlib.util
import pathlib
import sys
import unittest

_PATH = pathlib.Path(__file__).resolve().parent.parent / "tools" / "legalize" / "law_lookup.py"
_SPEC = importlib.util.spec_from_file_location("law_lookup", _PATH)
ll = importlib.util.module_from_spec(_SPEC)
sys.modules["law_lookup"] = ll  # dataclasses look the module up while the class is built
_SPEC.loader.exec_module(ll)

DOC = """---
제목: 테스트법
공포일자: 2026-10-27
시행일자: '2027-04-28'
상태: 시행
---
# 테스트법
## 제1장 총칙
##### 제4조 (책무)
본문4
##### 제4조의2 (지자체)
본문4의2
## 제2장
##### 제38조 (안전조치)
**①** 첫째
  1\\. 하나
##### 제39조 (보건조치)
본문39
## 부칙
##### 제1조 (시행일)
부칙 본문
"""

V = [ll.Version("c3", "2026-10-27", False), ll.Version("c2", "2026-07-07", False), ll.Version("c1", "2026-02-19", False)]
FM = {"c3": {"공포일자": "2026-10-27", "시행일자": "2027-04-28"},
      "c2": {"공포일자": "2026-07-07", "시행일자": "2027-01-08"},
      "c1": {"공포일자": "2026-02-19", "시행일자": "2026-06-01"}}


def _fm(table):
    return lambda c: table[c]


def _ordinances():
    return [ll.parse_doc("ordinance", p) for p in (
        "서울특별시/_본청/조례/서울특별시 공공시설 개방 조례/본문.md",
        "서울특별시/_본청/조례/서울특별시 공공시설 개방 조례 시행규칙/본문.md",
        "서울특별시/강남구/조례/서울특별시 강남구 공공시설 개방 조례/본문.md",
        "부산광역시/_본청/조례/부산광역시 공공시설 개방 조례/본문.md")]


class LawTextTest(unittest.TestCase):
    def test_it_should_parse_frontmatter_and_strip_quotes(self):
        fm = ll.parse_frontmatter(DOC)
        self.assertEqual(fm["공포일자"], "2026-10-27")
        self.assertEqual(fm["시행일자"], "2027-04-28")

    def test_it_should_return_empty_frontmatter_when_missing(self):
        self.assertEqual(ll.parse_frontmatter("# no fm"), {})

    def test_it_should_parse_article_queries(self):
        for raw, expected in [("제38조", (38, None)), ("38", (38, None)), ("제4조의2", (4, 2)), ("4조의 2", (4, 2))]:
            with self.subTest(raw=raw):
                self.assertEqual(ll.parse_article_query(raw), expected)

    def test_it_should_reject_bad_article_query(self):
        with self.assertRaises(ll.LookupError_):
            ll.parse_article_query("38항")

    def test_it_should_extract_article_until_next_heading(self):
        body = ll.extract_article(DOC, 38, None)
        self.assertTrue(body.startswith("##### 제38조 (안전조치)"))
        self.assertIn("첫째", body)
        self.assertNotIn("제39조", body)

    def test_it_should_distinguish_sub_articles(self):
        self.assertNotIn("본문4의2", ll.extract_article(DOC, 4, None))
        self.assertIn("본문4의2", ll.extract_article(DOC, 4, 2))

    def test_it_should_not_match_addenda_articles(self):
        self.assertIsNone(ll.extract_article(DOC, 1, None))


class VersionSelectionTest(unittest.TestCase):
    def test_it_should_pick_version_in_force_not_latest(self):
        v, _, pending, _ = ll.select_version(V, _fm(FM), "2026-11-28", "시행일자")
        self.assertEqual(v.commit, "c1")
        self.assertEqual([p["시행일자"] for p in pending], ["2027-04-28", "2027-01-08"])

    def test_it_should_pick_latest_promulgated_with_gongpo_semantic(self):
        v, _, _, _ = ll.select_version(V, _fm(FM), "2026-11-28", "공포일자")
        self.assertEqual(v.commit, "c3")

    def test_it_should_skip_blob_reads_for_commits_after_target(self):
        read = []
        ll.select_version(V, lambda c: read.append(c) or FM[c], "2026-08-01", "시행일자")
        self.assertNotIn("c3", read)

    def test_it_should_read_clamped_1970_commits_for_old_dates(self):
        old = [ll.Version("c0", "1970-01-01", False)]
        v, _, _, _ = ll.select_version(old, _fm({"c0": {"공포일자": "1958-02-22", "시행일자": "1960-01-01"}}),
                                       "1965-01-01", "시행일자")
        self.assertEqual(v.commit, "c0")

    def test_it_should_report_deleted_file(self):
        with self.assertRaisesRegex(ll.LookupError_, "삭제"):
            ll.select_version([ll.Version("cd", "2026-01-01", True)] + V, _fm(FM), "2026-11-28", "시행일자")

    def test_it_should_fail_when_no_version_by_date(self):
        with self.assertRaises(ll.LookupError_):
            ll.select_version(V, _fm(FM), "2026-01-01", "시행일자")

    def test_it_should_fall_back_to_promulgation_when_effective_date_missing(self):
        v, _, _, warns = ll.select_version([ll.Version("c", "2024-01-01", False)],
                                           _fm({"c": {"발령일자": "2024-01-01", "시행일자": ""}}),
                                           "2024-06-01", "시행일자", "발령일자")
        self.assertEqual(v.commit, "c")
        self.assertTrue(warns)

    def test_it_should_use_admrule_promulgation_field_in_pending(self):
        vs = [ll.Version("n", "2026-11-01", False), ll.Version("o", "2025-01-01", False)]
        fm = {"n": {"발령일자": "2026-11-01", "시행일자": "2027-01-01"},
              "o": {"발령일자": "2025-01-01", "시행일자": "2025-01-01"}}
        v, _, pending, _ = ll.select_version(vs, _fm(fm), "2026-11-28", "시행일자", "발령일자")
        self.assertEqual(v.commit, "o")
        self.assertEqual(pending[0]["발령일자"], "2026-11-01")


class DatasetPathTest(unittest.TestCase):
    def test_it_should_parse_precedent_path(self):
        d = ll.parse_doc("prec", "가사/대법원/대법원_2022-01-14_2021므15145_15152.md")
        self.assertEqual((d.kind, d.scope, d.court, d.date, d.case_no),
                         ("가사", "대법원", "대법원", "2022-01-14", "2021므15145_15152"))

    def test_it_should_match_case_numbers_as_whole_tokens(self):
        a = ll.parse_doc("prec", "민사/대법원/대법원_2003-06-24_2003다1205.md")
        b = ll.parse_doc("prec", "민사/대법원/대법원_2003-06-24_2003다12050.md")
        c = ll.parse_doc("prec", "민사/하급심/서울중앙지방법원_2005-04-26_2003가합91302_본소_2004가합20833_반소.md")
        self.assertTrue(ll.match_case_no(a, "2003다1205"))
        self.assertFalse(ll.match_case_no(b, "2003다1205"))
        self.assertTrue(ll.match_case_no(c, "2004가합20833"))

    def test_it_should_parse_admrule_and_ordinance_paths(self):
        a = ll.parse_doc("admrule", "국토교통부/제주지방항공청/훈령/제주 규정_2100000081374/본문.md")
        self.assertEqual((a.scope, a.kind, a.name), ("국토교통부/제주지방항공청", "훈령", "제주 규정"))
        o = ll.parse_doc("ordinance", "경기도/수원시/규칙/수원시 사무전결 처리 규칙/본문.md")
        self.assertEqual((o.scope, o.kind, o.name), ("경기도/수원시", "규칙", "수원시 사무전결 처리 규칙"))
        self.assertIsNone(ll.parse_doc("ordinance", "README.md"))

    def test_it_should_prefer_exact_name_over_prefix_and_substring(self):
        best = ll.rank_by_name(_ordinances(), "서울특별시 공공시설 개방 조례")
        self.assertEqual([d.scope for d in best], ["서울특별시/_본청"])

    def test_it_should_return_all_ties_for_ambiguity_reporting(self):
        self.assertEqual(len(ll.rank_by_name(_ordinances(), "공공시설 개방 조례")), 4)

    def test_it_should_filter_by_jurisdiction_and_subdivision(self):
        self.assertEqual(len(ll.filter_docs(_ordinances(), scope="_본청", scope_exact_first="서울특별시")), 2)

    def test_it_should_exclude_unknown_dates_from_date_filters(self):
        d = ll.parse_doc("prec", "일반행정/하급심/서울고등법원_0000-00-00_2019누32988.md")
        self.assertEqual(ll.filter_docs([d], date_from="2019-01-01"), [])
        self.assertEqual(ll.filter_docs([d]), [d])

    def test_it_should_extract_precedent_section(self):
        text = "# 사건\n\n## 판시사항\n요지A\n\n## 참조조문\n민법 제1조\n"
        self.assertEqual(ll.extract_section(text, "판시사항"), "요지A")
        self.assertIsNone(ll.extract_section(text, "판결요지"))


if __name__ == "__main__":
    unittest.main()
