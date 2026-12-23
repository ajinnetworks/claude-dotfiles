"""Korean support in the yt-* tools, and English output staying as upstream. Run: python3 -m unittest discover -s tests"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SKILLS = pathlib.Path(__file__).resolve().parent.parent / "skills"
sys.dont_write_bytecode = True


def run(tool: str, *args: str):
    out = subprocess.run([sys.executable, "-B", str(SKILLS / tool), *args, "--json"],
                         capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


def hook(text: str) -> dict:
    return run("yt-script/hookscore.py", "--hook", text)[0]


def title_issues(title: str, thumb: str = "") -> dict:
    args = ["--title", title] + (["--thumb", thumb] if thumb else [])
    return dict(run("yt-package/title.py", *args)[0]["issues"])


def with_file(name: str, text: str, tool: str, *args: str):
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / name
        path.write_text(text, encoding="utf-8")
        return run(tool, str(path), *args)


def srt(lines: list[str], step: int = 12, length: int = 11) -> str:
    def ts(sec: int) -> str:
        return f"00:{sec // 60:02d}:{sec % 60:02d},000"
    return "\n".join(f"{i + 1}\n{ts(i * step)} --> {ts(i * step + length)}\n{t}\n" for i, t in enumerate(lines))


class HookKorean(unittest.TestCase):
    STRONG = ("당신이 유튜브를 30일 만에 포기하는 이유, 첫 3초에서 시청자를 잃기 때문은 아닙니다",
              "여러분이 매달 50만원을 날리고 있는 이유, 왜 아무도 말해주지 않을까요?")
    WEAK = ("안녕하세요 오늘은 정말 대박 영상을 준비했습니다 구독 좋아요 부탁드려요",
            "진짜 역대급으로 엄청난 꿀팁 영상입니다")

    def test_strong_hooks_outrank_weak_ones(self):
        self.assertGreater(min(hook(t)["verdict"] for t in self.STRONG),
                           max(hook(t)["verdict"] for t in self.WEAK) + 15)

    def test_number_with_korean_unit_is_concrete(self):
        self.assertGreater(hook("30일 동안 해봤습니다")["properties"]["SPECIFICITY"],
                           hook("오래 동안 해봤습니다")["properties"]["SPECIFICITY"])

    def test_native_numeral_is_concrete_but_not_inside_a_word(self):
        self.assertGreater(hook("딱 세 가지만 바꿨습니다")["properties"]["SPECIFICITY"], 34)
        self.assertEqual(hook("이게 전세 개념입니다")["properties"]["SPECIFICITY"], 34)

    def test_address_without_pronoun(self):
        self.assertGreater(hook("이 버튼 절대 누르지 마세요")["properties"]["ADDRESS"], 26)

    def test_formulas(self):
        for text, name in (("AI 직원에게 채널을 30일 동안 맡겨봤습니다", "I Tried It"),
                           ("다들 매일 올리라고 합니다 그건 틀렸습니다", "Contrarian Flip"),
                           ("올리기 전에 이것부터 확인하세요 업로드하지 마세요", "The Warning")):
            with self.subTest(text=text):
                self.assertEqual(hook(text)["formula"], name)


class TitleKorean(unittest.TestCase):
    def test_duplicate_thumbnail(self):
        for title, thumb in (("유튜브 자동화 30일 실험 결과", "유튜브 자동화"),
                             ("유튜브 자동화를 30일 해봤다", "자동화"),
                             ("유튜브자동화 30일 결과", "자동화 끝")):
            with self.subTest(thumb=thumb):
                self.assertIn("duplicate", title_issues(title, thumb))

    def test_different_thumbnail_is_not_duplicate(self):
        self.assertNotIn("duplicate", title_issues("유튜브 자동화 30일 실험 결과", "직원 해고"))

    def test_vague_word(self):
        self.assertIn("vague", title_issues("역대급 충격적인 결과 3가지"))

    def test_native_numeral_counts_as_number(self):
        self.assertNotIn("no-number", title_issues("한 달 만에 구독자가 늘었다"))

    def test_wide_characters_reach_the_limit_sooner(self):
        self.assertIn("length", title_issues("가" * 31))
        self.assertNotIn("length", title_issues("a" * 31))


class TranscriptKorean(unittest.TestCase):
    def test_filler_and_restart(self):
        cuts = with_file("t.srt", srt(["오늘은 썸네일 제목을 테스트합니다", "음... 그러니까", "오늘은 썸네일 제목을 다시 테스트합니다",
                                       "네 번째 영상이 터졌습니다"]), "yt-edit/deadair.py")["cuts"]
        self.assertEqual([c["kind"] for c in cuts if c["kind"] != "DEAD"], ["REPEAT", "FILLER"])

    def test_chapter_titles_use_korean_topic_words(self):
        lines = ["썸네일을 바꿉니다", "썸네일은 글자가 핵심", "썸네일 색상 대비", "조명을 켭니다", "조명은 얼굴에", "조명 위치 조정",
                 "대본을 씁니다", "대본은 짧게", "대본 첫 문장"]
        out = with_file("t.srt", srt(lines), "yt-chapters/chapters.py", "--target", "3")
        self.assertTrue(out["valid"])
        self.assertIn("썸네일", out["chapters"][0]["draft_title"])


class ViralKorean(unittest.TestCase):
    def test_outlier_formula(self):
        rows = [{"channel": "A", "title": "작업 영상", "views": v} for v in (100, 110, 90)]
        rows.append({"channel": "A", "title": "AI에게 채널을 30일 동안 맡겨봤습니다", "views": 900})
        out = with_file("c.json", json.dumps(rows), "yt-viral/swipe.py")["outliers"]
        self.assertEqual([r["formula"] for r in out], ["I Tried It"])


class EnglishUnchanged(unittest.TestCase):
    """Values captured from upstream a2feb21."""
    def test_hook(self):
        r = hook("Your first 30 seconds are why nobody finishes your videos")
        self.assertEqual((r["verdict"], r["properties"]["SPECIFICITY"], r["properties"]["BREVITY"]), (56, 56, 100))

    def test_korean_patterns_do_not_count_for_english(self):
        out = subprocess.run([sys.executable, "-B", str(SKILLS / "yt-script/hookscore.py"), "--hook", "97% of people quit"],
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
        self.assertIn("(1 pattern matched)", out)

    def test_title(self):
        r = run("yt-package/title.py", "--title", "I tested 7 thumbnails in 30 days", "--thumb", "ONE WON")[0]
        self.assertEqual((r["score"], r["issues"]), (100, []))


if __name__ == "__main__":
    unittest.main()
