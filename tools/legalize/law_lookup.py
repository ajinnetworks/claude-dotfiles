#!/usr/bin/env python3
"""Look up Korean laws, precedents, administrative rules and local ordinances from legalize-kr Git mirrors.

Why this exists: `legalize-cli` reads files through the GitHub REST API, which cloud sessions restrict.
This helper uses local blobless clones (plain git over HTTPS) instead: no API, no token.

Datasets (each cloned on first use into $LEGALIZE_CACHE or ~/.cache/legalize-kr/<repo>):
  law        legalize-kr/legalize-kr   kr/{법령명}/{법률|시행령|시행규칙|...}.md       revisions = commits
  prec       legalize-kr/precedent-kr  {사건종류}/{대법원|하급심}/{법원}_{선고일}_{사건번호}.md  no revisions
  admrule    legalize-kr/admrule-kr    {기관경로...}/{종류}/{규칙명}/본문.md                revisions = commits
  ordinance  legalize-kr/ordinance-kr  {지자체}/{_본청|시군구|_교육청}/{종류}/{자치법규명}/본문.md  revisions = commits

Version selection for law/admrule/ordinance (the part that is easy to get wrong):
  * The newest file is often promulgated but NOT yet in force, so "current" is the latest 시행일자 <= date
    among all versions, not the latest 공포일자 (an earlier amendment can come into force after a newer one).
  * --semantic 공포일자 picks by promulgation (발령일자 for admrules) instead.
  * When a law is renamed, the data deletes the old file on the new one's 공포일자, but the old law stays in force until
    the new one's 시행일자. The two are matched by 법령ID; without a match the tool does not claim a repeal.
  * A repealed law keeps its file with 상태: 시행. The repeal is read from the commit subject, (폐지) or (타법폐지): from its
    시행일자 the lookup fails with that date, before it the law is returned with a warning.
  * Different laws can share a name (법률.md, 법률(법률).md: the 근로기준법 repealed in 1997 and today's). The one that
    changed last by the date asked for is used, and the others are named in a warning.
  * Commit dates before 1970 are clamped to 1970-01-01, so dates come from frontmatter only.
  * Article-level effective dates in 부칙 are NOT modelled (file-level only); output says so.

Usage:
  law_lookup.py article 산업안전보건법 제38조 [--date YYYY-MM-DD] [--semantic 시행일자|공포일자]
  law_lookup.py get 민법 --category 법률 | law_lookup.py history 산업안전보건법 --category 시행령
  law_lookup.py prec get 2024도5902 [--section 판결요지]
  law_lookup.py prec list --level 대법원 --from 2024-01-01 --grep 산업안전보건법 --limit 10
  law_lookup.py admrule get "공공데이터 관리지침" --agency 행정안전부 [--article 제2조]
  law_lookup.py admrule list --agency 고용노동부 --type 고시 --name 안전
  law_lookup.py ordinance get "주차장 설치 및 관리 조례" --jurisdiction 서울특별시 --subdivision 본청 --type 조례
  law_lookup.py ordinance history <name> [filters]
  add --json for machine-readable output, --refresh to force a fetch.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

GITHUB_BASE = "https://github.com/legalize-kr"
REMOTE_REF = "refs/remotes/origin/main"
CACHE_ROOT = Path(os.environ.get("LEGALIZE_CACHE", Path.home() / ".cache" / "legalize-kr"))
FETCH_MAX_AGE_SEC = 6 * 3600  # refetch at most every 6 hours unless --refresh
CLAMPED_EPOCH_DATE = "1970-01-01"  # author dates before 1970 are stored as this
UNKNOWN_DATE = "0000-00-00"  # some precedent filenames carry no decision date
BLOB_FETCH_CHUNK = 500
DEFAULT_MAX_SCAN = 3000  # cap on documents downloaded for --grep
DEFAULT_LIMIT = 20
DEFAULT_CATEGORY = "법률"
FILE_LEVEL_NOTE = "한계: 부칙의 조문별 시행일·경과조치는 반영하지 않음 (파일 단위 시행일 기준)."
KST = dt.timezone(dt.timedelta(hours=9))

ARTICLE_HEADING = re.compile(r"^#+\s*제(\d+)조(?:의(\d+))?(?=[\s(]|$)")
ARTICLE_QUERY = re.compile(r"^제?(\d+)조?(?:의(\d+))?$")
ADDENDA_HEADING = re.compile(r"^#+\s*부칙")
REPEAL_SUBJECT = re.compile(r"\((?:타법)?폐지\)$")  # commit subject; (폐지제정) is a re-enactment, not a repeal
ID_SUFFIX = re.compile(r"_(\d{6,})$")


class LookupError_(Exception):
    """User-facing lookup failure (unknown document, ambiguous match, no version for the date)."""


class RepealedError(LookupError_):
    """The law was repealed on or before the date asked for."""

    def __init__(self, message: str, since: str) -> None:
        super().__init__(message)
        self.since = since


@dataclass(frozen=True)
class Dataset:
    key: str
    repo: str
    promul_field: str  # field that plays the role of 공포일자
    title_field: str
    versioned: bool = True
    clone_hint: str = ""


DATASETS = {
    "law": Dataset("law", "legalize-kr", "공포일자", "제목", clone_hint="~200MB, 약 2~3분"),
    "prec": Dataset("prec", "precedent-kr", "선고일자", "사건명", versioned=False, clone_hint="~760MB, 약 5~6분"),
    "admrule": Dataset("admrule", "admrule-kr", "발령일자", "행정규칙명", clone_hint="~340MB, 약 2분"),
    "ordinance": Dataset("ordinance", "ordinance-kr", "공포일자", "자치법규명", clone_hint="~410MB, 약 3~4분"),
}


@dataclass(frozen=True)
class Version:
    commit: str
    commit_date: str
    deleted: bool
    oid: str = ""  # blob, for fetching several versions in one request
    repeal: bool = False  # the file then holds only "…을 폐지한다", still marked 상태: 시행


@dataclass(frozen=True)
class Successor:
    """The same law (same 법령ID) under a new name or category, added by the commit that deleted the old file."""
    title: str
    path: str
    promulgated: str
    effective: str


@dataclass(frozen=True)
class Doc:
    """One document path in a dataset, with fields parsed from the path only."""
    path: str
    oid: str
    kind: str  # 법령분류 / 사건종류 / 행정규칙종류 / 자치법규종류
    name: str  # display name (ID suffix stripped)
    scope: str  # agency path / jurisdiction+subdivision / court level
    court: str = ""
    date: str = ""
    case_no: str = ""


@dataclass
class Selected:
    dataset: str
    title: str
    path: str
    commit: str
    promulgated: str
    effective: str
    source: str
    semantic: str
    target_date: str
    github_url: str
    newer_unenforced: list[dict[str, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ---------- pure functions (unit-tested) ----------

def norm(text: str) -> str:
    return re.sub(r"\s+", "", text)


def parse_frontmatter(text: str) -> dict[str, str]:
    """Return top-level scalar keys of the leading YAML block (quotes stripped)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([^\s:#\-][^:]*):\s*(.*)$", line)
        if m:
            out[m.group(1).strip()] = m.group(2).strip().strip("'\"")
    return out


def parse_article_query(raw: str) -> tuple[int, int | None]:
    m = ARTICLE_QUERY.match(norm(raw))
    if not m:
        raise LookupError_(f"조문 번호 형식이 아닙니다: {raw!r} (예: 제38조, 38, 제4조의2)")
    return int(m.group(1)), int(m.group(2)) if m.group(2) else None


def extract_article(text: str, jo: int, sub: int | None) -> str | None:
    """Return the article block (heading through the line before the next heading), main body only."""
    collected: list[str] = []
    inside = False
    for line in text.splitlines():
        if ADDENDA_HEADING.match(line):
            break  # 부칙 has its own 제1조..., never match those
        if line.startswith("#"):
            if inside:
                break
            m = ARTICLE_HEADING.match(line)
            if m and int(m.group(1)) == jo and (int(m.group(2)) if m.group(2) else None) == sub:
                inside = True
        if inside:
            collected.append(line)
    return "\n".join(collected).strip() if collected else None


def extract_section(text: str, heading: str) -> str | None:
    """Return a '## heading' section of a precedent (판시사항, 판결요지, 참조조문, 참조판례, 판례내용)."""
    m = re.search(rf"^##\s*{re.escape(heading)}\s*$(.*?)(?=^##\s|\Z)", text, flags=re.MULTILINE | re.DOTALL)
    return m.group(1).strip() if m else None


def promulgated_by(v: Version, target: str) -> bool:
    """False when `v` was promulgated after `target`, so it cannot be in force by then either."""
    return v.commit_date <= target or v.commit_date == CLAMPED_EPOCH_DATE


def select_version(
    versions: list[Version],
    read_fm: Callable[[str], dict[str, str]],
    target: str,
    date_field: str,
    promul_field: str = "공포일자",
    find_successor: Callable[[Version], Successor | None] = lambda _v: None,
) -> tuple[Version, dict[str, str], list[dict[str, str]], list[str]]:
    """Pick the version in force on `target`: the latest `date_field` <= target. `versions` is newest first.

    Every version promulgated by `target` is compared, because an amendment promulgated earlier can come into force
    later than a newer one. For the same date a repeal wins, then the newest promulgation.
    Returns (version, frontmatter, promulgated-but-not-in-force versions, warnings).
    A version with an empty `date_field` falls back to `promul_field` and adds a warning.
    A deletion is dated at the promulgation of the renamed law, so the old law stays in force until that one's 시행일자.
    A repeal counts from its own date, and no version promulgated before it can come into force after that. A version
    promulgated after it can: a repeal can be postponed by later amendments (교통ㆍ에너지ㆍ환경세법).
    """
    best: tuple[str, Version, dict[str, str], list[str]] | None = None
    pending: list[dict[str, str]] = []
    warnings: list[str] = []
    undated: list[str] = []
    for v in versions:
        if not promulgated_by(v, target):
            continue
        if v.deleted:
            if best is None:  # a file deleted and added again later is judged by the later versions
                warnings.append(check_deletion(v, find_successor(v), target, by_effective=date_field == "시행일자"))
            continue
        fm = read_fm(v.commit)
        value = fm.get(date_field) or fm.get(promul_field, "")
        if not value:
            undated.append(v.commit[:10])
            continue
        if fm.get(promul_field, "") > target:
            continue  # its commit date is clamped to 1970
        if v.repeal:
            if value > target:
                warnings.append(f"{value}에 폐지될 예정 (공포 {fm.get(promul_field, '')})")
                continue
            if best is None or value >= best[0]:
                raise repealed(fm, value, promul_field)
            warnings.append(f"{fm.get(promul_field, '')}에 공포된 폐지({value} 시행) 기록이 있으나 그 뒤에 공포된 개정이 있어 시행 중으로 "
                            "판단함. 국가법령정보센터(law.go.kr)에서 확인하세요.")
            break
        if value > target:
            pending.append({"commit": v.commit[:10], promul_field: fm.get(promul_field, ""), "시행일자": fm.get("시행일자", "")})
        elif best is None or value > best[0]:
            fallback = [] if fm.get(date_field) else [
                f"commit {v.commit[:10]}에 {date_field}가 비어 있어 {promul_field}({value})로 대체 판단함."]
            best = (value, v, fm, fallback)
        if best and date_field == promul_field:
            break  # already ordered by promulgation
    if undated:
        warnings.append(f"날짜가 없어 비교하지 못한 버전이 있음: commit {', '.join(undated)}")
    if best is None:
        raise LookupError_(f"{target} 기준({date_field})으로 해당하는 버전이 없습니다." + "".join(f" {w}" for w in warnings))
    return best[1], best[2], pending, warnings + best[3]


def repealed(fm: dict[str, str], since: str, promul_field: str) -> RepealedError:
    last_day = dt.date.fromisoformat(since) - dt.timedelta(days=1)
    return RepealedError(f"{since}부터 폐지된 법령입니다 (공포 {fm.get(promul_field, '')}). 폐지 전 내용은 --date {last_day}로 조회하세요. "
                         f"출처: {fm.get('출처', '')}", since)


def check_deletion(v: Version, new: Successor | None, target: str, by_effective: bool) -> str:
    """Return a warning when the law was still in force on `target` despite the deletion; raise otherwise."""
    if new is None:
        raise LookupError_(f"이 법령 파일은 데이터에서 삭제됐고(commit {v.commit[:10]}, {v.commit_date}) 후속 법령을 확인하지 "
                           f"못했습니다. {target}에 폐지된 상태라고 단정할 수 없으니 국가법령정보센터(law.go.kr)에서 확인하세요.")
    changed = (new.effective or new.promulgated) if by_effective else new.promulgated
    if changed <= target:
        raise LookupError_(f"{changed}부터 「{new.title}」 파일로 옮겨졌습니다 (제명·소관 변경 등, 공포 {new.promulgated} · 시행 {new.effective}). "
                           f"이 파일로 조회하세요: {new.path}")
    return f"{changed}부터는 「{new.title}」 버전이 시행 예정이며 파일이 옮겨짐 (공포 {new.promulgated}, {new.path})"


def parse_doc(dataset: str, path: str, oid: str = "") -> Doc | None:
    """Parse a repository path into a Doc; None for non-document paths (README etc.)."""
    parts = path.split("/")
    if dataset == "prec":
        if len(parts) != 3 or not parts[2].endswith(".md"):
            return None
        pieces = parts[2][:-3].split("_", 2)
        if len(pieces) < 3:
            return None
        court, date, rest = pieces
        return Doc(path, oid, kind=parts[0], name=rest, scope=parts[1], court=court, date=date, case_no=rest)
    if parts[-1] != "본문.md":
        return None
    if dataset == "admrule" and len(parts) >= 4:
        return Doc(path, oid, kind=parts[-3], name=ID_SUFFIX.sub("", parts[-2]), scope="/".join(parts[:-3]))
    if dataset == "ordinance" and len(parts) == 5:
        return Doc(path, oid, kind=parts[2], name=ID_SUFFIX.sub("", parts[3]), scope=f"{parts[0]}/{parts[1]}")
    return None


CASE_TOKEN = re.compile(r"^(\d{2,4}[가-힣]+)(\d+)$")  # 2021므15145 -> ("2021므", "15145")


def case_numbers(case_no: str) -> list[str]:
    """Full case numbers in a filename's case part, expanding abbreviated ones.

    A combined judgment writes later numbers of the same year and type as digits only:
    "2021므15145_15152" holds 2021므15145 and 2021므15152. A digits-only token takes the year and type
    of the full number right before it; any other token (본소, 반소...) ends that run.
    """
    out: list[str] = []
    prefix = ""
    for tok in case_no.split("_"):
        m = CASE_TOKEN.match(tok)
        if m:
            prefix = m.group(1)
            out.append(tok)
        elif tok.isdigit() and prefix:
            out.append(prefix + tok)
        else:
            prefix = ""
    return out


def match_case_no(doc: Doc, query: str) -> bool:
    """True when the case number is one of the filename's case numbers (2003다1205 != 2003다12050)."""
    q = norm(query)
    if q in case_numbers(doc.case_no):
        return True
    return re.search(rf"(?:^|_){re.escape(q)}(?!\d)", doc.case_no) is not None


def filter_docs(docs: Iterable[Doc], *, kind: str | None = None, scope: str | None = None,
                scope_exact_first: str | None = None, court: str | None = None,
                date_from: str | None = None, date_to: str | None = None) -> list[Doc]:
    """Path-level filters. `scope` is a substring of the scope; `scope_exact_first` must equal its first segment."""
    out = []
    for d in docs:
        if kind and d.kind != kind:
            continue
        if scope and norm(scope) not in norm(d.scope):
            continue
        if scope_exact_first and d.scope.split("/")[0] != scope_exact_first:
            continue
        if court and norm(court) not in norm(d.court):
            continue
        if (date_from or date_to) and d.date == UNKNOWN_DATE:
            continue
        if date_from and d.date < date_from:
            continue
        if date_to and d.date > date_to:
            continue
        out.append(d)
    return out


def rank_by_name(docs: Iterable[Doc], query: str) -> list[Doc]:
    """Return the best tier of name matches: exact > truncated-prefix > substring."""
    key = norm(query)
    tiers: dict[int, list[Doc]] = {0: [], 1: [], 2: []}
    for d in docs:
        name = norm(d.name)
        if name == key:
            tiers[0].append(d)
        elif name.startswith(key) or (len(name) >= 20 and key.startswith(name)):
            tiers[1].append(d)  # long names are truncated in paths, so the path may be a prefix of the query
        elif key in name:
            tiers[2].append(d)
    return next((t for t in tiers.values() if t), [])


# ---------- git access ----------

class Repo:
    def __init__(self, ds: Dataset) -> None:
        self.ds = ds
        self.dir = CACHE_ROOT / ds.repo
        self._index: list[Doc] | None = None

    def git(self, *args: str, data: bytes | None = None) -> bytes:
        res = subprocess.run(["git", "-C", str(self.dir), "-c", "core.quotepath=off",
                              "-c", "fetch.negotiationAlgorithm=noop", *args],
                             input=data, capture_output=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"git {' '.join(args[:3])} failed: {res.stderr.decode(errors='replace').strip()}")
        return res.stdout

    def text(self, *args: str) -> str:
        return self.git(*args).decode()

    def ensure(self, refresh: bool) -> None:
        stamp = self.dir / ".last_fetch"
        if not (self.dir / ".git").exists():
            CACHE_ROOT.mkdir(parents=True, exist_ok=True)
            print(f"[legalize] {self.ds.repo} 최초 1회 clone 중 ({self.ds.clone_hint})...", file=sys.stderr)
            subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout",
                            f"{GITHUB_BASE}/{self.ds.repo}.git", str(self.dir)], check=True)
            for key, value in (("gc.auto", "0"), ("maintenance.auto", "false")):
                self.git("config", key, value)  # avoid auto-gc after every lazy fetch
            refresh = True
        elif not refresh and stamp.exists() and time.time() - stamp.stat().st_mtime < FETCH_MAX_AGE_SEC:
            return
        print(f"[legalize] {self.ds.repo} 원격 업데이트 확인 중...", file=sys.stderr)
        # '+' accepts force-pushes, which the data repos are documented to use.
        self.git("fetch", "-q", "--filter=blob:none", "origin", f"+refs/heads/main:{REMOTE_REF}")
        if self.ds.versioned:
            self.git("commit-graph", "write", "--reachable", "--changed-paths", "--split")  # path history ~0.5s
        stamp.touch()

    def index(self) -> list[Doc]:
        if self._index is None:
            docs = []
            for line in self.text("ls-tree", "-r", REMOTE_REF).splitlines():
                meta, path = line.split("\t", 1)
                doc = parse_doc(self.ds.key, path, meta.split()[2])
                if doc:
                    docs.append(doc)
            self._index = docs
        return self._index

    def read_blobs(self, oids: list[str]) -> dict[str, str]:
        """Fetch missing blobs in batches (one request per chunk), then read them all."""
        out: dict[str, str] = {}
        for i in range(0, len(oids), BLOB_FETCH_CHUNK):
            chunk = oids[i:i + BLOB_FETCH_CHUNK]
            self.git("fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", *chunk)
            raw = self.git("cat-file", "--batch", data=("\n".join(chunk) + "\n").encode())
            pos = 0
            while pos < len(raw):
                nl = raw.index(b"\n", pos)
                oid, _typ, size = raw[pos:nl].decode().split()
                start = nl + 1
                out[oid] = raw[start:start + int(size)].decode(errors="replace")
                pos = start + int(size) + 1
        return out

    def versions(self, path: str) -> list[Version]:
        out = self.text("log", "--format=@%H\t%ad\t%s", "--date=short", "--no-renames", "--raw", "--abbrev=40",
                        REMOTE_REF, "--", path)
        versions: list[Version] = []
        commit = date = subject = ""
        for line in out.splitlines():
            if line.startswith("@"):
                commit, date, subject = line[1:].split("\t", 2)
            elif line and commit:
                _old_mode, _new_mode, _old, oid, status = line.split("\t")[0].split()
                versions.append(Version(commit, date, deleted=status == "D", oid=oid,
                                        repeal=status != "D" and bool(REPEAL_SUBJECT.search(subject))))
                commit = ""
        return versions

    def prefetch(self, versions: list[Version]) -> None:
        """Download the versions' blobs in one request; show() would otherwise fetch them one at a time."""
        oids = sorted({v.oid for v in versions if not v.deleted})
        for i in range(0, len(oids), BLOB_FETCH_CHUNK):
            self.git("fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--filter=blob:none",
                     *oids[i:i + BLOB_FETCH_CHUNK])

    def show(self, commit: str, path: str) -> str:
        return self.text("show", f"{commit}:{path}")

    def successor(self, v: Version, path: str) -> Successor | None:
        """Find the file that replaced the one `v` deleted: added by the same commit, with the same 법령ID."""
        law_id = parse_frontmatter(self.show(f"{v.commit}^", path)).get("법령ID")
        if not law_id:
            return None
        added = self.text("show", "--no-renames", "--diff-filter=A", "--format=", "--name-only", v.commit).splitlines()
        for new_path in (p for p in added if p.endswith(".md")):
            fm = parse_frontmatter(self.show(v.commit, new_path))
            if fm.get("법령ID") == law_id and fm.get(self.ds.promul_field):
                return Successor(fm.get(self.ds.title_field, new_path), new_path,
                                 fm[self.ds.promul_field], fm.get("시행일자", ""))
        return None

    def url(self, path: str, ref: str = "main") -> str:
        return f"{GITHUB_BASE}/{self.ds.repo}/blob/{ref}/{path}"


# ---------- resolution ----------

def law_files_in_history(repo: Repo, law_dir: str) -> list[str]:
    """Every .md file directly under law_dir that any commit touched, deleted ones included."""
    out = repo.text("log", "--format=", "--name-only", REMOTE_REF, "--", f"{law_dir}/")
    return sorted({p for p in out.splitlines()
                   if p.startswith(f"{law_dir}/") and p.endswith(".md") and "/" not in p[len(law_dir) + 1:]})


def resolve_law_path(repo: Repo, law: str, category: str | None) -> tuple[str, str]:
    """Pick the law's file for `category` (default 법률).

    Files deleted from the current tree (폐지·통합, e.g. a 법률 replaced by a new law while its 시행령 stays) are
    looked up in the history; select_version decides whether the old law was still in force on the date asked for.
    The history (about 1 s) is read only when the current tree lacks the file asked for.
    """
    law_dir = "kr/" + norm(law)
    current = [p for p in repo.text("ls-tree", "--name-only", REMOTE_REF, f"{law_dir}/").splitlines() if p.endswith(".md")]
    cats = {Path(f).stem: f for f in current}
    wanted = category or DEFAULT_CATEGORY
    if wanted not in cats:
        for f in law_files_in_history(repo, law_dir):
            cats.setdefault(Path(f).stem, f)
    if not cats:
        dirs = [n[3:] for n in repo.text("ls-tree", "-d", "--name-only", REMOTE_REF, "kr/").splitlines()]
        key = norm(law)
        hints = [n for n in dirs if key in n][:5] or difflib.get_close_matches(key, dirs, n=5, cutoff=0.6)
        raise LookupError_(f"법령 '{law}'을 찾지 못했습니다." + (f" 후보: {', '.join(hints)}" if hints else ""))
    if category:
        if category not in cats:
            raise LookupError_(f"'{law}'에 {category} 파일이 없습니다. 사용 가능: {', '.join(cats)}")
        return category, cats[category]
    if DEFAULT_CATEGORY in cats:
        return DEFAULT_CATEGORY, cats[DEFAULT_CATEGORY]
    if len(cats) == 1:
        return next(iter(cats.items()))
    raise LookupError_(f"--category를 지정하세요. 사용 가능: {', '.join(cats)}")


def doc_filters(args: argparse.Namespace) -> dict[str, str | None]:
    if args.dataset == "admrule":
        return {"kind": args.type, "scope": args.agency}
    sub = getattr(args, "subdivision", None)
    scope = None if not sub else ("_" + sub.lstrip("_") if sub.lstrip("_") in ("본청", "교육청") else sub)
    return {"kind": args.type, "scope": scope, "scope_exact_first": args.jurisdiction}


def resolve_rule_doc(repo: Repo, args: argparse.Namespace) -> Doc:
    if args.name.endswith("본문.md"):
        found = [d for d in repo.index() if d.path == args.name.strip("/")]
        if found:
            return found[0]
        raise LookupError_(f"경로를 찾지 못했습니다: {args.name}")
    pool = filter_docs(repo.index(), **doc_filters(args))
    best = rank_by_name(pool, args.name)
    if not best:
        names = sorted({d.name for d in pool})
        hints = difflib.get_close_matches(args.name, names, n=5, cutoff=0.5)
        raise LookupError_(f"'{args.name}'을 찾지 못했습니다 (필터 적용 후 {len(pool)}건 중)." + (f" 후보: {', '.join(hints)}" if hints else ""))
    if len(best) > 1:
        lines = "\n  ".join(d.path for d in best[:10])
        more = f"\n  ... 외 {len(best) - 10}건" if len(best) > 10 else ""
        raise LookupError_(f"'{args.name}' 후보가 {len(best)}건입니다. 필터(--agency/--jurisdiction/--subdivision/--type)를 더하거나 경로를 그대로 넘기세요:\n  {lines}{more}")
    return best[0]


def select_doc(repo: Repo, path: str, date: str, semantic: str) -> tuple[Selected, str]:
    ds = repo.ds
    cache: dict[str, str] = {}

    def read_fm(c: str) -> dict[str, str]:
        cache[c] = cache.get(c) or repo.show(c, path)
        return parse_frontmatter(cache[c])

    date_field = "시행일자" if semantic == "시행일자" else ds.promul_field
    versions = [v for v in repo.versions(path) if promulgated_by(v, date)]
    repo.prefetch(versions)
    v, fm, pending, warnings = select_version(versions, read_fm, date, date_field, ds.promul_field,
                                              find_successor=lambda v: repo.successor(v, path))
    sel = Selected(dataset=ds.key, title=fm.get(ds.title_field, path), path=path, commit=v.commit[:10],
                   promulgated=fm.get(ds.promul_field, ""), effective=fm.get("시행일자", ""),
                   source=fm.get("출처", ""), semantic=date_field, target_date=date,
                   github_url=repo.url(path, v.commit[:10]), newer_unenforced=pending, warnings=warnings)
    return sel, cache[v.commit]


def same_name_paths(repo: Repo, path: str) -> list[str]:
    """`path` and its siblings for other laws of the same name: 법률.md, 법률(법률).md (each has its own 법령ID)."""
    folder, stem = path.rsplit("/", 1)[0], Path(path).stem
    names = repo.text("ls-tree", "--name-only", REMOTE_REF, f"{folder}/").splitlines()
    return [path] + sorted(n for n in names if n != path and n.endswith(".md") and Path(n).stem.startswith(f"{stem}("))


def select_law(repo: Repo, path: str, date: str, semantic: str) -> tuple[Selected, str]:
    """select_doc over every law of the same name: the one that changed last by `date` wins, the others are named.

    "Last" follows `semantic`: by 시행일자 or by 공포일자.
    """
    def changed(sel: Selected) -> str:
        return (sel.effective if semantic == "시행일자" else "") or sel.promulgated

    found: list[tuple[Selected, str]] = []
    errors: list[LookupError_] = []
    paths = same_name_paths(repo, path)
    for candidate in paths:
        try:
            found.append(select_doc(repo, candidate, date, semantic))
        except LookupError_ as exc:
            errors.append(exc)
    if not found:
        raise max((e for e in errors if isinstance(e, RepealedError)), key=lambda e: e.since, default=errors[0])
    sel, text = max(found, key=lambda f: (changed(f[0]), f[0].promulgated, f[0].path != path))
    others = [p for p in paths if p != sel.path]
    if others:
        sel.warnings.append(f"이름이 같은 다른 법령 파일이 있음 (옛 법률이거나 소관 부처가 다름): {', '.join(others)}. "
                            f"그 법령을 찾는 경우 예: --category '{Path(others[0]).name}'")
    return sel, text


def apply_article(sel: Selected, text: str, article: str | None) -> str:
    if not article:
        return text
    jo, sub = parse_article_query(article)
    body = extract_article(text, jo, sub)
    if body is None:
        raise LookupError_(f"{sel.title}에 {article}가 없습니다 (기준 버전 {sel.promulgated}).")
    return body


# ---------- commands ----------

def cmd_law(args: argparse.Namespace, repo: Repo) -> dict[str, object]:
    exact = (args.category or "").endswith(".md")  # "법률.md" names one file; "법률" compares laws of the same name
    cat, path = resolve_law_path(repo, args.law, (args.category or "").removesuffix(".md") or None)
    if args.cmd == "history":
        if not exact and len(same_name_paths(repo, path)) > 1:
            try:
                path = select_law(repo, path, dt.datetime.now(KST).date().isoformat(), "시행일자")[0].path
            except LookupError_:
                pass  # every law of this name is repealed or renamed: show the file asked for
            cat = Path(path).stem
        return {"kind": "history", "title": f"{args.law} / {cat}", "path": path,
                "versions": history_rows(repo, path, args.limit)}
    sel, text = (select_doc if exact else select_law)(repo, path, args.date, args.semantic)
    sel.title = f"{sel.title} / {Path(sel.path).stem}"
    article = args.article_no if args.cmd == "article" else None
    return {"kind": "doc", "meta": asdict(sel), "text": apply_article(sel, text, article)}


def history_rows(repo: Repo, path: str, limit: int) -> list[dict[str, object]]:
    rows = []
    for v in repo.versions(path)[:limit]:
        fm = {} if v.deleted else parse_frontmatter(repo.show(v.commit, path))
        new = repo.successor(v, path) if v.deleted else None
        rows.append({"commit": v.commit[:10], "deleted": v.deleted, "repeal": v.repeal, "successor": asdict(new) if new else None,
                     repo.ds.promul_field: fm.get(repo.ds.promul_field, v.commit_date), "시행일자": fm.get("시행일자", "")})
    return rows


def cmd_rule(args: argparse.Namespace, repo: Repo) -> dict[str, object]:
    if args.action == "list":
        pool = filter_docs(repo.index(), **doc_filters(args))
        if args.name:
            key = norm(args.name)
            pool = [d for d in pool if key in norm(d.name)]
        return list_result(repo, pool, args)
    doc = resolve_rule_doc(repo, args)
    if args.action == "history":
        return {"kind": "history", "title": f"{doc.name} ({doc.scope}/{doc.kind})", "path": doc.path,
                "versions": history_rows(repo, doc.path, args.limit)}
    sel, text = select_doc(repo, doc.path, args.date, args.semantic)
    return {"kind": "doc", "meta": asdict(sel), "text": apply_article(sel, text, args.article)}


def cmd_prec(args: argparse.Namespace, repo: Repo) -> dict[str, object]:
    if args.action == "list":
        pool = filter_docs(repo.index(), kind=args.type, scope=args.level, court=args.court,
                           date_from=args.date_from, date_to=args.date_to)
        pool.sort(key=lambda d: d.date, reverse=True)
        return list_result(repo, pool, args)
    if args.case_no.endswith(".md"):
        found = [d for d in repo.index() if d.path == args.case_no.strip("/")]
    else:
        found = [d for d in repo.index() if match_case_no(d, args.case_no)]
        found = filter_docs(found, court=args.court)
    if not found:
        raise LookupError_(f"사건번호 '{args.case_no}' 판례를 찾지 못했습니다 (파일명 기준 검색).")
    if len(found) > 1:
        lines = "\n  ".join(d.path for d in found[:10])
        raise LookupError_(f"'{args.case_no}' 후보가 {len(found)}건입니다. --court를 지정하거나 경로를 넘기세요:\n  {lines}")
    doc = found[0]
    text = repo.read_blobs([doc.oid])[doc.oid]
    fm = parse_frontmatter(text)
    body = text
    if args.section:
        body = extract_section(text, args.section)
        if body is None:
            raise LookupError_(f"'{args.section}' 섹션이 없습니다. 판시사항/판결요지/참조조문/참조판례/판례내용 중 선택하세요.")
    meta = {"dataset": "prec", "title": fm.get("사건명", doc.name), "case_no": fm.get("사건번호", doc.case_no),
            "court": fm.get("법원명", doc.court), "decided": fm.get("선고일자", doc.date), "type": doc.kind,
            "path": doc.path, "source": fm.get("출처", ""), "github_url": repo.url(doc.path)}
    return {"kind": "prec", "meta": meta, "text": body}


def list_result(repo: Repo, pool: list[Doc], args: argparse.Namespace) -> dict[str, object]:
    """Optionally grep bodies (current version only), then fetch titles for the shown rows."""
    notes: list[str] = []
    total = len(pool)
    if args.grep:
        scan = pool[: args.max_scan]
        if total > len(scan):
            notes.append(f"부분 검색: 조건에 맞는 {total}건 중 앞 {len(scan)}건만 본문 검색함 (--max-scan으로 조정, 필터로 범위 축소 권장).")
        texts = repo.read_blobs([d.oid for d in scan])
        pool = [d for d in scan if args.grep in texts[d.oid]]
        notes.append(f"본문 검색 '{args.grep}': {len(scan)}건 검색 → {len(pool)}건 일치 (현행 파일 기준).")
    shown = pool[: args.limit]
    texts = repo.read_blobs([d.oid for d in shown]) if shown else {}
    rows = []
    for d in shown:
        fm = parse_frontmatter(texts[d.oid])
        row = {"path": d.path, "title": fm.get(repo.ds.title_field, d.name), "kind": d.kind, "scope": d.scope}
        if repo.ds.key == "prec":
            row.update({"court": d.court, "date": d.date, "case_no": fm.get("사건번호", d.case_no)})
        else:
            row.update({"promulgated": fm.get(repo.ds.promul_field, ""), "effective": fm.get("시행일자", "")})
        rows.append(row)
    if len(pool) > len(shown):
        notes.append(f"{len(pool)}건 중 {len(shown)}건 표시 (--limit으로 조정).")
    return {"kind": "list", "dataset": repo.ds.key, "matched": len(pool), "rows": rows, "notes": notes}


# ---------- rendering ----------

def effect_label(row: dict[str, object]) -> str:
    if row["deleted"]:
        return deletion_label(row)
    return f"{row['시행일자']} 폐지" if row["repeal"] else str(row["시행일자"])


def deletion_label(row: dict[str, object]) -> str:
    new = row.get("successor")
    if not isinstance(new, dict):
        return "(파일 삭제: 후속 법령 확인 안 됨)"
    return f"{new['effective']}부터 「{new['title']}」(으)로 변경"


def render_text(result: dict[str, object]) -> str:
    kind = result["kind"]
    if kind == "history":
        promul = next((k for k in ("공포일자", "발령일자") if result["versions"] and k in result["versions"][0]), "공포일자")  # type: ignore[index]
        lines = [f"{result['title']} ({result['path']})", f"commit      {promul}    시행일자"]
        lines += [f"{r['commit']}  {r.get(promul, ''):<10}  {effect_label(r)}"
                  for r in result["versions"]]  # type: ignore[union-attr]
        return "\n".join(lines)
    if kind == "list":
        lines = [f"[{result['dataset']}] {result['matched']}건 일치"]
        for r in result["rows"]:  # type: ignore[union-attr]
            if result["dataset"] == "prec":
                lines.append(f"- {r['date']} {r['court']} {r['case_no']} | {r['title']}\n    {r['path']}")
            else:
                lines.append(f"- {r['title']} [{r['scope']}/{r['kind']}] 공포/발령 {r['promulgated']} · 시행 {r['effective']}\n    {r['path']}")
        lines += [f"주의: {n}" for n in result["notes"]]  # type: ignore[union-attr]
        return "\n".join(lines)
    m = result["meta"]  # type: ignore[index]
    if kind == "prec":
        head = [f"[판례] {m['court']} {m['decided']} 선고 {m['case_no']} ({m['type']})", f"사건명: {m['title']}",
                f"출처: {m['source']}", f"데이터: {m['github_url']}"]
        return "\n".join(head) + "\n\n" + str(result["text"])
    head = [f"[{m['title']}] 기준일 {m['target_date']} ({m['semantic']} 기준)",
            f"선택 버전: 공포/발령 {m['promulgated']} · 시행 {m['effective']} · commit {m['commit']}",
            f"출처: {m['source']}", f"데이터: {m['github_url']}"]
    for p in m["newer_unenforced"]:
        dates = " / ".join(f"{k} {v}" for k, v in p.items() if k != "commit")
        head.append(f"주의: 기준일 당시 공포(발령)됐으나 아직 시행 전인 개정 있음 (일부 조문은 먼저 시행됐을 수 있음) → {dates}")
    head += [f"주의: {w}" for w in m["warnings"]]
    head.append(FILE_LEVEL_NOTE)
    return "\n".join(head) + "\n\n" + str(result["text"])


# ---------- CLI ----------

def add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--json", action="store_true")
    p.add_argument("--refresh", action="store_true", help="원격 fetch 강제")


def add_dated(p: argparse.ArgumentParser, today: str) -> None:
    p.add_argument("--date", default=today, help="기준일 YYYY-MM-DD (기본: 오늘, KST)")
    p.add_argument("--semantic", choices=("시행일자", "공포일자"), default="시행일자",
                   help="공포일자 = 공포(행정규칙은 발령)일 기준")


def add_list_opts(p: argparse.ArgumentParser) -> None:
    p.add_argument("--grep", help="본문 키워드(현행 파일 기준, 문자열 포함 검색)")
    p.add_argument("--max-scan", type=int, default=DEFAULT_MAX_SCAN, help="--grep 시 내려받을 최대 문서 수")
    p.add_argument("--limit", type=int, default=DEFAULT_LIMIT)


def build_parser(today: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("article", "get", "history"):  # laws (kept for backward compatibility)
        p = sub.add_parser(name, help=f"법령 {name}")
        p.add_argument("law", help="법령명 (띄어쓰기 무관), 예: 산업안전보건법")
        if name == "article":
            p.add_argument("article_no", help="예: 제38조, 38, 제4조의2")
        p.add_argument("--category", help="법률 / 시행령 / 시행규칙 / 고용노동부령 등. 이름이 같은 법령이 여럿이면 기준일에 맞는 것을 고르며, "
                       "법률.md처럼 확장자까지 쓰면 그 파일만 조회")
        if name == "history":
            p.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
        else:
            add_dated(p, today)
        add_common(p)

    prec = sub.add_parser("prec", help="판례").add_subparsers(dest="action", required=True)
    p = prec.add_parser("get", help="사건번호로 판례 조회")
    p.add_argument("case_no", help="예: 2021므15145 (또는 저장소 경로)")
    p.add_argument("--court", help="법원명 일부, 예: 대법원")
    p.add_argument("--section", help="판시사항/판결요지/참조조문/참조판례/판례내용 중 하나만 출력")
    add_common(p)
    p = prec.add_parser("list", help="조건으로 판례 목록 (선고일 최신순)")
    p.add_argument("--type", help="민사/형사/일반행정/세무/가사/특허/선거·특별/기타")
    p.add_argument("--level", help="대법원 또는 하급심")
    p.add_argument("--court", help="법원명 일부, 예: 서울고등법원")
    p.add_argument("--from", dest="date_from", help="선고일 시작 YYYY-MM-DD")
    p.add_argument("--to", dest="date_to", help="선고일 끝 YYYY-MM-DD")
    add_list_opts(p)
    add_common(p)

    for ds_key, label in (("admrule", "행정규칙"), ("ordinance", "자치법규")):
        group = sub.add_parser(ds_key, help=label).add_subparsers(dest="action", required=True)
        for action in ("get", "history", "list"):
            p = group.add_parser(action)
            if action == "list":
                p.add_argument("--name", help="이름 일부")
            else:
                p.add_argument("name", help=f"{label}명 (일부 가능, 또는 .../본문.md 경로)")
            if ds_key == "admrule":
                p.add_argument("--agency", help="기관경로 일부, 예: 고용노동부")
                p.add_argument("--type", help="고시/훈령/예규/공고 등")
            else:
                p.add_argument("--jurisdiction", help="광역 지자체 정확명, 예: 서울특별시")
                p.add_argument("--subdivision", help="본청/교육청/시군구명, 예: 수원시")
                p.add_argument("--type", help="조례/규칙/훈령/예규/고시/의회규칙")
            if action == "get":
                p.add_argument("--article", help="조문만 출력, 예: 제5조")
                add_dated(p, today)
            elif action == "history":
                p.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
            else:
                add_list_opts(p)
            add_common(p)
    return ap


def main(argv: list[str] | None = None) -> int:
    today = dt.datetime.now(KST).date().isoformat()
    args = build_parser(today).parse_args(argv)
    args.dataset = args.cmd if args.cmd in DATASETS else "law"
    try:
        for value in (getattr(args, "date", None), getattr(args, "date_from", None), getattr(args, "date_to", None)):
            if value:
                dt.date.fromisoformat(value)
        repo = Repo(DATASETS[args.dataset])
        repo.ensure(args.refresh)
        handler = {"law": cmd_law, "prec": cmd_prec}.get(args.dataset, cmd_rule)
        result = handler(args, repo)
    except (LookupError_, ValueError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
