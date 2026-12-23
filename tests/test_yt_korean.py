"""Korean support in the yt-* tools, and English output staying as upstream. Run: python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILLS / "yt-script"))
import korean  # noqa: E402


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


class KoreanStem(unittest.TestCase):
    def test_ra_nouns_keep_their_stem(self):
        for word, expected in (("카메라는", "카메라"), ("오페라는", "오페라"), ("인프라는", "인프라"),
                               ("사람이라는", "사람"), ("드라마라는", "드라마")):
            with self.subTest(word=word):
                self.assertEqual(korean.stem(word), expected)

    def test_one_syllable_noun_with_particle(self):
        for word, expected in (("돈을", "돈"), ("일을", "일"), ("집에", "집"), ("차가", "차"),
                               ("돈으로", "돈"), ("집에서는", "집")):
            with self.subTest(word=word):
                self.assertEqual(korean.stem(word), expected)

    def test_ordinary_words_are_not_cut(self):
        for word in ("가이드", "사이트", "아이디", "결과", "효과", "사과", "아들", "마을", "국가", "작가"):
            with self.subTest(word=word):
                self.assertEqual(korean.stem(word), word)
        self.assertEqual(korean.stem("유튜브는"), "유튜브")
        self.assertEqual(korean.stem("자동화에서는"), "자동화")

    def test_short_noun_title_duplicate(self):
        self.assertIn("duplicate", title_issues("돈을 버는 법", "돈"))


class KoreanSharedWords(unittest.TestCase):
    def test_two_syllable_word_does_not_match_inside_longer_word(self):
        for short, long in (("서울", "서울대생"), ("자동", "자동차"), ("사과", "사과문"), ("이유", "이유식")):
            with self.subTest(word=short):
                self.assertEqual(korean.shared_words({short}, {long}), set())
        self.assertNotIn("duplicate", title_issues("서울 맛집 30일 정리", "서울대생"))

    def test_three_syllable_compound_still_matches(self):
        self.assertEqual(korean.shared_words({"유튜브자동화", "결과"}, {"자동화", "끝"}), {"자동화"})
        self.assertIn("duplicate", title_issues("유튜브자동화 30일 결과", "자동화 끝"))
        self.assertEqual(korean.shared_words({"돈"}, {"돈"}), {"돈"})


class KoreanMarkerRegex(unittest.TestCase):
    def test_you_ignores_greetings(self):
        for text in ("안녕히 가세요", "안녕하세요", "안녕히 계세요"):
            with self.subTest(text=text):
                self.assertIsNone(korean.YOU.search(text))

    def test_you_finds_direct_address(self):
        for text in ("네 채널이 망하는 이유", "너만 모르는 사실", "여러분이 매달 50만원을 날리고 있는 이유"):
            with self.subTest(text=text):
                self.assertIsNotNone(korean.YOU.search(text))

    def test_stake_ignores_idioms(self):
        for text in ("자기 전에", "잠들기 전에 듣는 노래", "죽어라 노력했습니다", "죽을 만큼 힘들었어요"):
            with self.subTest(text=text):
                self.assertIsNone(korean.STAKE.search(text))

    def test_stake_finds_real_risk(self):
        for text in ("계정 정지됩니다", "조회수 폭락", "파산했습니다", "늦기 전에", "100만원 손해"):
            with self.subTest(text=text):
                self.assertIsNotNone(korean.STAKE.search(text))

    def test_concrete_finds_numerals_and_large_units(self):
        for text in ("한 번에 끝내기", "두 번째 기회", "일주일 만에 성공", "열두 가지 방법", "백만 원 벌기", "십억 매출"):
            with self.subTest(text=text):
                self.assertIsNotNone(korean.CONCRETE.search(text))
        for text in ("오만한 태도", "이만큼 컸다", "이게 전세 개념입니다"):
            with self.subTest(text=text):
                self.assertIsNone(korean.CONCRETE.search(text))

    def test_topic_words_keep_nouns_that_look_like_verbs(self):
        words = korean.topic_words("바다 필요 중요 수요 가요 주요 개요")
        for word in ("바다", "필요", "중요", "수요", "가요", "주요", "개요"):
            with self.subTest(word=word):
                self.assertIn(word, words)


class HookScoreInversion(unittest.TestCase):
    GOOD = ("월급 300만원 직장인이 부업으로 3개월 만에 100만원 버는 방법",
            "지금 올리는 쇼츠, 3초 만에 꺼지는 진짜 이유")
    GREETING = "안녕하세요! 시청자 여러분, 구독과 좋아요 눌러주세요! 10분 안에 끝나요?"
    STUFFED = "당신 여러분 본인 왜 어떻게 절대 죽어라 망한 1 2 3 잃고 손해 낭비?"

    def test_greeting_and_cta_do_not_outrank_specific_hooks(self):
        greeting = hook(self.GREETING)
        for text in self.GOOD:
            with self.subTest(text=text):
                self.assertGreater(hook(text)["verdict"], greeting["verdict"] + 5)

    def test_cta_is_penalised_in_address_and_specificity(self):
        r = hook(self.GREETING)
        self.assertLess(r["properties"]["SPECIFICITY"], 34)
        self.assertLess(r["properties"]["ADDRESS"], hook("이 버튼 절대 누르지 마세요")["properties"]["ADDRESS"])

    def test_keyword_stuffing_is_not_strong(self):
        r = hook(self.STUFFED)
        self.assertNotEqual(r["band"], "STRONG")
        self.assertLess(r["verdict"], 72)
        self.assertLess(r["verdict"], hook(self.GOOD[1])["verdict"])


class OwnSkillsScript(unittest.TestCase):
    SCRIPT = ROOT / "setup" / "own-skills.sh"

    def test_bash_syntax(self):
        r = subprocess.run(["bash", "-n", str(self.SCRIPT)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def _run(self, tmp, home, dotfiles, log, fake=None):
        bindir = tmp / "bin"
        bindir.mkdir(exist_ok=True)
        fc = bindir / "fc-list"   # pretend the Korean font is already there so apt-get is not called
        fc.write_text("#!/bin/sh\necho NanumGothic\n")
        fc.chmod(0o755)
        for name, body in (fake or {}).items():
            f = bindir / name
            f.write_text(body)
            f.chmod(0o755)
        env = dict(os.environ, HOME=str(home), DOTFILES_DIR=str(dotfiles), LOG=str(log),
                   PATH=f"{bindir}:{os.environ['PATH']}")
        return subprocess.run(["bash", str(self.SCRIPT)], env=env, capture_output=True, text=True)

    def test_unmanaged_skill_is_kept_and_managed_copy_is_replaced(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = pathlib.Path(tmp_dir)
            dotfiles = tmp / "dotfiles"
            for name, body in (("yt-demo", "new"), ("other", "no skill file")):
                (dotfiles / "skills" / name).mkdir(parents=True)
                if name == "yt-demo":
                    (dotfiles / "skills" / name / "SKILL.md").write_text(body + "\n")
                    (dotfiles / "skills" / name / "tool.py").write_text("print('new')\n")
            home = tmp / "home"
            unmanaged = home / ".claude" / "skills" / "yt-demo"
            unmanaged.mkdir(parents=True)
            (unmanaged / "SKILL.md").write_text("mine\n")
            (home / ".agents" / "skills").mkdir(parents=True)
            log = tmp / "install.log"

            r = self._run(tmp, home, dotfiles, log)
            self.assertEqual(r.returncode, 0, r.stderr)
            text_log = log.read_text(encoding="utf-8")
            self.assertIn("yt-demo skipped: unmanaged existing skill", text_log)
            self.assertIn("other skipped: no SKILL.md", text_log)
            # the user's own folder is untouched and carries no marker
            self.assertEqual((unmanaged / "SKILL.md").read_text(), "mine\n")
            self.assertFalse((unmanaged / ".managed-by-dotfiles").exists())
            # a fresh destination gets the copy and the marker
            codex = home / ".agents" / "skills" / "yt-demo"
            self.assertTrue((codex / ".managed-by-dotfiles").exists())
            self.assertEqual((codex / "tool.py").read_text(), "print('new')\n")
            # a second run replaces our own marked copy and leaves no staging folders behind
            (dotfiles / "skills" / "yt-demo" / "SKILL.md").write_text("newer\n")
            r = self._run(tmp, home, dotfiles, log)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((codex / "SKILL.md").read_text(), "newer\n")
            self.assertTrue((codex / ".managed-by-dotfiles").exists())
            self.assertEqual(list((home / ".agents" / "skills").glob(".*staging*")), [])
            self.assertEqual(list((home / ".agents" / "skills").glob(".*previous*")), [])

    def test_failed_staging_keeps_the_installed_skill(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = pathlib.Path(tmp_dir)
            dotfiles = tmp / "dotfiles"
            (dotfiles / "skills" / "yt-demo").mkdir(parents=True)
            (dotfiles / "skills" / "yt-demo" / "SKILL.md").write_text("new\n")
            home = tmp / "home"
            installed = home / ".claude" / "skills" / "yt-demo"
            installed.mkdir(parents=True)
            (installed / "SKILL.md").write_text("working\n")
            (installed / ".managed-by-dotfiles").write_text("")
            (home / ".agents" / "skills").mkdir(parents=True)
            log = tmp / "install.log"

            r = self._run(tmp, home, dotfiles, log, fake={"mktemp": "#!/bin/sh\nexit 1\n"})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("yt-demo skipped: staging failed", log.read_text(encoding="utf-8"))
            self.assertEqual((installed / "SKILL.md").read_text(), "working\n")
            self.assertTrue((installed / ".managed-by-dotfiles").exists())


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
