# 입력·기획·메타데이터 양식

## 1. 레퍼런스 설명 (사용자 입력)

```markdown
- 채널명 / 구독자 수:
- 영상 조회수 / 좋아요 / 댓글 수 / 게시일:
- 곡 장르·분위기:
- 0~2초 화면과 소리:
- 화면 문구 (전부):
- 화면 형식: 고정 루프 / 가사 타이포 / 장면 전환 N회 / 연주
- 마지막 3초:
- 상위 댓글 2~3개 (요지):
```

숫자가 없으면 비워 둔다. 추정치를 채우지 않는다.

## 2. 곡별 기획 JSON

```json
{
  "schema_version": "music-1.0",
  "slug": "short_001",
  "series": "새벽 라디오",
  "song": {
    "title": "곡 제목",
    "file": "songs/song.mp3",
    "rights": { "source": "suno", "plan_at_creation": "pro", "receipt": "yes", "lyrics": "own" }
  },
  "timeline": { "start_sec": 42, "duration_sec": 60 },
  "visual": {
    "preset": "film-scenery",
    "prompt": "35mm film photo, ..., 9:16 vertical, no people faces",
    "image": "images/short_001.png"
  },
  "text": {
    "hook": "새벽 2시, 잠 안 올 때",
    "title_line": "곡 제목 — 아티스트명"
  },
  "uniqueness": ["곡별 상황 이야기", "곡별 새 장면"],
  "metadata": {
    "yt_title": "",
    "description": "",
    "hashtags": [],
    "pinned_comment": "",
    "ai_disclosure": "결정 필요"
  }
}
```

`rights` 중 하나라도 불명확하면 Step 0에서 중단.

## 3. 메타데이터 양식

```markdown
제목: [상황/시간] + [감정] (곡명은 넣지 않거나 뒤에)
설명:
  1줄 — 곡 배경 (제작자 목소리)
  곡: {제목} / 작곡·작사: {이름} / 제작 도구: {공개 여부 결정}
해시태그: 최대 3개
고정 댓글: 곡 배경 1줄 + 질문 1개 ("여러분은 언제 이 노래 들을 것 같나요?")
```
