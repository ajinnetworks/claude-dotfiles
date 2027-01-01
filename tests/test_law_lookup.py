"""Unit tests for the pure parts of tools/legalize/law_lookup.py (no network, no git).
Ported from ajinnetworks/legalize-kr legalize-tools/test_law_lookup.py (pytest) to unittest; keep both in step.
Run: python3 -m unittest discover -s tests"""
import importlib.util
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from typing import ClassVar
from unittest import mock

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


class _GitRepo:
    """Stands in for Repo: same text() over a throwaway repository with REMOTE_REF set."""

    def __init__(self, path):
        self.dir = path

    def text(self, *args):
        return subprocess.run(["git", "-C", str(self.dir), "-c", "core.quotepath=off", *args],
                              capture_output=True, text=True, check=True).stdout

    ds = ll.DATASETS["law"]
    show = ll.Repo.show
    versions = ll.Repo.versions
    successor = ll.Repo.successor
    url = ll.Repo.url

    def prefetch(self, versions):
        """Nothing to download: the throwaway repository has every blob."""


def _deleted_law_repo(root: pathlib.Path) -> _GitRepo:
    """kr/폐지법/법률.md added in 2020 and deleted in 2024; kr/현행법 stays."""
    def git(*args, date="2020-01-01T00:00:00"):
        env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       check=True, capture_output=True, env=env)
    git("init", "-q")
    law = root / "kr" / "폐지법"
    law.mkdir(parents=True)
    (law / "법률.md").write_text("---\n공포일자: 2020-01-01\n시행일자: 2020-02-01\n---\n##### 제1조 (목적)\n본문\n",
                                 encoding="utf-8")
    (root / "kr" / "현행법").mkdir()
    (root / "kr" / "현행법" / "법률.md").write_text("x\n", encoding="utf-8")
    part = root / "kr" / "일부폐지법"  # like 자원봉사활동기본법: 법률 replaced by a new law, 시행령 kept
    part.mkdir()
    (part / "법률.md").write_text("---\n공포일자: 2020-01-01\n시행일자: 2020-02-01\n---\n", encoding="utf-8")
    (part / "시행령.md").write_text("---\n공포일자: 2020-01-01\n시행일자: 2020-02-01\n---\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "add")
    git("rm", "-q", "kr/폐지법/법률.md", "kr/일부폐지법/법률.md")
    git("commit", "-q", "-m", "repeal", date="2024-01-01T00:00:00")
    git("update-ref", ll.REMOTE_REF, "HEAD")
    return _GitRepo(root)


class ReviewFixesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_it_should_match_abbreviated_later_case_numbers(self):
        d = ll.parse_doc("prec", "가사/대법원/대법원_2022-01-14_2021므15145_15152.md")
        self.assertTrue(ll.match_case_no(d, "2021므15145"))
        self.assertTrue(ll.match_case_no(d, "2021므15152"))
        self.assertFalse(ll.match_case_no(d, "2021므1515"))
        self.assertFalse(ll.match_case_no(d, "2022므15152"))

    def test_it_should_not_carry_case_type_past_other_tokens(self):
        self.assertEqual(ll.case_numbers("2003가합91302_본소_2004가합20833_반소"), ["2003가합91302", "2004가합20833"])
        self.assertEqual(ll.case_numbers("2003가합91302_본소_123"), ["2003가합91302"])

    def test_it_should_resolve_a_law_deleted_from_the_current_tree(self):
        repo = _deleted_law_repo(pathlib.Path(self.tmp.name))
        self.assertEqual(ll.resolve_law_path(repo, "폐지법", None), ("법률", "kr/폐지법/법률.md"))
        versions = ll.Repo.versions(repo, "kr/폐지법/법률.md")
        self.assertEqual([v.deleted for v in versions], [True, False])
        read = lambda c: ll.parse_frontmatter(repo.text("show", f"{c}:kr/폐지법/법률.md"))  # noqa: E731
        v, _, _, _ = ll.select_version(versions, read, "2022-06-01", "시행일자")
        self.assertEqual(v.commit, versions[1].commit)
        with self.assertRaisesRegex(ll.LookupError_, "삭제"):
            ll.select_version(versions, read, "2025-01-01", "시행일자")

    def test_it_should_prefer_a_deleted_law_over_its_remaining_decree(self):
        repo = _deleted_law_repo(pathlib.Path(self.tmp.name))
        self.assertEqual(ll.resolve_law_path(repo, "일부폐지법", None), ("법률", "kr/일부폐지법/법률.md"))
        self.assertEqual(ll.resolve_law_path(repo, "일부폐지법", "법률"), ("법률", "kr/일부폐지법/법률.md"))
        self.assertEqual(ll.resolve_law_path(repo, "일부폐지법", "시행령"), ("시행령", "kr/일부폐지법/시행령.md"))

    def test_it_should_still_report_a_law_that_never_existed(self):
        with self.assertRaisesRegex(ll.LookupError_, "찾지 못했습니다"):
            ll.resolve_law_path(_deleted_law_repo(pathlib.Path(self.tmp.name)), "없는법", None)


def _law(title: str, law_id: str, promulgated: str, effective: str) -> str:
    return (f"---\n제목: {title}\n법령ID: '{law_id}'\n공포일자: {promulgated}\n시행일자: {effective}\n---\n"
            f"##### 제1조 (목적)\n{title} 본문\n")


def _renamed_law_repo(root: pathlib.Path, new_id: str = "010001") -> _GitRepo:
    """Like 자원봉사활동 기본법: the renamed law is promulgated 2026-05-19, in force 2027-05-20, and the data
    repository deletes the old file on the promulgation date."""
    def git(*args, date="2023-08-16T00:00:00"):
        env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       check=True, capture_output=True, env=env)
    git("init", "-q")
    old, new = root / "kr" / "옛이름법", root / "kr" / "새이름법"
    old.mkdir(parents=True)
    (old / "법률.md").write_text(_law("옛이름법", "010001", "2023-08-16", "2024-02-17"), encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "법률: 옛이름법")
    git("rm", "-q", "kr/옛이름법/법률.md")
    new.mkdir(parents=True)
    (new / "법률.md").write_text(_law("새이름법", new_id, "2026-05-19", "2027-05-20"), encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "법률: 새이름법 (전부개정)", date="2026-05-19T00:00:00")
    git("update-ref", ll.REMOTE_REF, "HEAD")
    return _GitRepo(root)


class LatestInForceTest(unittest.TestCase):
    """Like 빈집 및 소규모주택 정비에 관한 특례법: promulgated 2026-03-05 for 2026-07-01, then again 2026-06-02 at once."""
    VERSIONS: ClassVar = [ll.Version("b", "2026-06-02", False), ll.Version("a", "2026-03-05", False), ll.Version("z", "2024-01-01", False)]
    TABLE: ClassVar = {"b": {"공포일자": "2026-06-02", "시행일자": "2026-06-02"},
             "a": {"공포일자": "2026-03-05", "시행일자": "2026-07-01"},
             "z": {"공포일자": "2024-01-01", "시행일자": "2024-01-01"}}

    def pick(self, date, semantic="시행일자"):
        v, _, pending, _ = ll.select_version(self.VERSIONS, _fm(self.TABLE), date, semantic)
        return v.commit, [p["commit"] for p in pending]

    def test_it_should_pick_the_latest_effective_date_not_the_latest_promulgation(self):
        self.assertEqual(self.pick("2026-12-31"), ("a", []))

    def test_it_should_report_an_earlier_promulgated_amendment_as_pending(self):
        self.assertEqual(self.pick("2026-06-15"), ("b", ["a"]))

    def test_it_should_still_pick_by_promulgation_when_asked(self):
        self.assertEqual(self.pick("2026-12-31", "공포일자"), ("b", []))

    def test_it_should_prefer_the_newest_promulgation_for_the_same_effective_date(self):
        table = {**self.TABLE, "b": {"공포일자": "2026-06-02", "시행일자": "2026-07-01"}}
        v, _, _, _ = ll.select_version(self.VERSIONS, _fm(table), "2026-12-31", "시행일자")
        self.assertEqual(v.commit, "b")


def _same_name_repo(root: pathlib.Path) -> _GitRepo:
    """Like 근로기준법: 법률.md is the law repealed in 1997, 법률(법률).md the one enacted then under the same name."""
    def git(*args, date="1990-01-13T00:00:00"):
        env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       check=True, capture_output=True, env=env)
    git("init", "-q")
    folder = root / "kr" / "같은이름법"
    folder.mkdir(parents=True)
    (folder / "법률.md").write_text(_law("옛 같은이름법", "001871", "1990-01-13", "1990-01-13"), encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "old")
    (folder / "법률(법률).md").write_text(_law("새 같은이름법", "001872", "2026-04-07", "2026-10-08"), encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "new", date="2026-04-07T00:00:00")
    git("update-ref", ll.REMOTE_REF, "HEAD")
    return _GitRepo(root)


class SameNameLawTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = _same_name_repo(pathlib.Path(tmp.name))

    def run_cmd(self, *argv):
        return ll.cmd_law(ll.build_parser("2026-12-31").parse_args(argv), self.repo)

    def test_it_should_return_the_law_in_force_among_files_of_the_same_name(self):
        result = self.run_cmd("article", "같은이름법", "1")
        self.assertIn("새 같은이름법 본문", result["text"])
        self.assertTrue(any("법률.md" in w for w in result["meta"]["warnings"]), result["meta"]["warnings"])

    def test_it_should_return_the_older_law_for_a_date_before_the_new_one(self):
        result = self.run_cmd("article", "같은이름법", "1", "--date", "2000-01-01")
        self.assertIn("옛 같은이름법 본문", result["text"])

    def test_it_should_honour_an_exact_category(self):
        result = self.run_cmd("get", "같은이름법", "--category", "법률(법률)")
        self.assertEqual(result["meta"]["path"], "kr/같은이름법/법률(법률).md")
        self.assertEqual(result["meta"]["warnings"], [])

    def test_it_should_read_exactly_the_file_named_with_its_extension(self):
        result = self.run_cmd("get", "같은이름법", "--category", "법률.md")
        self.assertEqual(result["meta"]["path"], "kr/같은이름법/법률.md")
        self.assertEqual(self.run_cmd("history", "같은이름법", "--category", "법률.md")["path"], "kr/같은이름법/법률.md")

    def test_it_should_still_compare_same_name_laws_for_a_plain_category(self):
        """시행령 can only be asked for by category, so a plain one must not fall back to the repealed law's."""
        result = self.run_cmd("get", "같은이름법", "--category", "법률")
        self.assertEqual(result["meta"]["path"], "kr/같은이름법/법률(법률).md")
        self.assertTrue(any("--category '법률.md'" in w for w in result["meta"]["warnings"]), result["meta"]["warnings"])

    def test_it_should_rank_same_name_laws_by_the_date_asked_for(self):
        docs = {"kr/a/법률.md": ("2025-01-02", "2026-12-01"), "kr/a/법률(법률).md": ("2026-04-01", "2026-10-01")}

        def fake_select(_repo, path, _date, _semantic):
            promulgated, effective = docs[path]
            return SimpleNamespace(path=path, promulgated=promulgated, effective=effective, warnings=[]), ""
        with mock.patch.object(ll, "same_name_paths", return_value=list(docs)), \
                mock.patch.object(ll, "select_doc", side_effect=fake_select):
            picked = {s: ll.select_law(None, "kr/a/법률.md", "2026-12-31", s)[0].path for s in ("시행일자", "공포일자")}
        self.assertEqual(picked, {"시행일자": "kr/a/법률.md", "공포일자": "kr/a/법률(법률).md"})

    def test_history_should_follow_the_law_in_force_today(self):
        self.assertEqual(self.run_cmd("history", "같은이름법")["path"], "kr/같은이름법/법률(법률).md")


class RenamedLawTest(unittest.TestCase):
    PATH = "kr/옛이름법/법률.md"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)

    def test_it_should_return_the_old_law_until_the_renamed_one_is_in_force(self):
        repo = _renamed_law_repo(self.root)
        for date in ("2026-05-19", "2026-12-31", "2027-05-19"):
            sel, text = ll.select_doc(repo, self.PATH, date, "시행일자")
            self.assertIn("옛이름법 본문", text)
            self.assertEqual(sel.effective, "2024-02-17")
            self.assertTrue(any("새이름법" in w and "2027-05-20" in w for w in sel.warnings), sel.warnings)

    def test_it_should_keep_clamped_1970_commits_when_reading_a_document(self):
        repo = _renamed_law_repo(self.root)
        repo.versions = lambda _path: [ll.Version(v.commit, ll.CLAMPED_EPOCH_DATE, False) for v in ll.Repo.versions(repo, self.PATH)
                                       if not v.deleted]
        with self.assertRaisesRegex(ll.LookupError_, "해당하는 버전이 없습니다"):
            ll.select_doc(repo, self.PATH, "1965-01-01", "시행일자")  # read and compared, not skipped by commit date
        repo.show = lambda _c, _p: _law("옛이름법", "010001", "1958-02-22", "1960-01-01")
        self.assertEqual(ll.select_doc(repo, self.PATH, "1965-01-01", "시행일자")[0].effective, "1960-01-01")

    def test_it_should_not_mention_the_new_name_before_it_was_promulgated(self):
        sel, _ = ll.select_doc(_renamed_law_repo(self.root), self.PATH, "2026-05-18", "시행일자")
        self.assertEqual(sel.warnings, [])

    def test_it_should_name_the_new_law_once_it_is_in_force(self):
        repo = _renamed_law_repo(self.root)
        with self.assertRaisesRegex(ll.LookupError_, "2027-05-20.*새이름법"):
            ll.select_doc(repo, self.PATH, "2027-05-20", "시행일자")

    def test_it_should_name_the_new_law_from_its_promulgation_when_asked_by_that_date(self):
        repo = _renamed_law_repo(self.root)
        with self.assertRaisesRegex(ll.LookupError_, "2026-05-19.*새이름법"):
            ll.select_doc(repo, self.PATH, "2026-12-31", "공포일자")

    def test_it_should_not_claim_a_repeal_when_the_successor_is_unknown(self):
        repo = _renamed_law_repo(self.root, new_id="999999")  # an unrelated law added in the same commit
        with self.assertRaisesRegex(ll.LookupError_, "단정할 수 없") as caught:
            ll.select_doc(repo, self.PATH, "2026-12-31", "시행일자")
        self.assertNotIn("새이름법", str(caught.exception))

    def test_history_should_show_the_rename_instead_of_only_a_deletion(self):
        rows = ll.history_rows(_renamed_law_repo(self.root), self.PATH, 10)
        out = ll.render_text({"kind": "history", "title": "t", "path": self.PATH, "versions": rows})
        self.assertIn("2027-05-20", out)
        self.assertIn("새이름법", out)


class RepealedLawTest(unittest.TestCase):
    """A repealed law keeps its file with 상태: 시행; only the commit subject ends with (폐지) or (타법폐지)."""
    OLD = ll.Version("old", "2020-01-01", False)
    REPEAL = ll.Version("rep", "2026-04-28", False, repeal=True)  # like 환자안전법: in force until 2027-04-28
    TABLE: ClassVar = {"old": {"공포일자": "2020-01-01", "시행일자": "2020-01-01"},
                       "rep": {"공포일자": "2026-04-28", "시행일자": "2027-04-29", "출처": "https://example.test/law"}}

    def pick(self, versions, date, table=None, semantic="시행일자"):
        v, _, pending, warnings = ll.select_version(versions, _fm(table or self.TABLE), date, semantic)
        return v.commit, pending, warnings

    def test_it_should_report_the_repeal_from_its_effective_date(self):
        with self.assertRaisesRegex(ll.RepealedError, "2027-04-29.*폐지.*--date 2027-04-28"):
            self.pick([self.REPEAL, self.OLD], "2027-04-29")

    def test_it_should_return_the_law_and_announce_the_repeal_before_that_date(self):
        commit, pending, warnings = self.pick([self.REPEAL, self.OLD], "2027-04-28")
        self.assertEqual((commit, pending), ("old", []))
        self.assertTrue(any("2027-04-29" in w and "폐지" in w for w in warnings), warnings)

    def test_it_should_say_nothing_before_the_repeal_was_promulgated(self):
        self.assertEqual(self.pick([self.REPEAL, self.OLD], "2026-04-27"), ("old", [], []))

    def test_it_should_report_the_repeal_from_promulgation_when_asked_by_that_date(self):
        with self.assertRaisesRegex(ll.RepealedError, "2026-04-28"):
            self.pick([self.REPEAL, self.OLD], "2026-12-31", semantic="공포일자")

    def test_it_should_not_revive_an_older_amendment_after_the_repeal(self):
        """Like 에너지 및 자원사업 특별회계법: an amendment of 2022 was to take effect after the repeal."""
        table = {**self.TABLE, "late": {"공포일자": "2022-06-10", "시행일자": "2027-05-31"}}
        versions = [self.REPEAL, ll.Version("late", "2022-06-10", False), self.OLD]
        with self.assertRaises(ll.RepealedError):
            self.pick(versions, "2027-06-01", table)

    def test_it_should_let_the_repeal_win_when_an_amendment_takes_effect_the_same_day(self):
        """Like 교통ㆍ에너지ㆍ환경세법 on 2028-01-01: an amendment promulgated after the repeal has the same 시행일자."""
        table = {**self.TABLE, "new": {"공포일자": "2026-06-09", "시행일자": "2027-04-29"}}
        with self.assertRaises(ll.RepealedError):
            self.pick([ll.Version("new", "2026-06-09", False), self.REPEAL, self.OLD], "2027-04-29", table)

    def test_it_should_keep_a_law_amended_after_a_repeal_that_did_not_happen(self):
        """Like 교통ㆍ에너지ㆍ환경세법: repeal promulgated in 2009, postponed by every later amendment."""
        table = {**self.TABLE, "new": {"공포일자": "2027-04-01", "시행일자": "2027-06-01"}}
        commit, _, warnings = self.pick([ll.Version("new", "2027-04-01", False), self.REPEAL, self.OLD], "2027-12-31", table)
        self.assertEqual(commit, "new")
        self.assertTrue(any("2026-04-28" in w and "폐지" in w for w in warnings), warnings)


def _repealed_law_repo(root: pathlib.Path, subject: str) -> _GitRepo:
    def git(*args, date="1990-01-13T00:00:00"):
        env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       check=True, capture_output=True, env=env)
    git("init", "-q")
    path = root / "kr" / "없앤법" / "법률.md"
    path.parent.mkdir(parents=True)
    path.write_text(_law("없앤법", "000001", "1990-01-13", "1990-01-13"), encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "법률: 없앤법 (제정)")
    path.write_text(_law("없앤법", "000001", "2026-03-24", "2026-10-02"), encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", f"법률: 없앤법 ({subject})", date="2026-03-24T00:00:00")
    git("update-ref", ll.REMOTE_REF, "HEAD")
    return _GitRepo(root)


class RepealedLawRepoTest(unittest.TestCase):
    def repo(self, subject):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return _repealed_law_repo(pathlib.Path(tmp.name), subject)

    def run_cmd(self, repo, *argv):
        return ll.cmd_law(ll.build_parser("2026-12-31").parse_args(argv), repo)

    def test_it_should_read_the_repeal_from_the_commit_subject(self):
        for subject in ("폐지", "타법폐지"):
            with self.assertRaises(ll.RepealedError):
                self.run_cmd(self.repo(subject), "article", "없앤법", "1")

    def test_it_should_not_take_a_repeal_and_reenactment_for_a_repeal(self):
        for subject in ("폐지제정", "일부개정"):
            self.assertEqual(self.run_cmd(self.repo(subject), "get", "없앤법")["meta"]["effective"], "2026-10-02")

    def test_it_should_return_the_last_text_before_the_repeal(self):
        result = self.run_cmd(self.repo("폐지"), "article", "없앤법", "1", "--date", "2026-10-01")
        self.assertEqual(result["meta"]["effective"], "1990-01-13")

    def test_history_should_mark_the_repeal(self):
        out = ll.render_text(self.run_cmd(self.repo("타법폐지"), "history", "없앤법"))
        self.assertIn("2026-10-02 폐지", out)

    def test_it_should_report_the_latest_repeal_among_laws_of_the_same_name(self):
        errors = {"kr/a/법률.md": ll.RepealedError("옛", "1997-03-13"), "kr/a/법률(법률).md": ll.RepealedError("새", "2026-10-02")}

        def fake_select(_repo, path, _date, _semantic):
            raise errors[path]
        with mock.patch.object(ll, "same_name_paths", return_value=list(errors)), \
                mock.patch.object(ll, "select_doc", side_effect=fake_select), \
                self.assertRaisesRegex(ll.RepealedError, "새"):
            ll.select_law(None, "kr/a/법률.md", "2026-12-31", "시행일자")


if __name__ == "__main__":
    unittest.main()
