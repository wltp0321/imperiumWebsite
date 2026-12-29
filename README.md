# IMPERIUM Crew 웹사이트 | IMPERIUM Crew Website

임페리움 크루의 공식 커뮤니티 사이트입니다. 크루 소개, 블로그, 작업 로그, 프로젝트, 공지를 보여 주고, 관리자는 코드를 고치지 않고 사이트에서 바로 내용을 바꿀 수 있습니다.  
Official community site of the IMPERIUM Crew. Admins can edit almost everything directly on the site, without touching code.

- 사이트 | Site: https://wltp.kr
- 이전 버전 | Previous version: [wltp_website_v2](https://github.com/wltp0321/wltp_website_v2)

---

## 주요 기능 | Features

### 방문자·회원 | Visitors and members

- **블로그**: 카테고리, 태그, 검색, 목록·앨범 보기, 댓글·답글, 좋아요
- **작업 로그 / 비하인드**: 작업 과정을 날짜순으로 기록하고 프로젝트와 연결
- **크루 소개, 팀원, 프로젝트, 공지사항**: 모든 공지에 상세 페이지 제공
- **회원**: 이메일 인증 가입, 사이트에서 쓰는 별명과 상태 메시지
- **메시지(DM)**: 회원끼리 대화, 읽음 표시, 차단
- **반응형 화면**: 휴대폰부터 넓은 모니터까지 지원. 움직임은 사이트 아래쪽에서 끌 수 있음

### 관리자 | Admins

- **수정 모드**: 사이트 화면에서 글자를 눌러 고치고, 항목을 끌어서 순서 변경
- **메인 박스**: 색, 호버 색, 번짐 정도, 연결할 곳을 미리 보면서 설정
- **글 편집기**: 보이는 그대로 쓰는 편집기. 사진, 유튜브 동영상, 표, 인용구, 임시 저장
- **관리 화면** `/manage/`: 표에서 바로 수정, 체크박스로 일괄 변경·삭제, 새 페이지 만들기
- **상단 메뉴**: 순서와 폴더 설정
- **수정 기록**: 변경 내용을 1년 동안 보관하고 이전 값으로 되돌리기
- **회원·권한 잠금**: 별도의 관리자 비밀번호나 OTP로 한 번 더 확인

---

## 기술 스택 | Tech Stack

| 항목 | 내용 |
|------|------|
| 백엔드 / Backend | Python 3.12 이상, Django 6.0 |
| 프론트엔드 / Frontend | Django 템플릿, CSS·JavaScript (프레임워크와 빌드 과정 없음) |
| 서버 / Server | Hypercorn (ASGI), WhiteNoise |
| 데이터베이스 / Database | SQLite |
| 메일 / Email | Resend (SMTP) |

회원가입 화면에서 Google reCAPTCHA v3 토큰을 받지만, 서버에서 검증하는 기능은 아직 없습니다.

---

## 설치 | Getting Started

```bash
git clone https://github.com/wltp0321/imperiumWebsite.git
cd imperiumWebsite
python3 -m venv venv
venv/bin/pip install -r requestment.txt
```

프로젝트 폴더에 `secrets.json` 을 만듭니다. 이 파일은 저장소에 올리지 않습니다.

```json
{
  "SECRET_KEY": "아래 명령으로 만든 값",
  "CAPTCHA_PUBLIC_KEY": "reCAPTCHA 사이트 키",
  "CAPTCHA_PRIVATE_KEY": "reCAPTCHA 비밀 키",
  "SMTP_KEY": "Resend API 키"
}
```

```bash
# SECRET_KEY 만들기
venv/bin/python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"

# DB와 최고 관리자 계정 만들기
venv/bin/python manage.py migrate
venv/bin/python manage.py createsuperuser

# 접속할 주소 등록 (없으면 로그인 화면이 열리지 않음)
venv/bin/python manage.py shell -c "from django.contrib.sites.models import Site; Site.objects.get_or_create(domain='127.0.0.1:18080', defaults={'name': 'IMPERIUM Crew'})"

# 실행
venv/bin/python manage.py runserver 127.0.0.1:18080
```

- 다른 주소로 접속한다면 `domain` 을 그 주소로 바꿔 등록합니다. 예: `wltp.kr`
- 가입 인증 메일의 링크 주소는 `config/settings.py` 의 `SITE_URL` 입니다.
- 회원 관리를 쓰려면 로그인한 뒤 `/manage/security/` 에서 관리자 비밀번호나 OTP를 먼저 만듭니다.

### 서버에서 실행 | Production

`start.sh` 가 Hypercorn을 `127.0.0.1:8000` 에 띄웁니다. 파일 안의 경로를 실제 설치 폴더에 맞게 고쳐서 사용하세요.

---

## 업데이트 | Updating

```bash
cp db.sqlite3 db.backup.sqlite3           # 1. DB 백업
git pull                                  # 2. 새 코드 받기
venv/bin/pip install -r requestment.txt   # 3. 패키지 설치
venv/bin/python manage.py migrate         # 4. DB 구조 변경
venv/bin/python manage.py test            # 5. 확인 후 서버 재시작
```

`wltp_website_v2` 에서 옮겨 온다면 기존 `db.sqlite3`, `media/`, `secrets.json` 을 새 폴더에 복사한 뒤 3번부터 실행합니다. 더 쓰지 않는 표(플레이어, 팀원의 세팅 등)는 `migrate` 할 때 삭제되며, 들어 있던 내용은 먼저 `backup/` 에 저장됩니다.

---

## 관리 방법 | Content Management

관리자(staff)로 로그인하면 사용할 수 있고, 변경한 내용은 사이트에 바로 반영됩니다.

- **수정 모드**: 사이트 오른쪽 아래 버튼을 눌러야 항목의 이동·수정·삭제·추가 버튼이 나옵니다. "수정 끝내기"를 누르면 꺼집니다.
- **순서 바꾸기**: 점 여섯 개 손잡이를 끕니다. 손잡이에서 방향키를 눌러도 됩니다.
- **댓글**: `/manage/comment/` 에서 블로그 글마다 모아 봅니다.
- **상단 메뉴**: `/manage/menu/` 에서 순서, 폴더, 이름, 표시 여부를 바꿉니다.
- **수정 기록**: `/manage/history/` 에서 이전 값과 비교해 칸별로 되돌리거나 삭제한 항목을 되살립니다. 메시지와 비밀번호는 기록하지 않습니다.
- **회원과 권한**: `/manage/members/` 는 최고 관리자(superuser)만 열 수 있습니다. `/admin/` 의 회원 화면도 같은 잠금을 씁니다.

```bash
venv/bin/python manage.py unused_tables                  # 코드에서 쓰지 않는 DB 표 보기
venv/bin/python manage.py unused_tables --delete         # backup/ 에 저장한 뒤 삭제
venv/bin/python manage.py reset_admin_security <아이디>   # 관리자 비밀번호·OTP를 잊었을 때 초기화
```

---

## 프로젝트 구조 | Project Structure

```
imperiumWebsite/
├─ config/                   # Django 설정, 전체 주소
├─ main/                     # 메인 화면
├─ about_crew/               # 크루 소개
├─ about_crewones/           # 팀원
├─ worklog/                  # 작업 로그·비하인드
├─ blog/                     # 블로그, 댓글
├─ projects/                 # 프로젝트
├─ notice/                   # 공지사항
├─ account/                  # 회원가입, 로그인, 별명·상태 메시지
├─ dm/                       # 회원 간 메시지
├─ cms/                      # 관리 화면, 새 페이지, 메인 박스, 메뉴, 수정 기록, 회원 잠금
├─ about_crewones_settings/  # 옛 '팀원의 세팅' 표를 지우는 마이그레이션만 남아 있음
├─ templates/                # HTML
├─ static/                   # CSS, JavaScript, 이미지
├─ requestment.txt           # 설치할 패키지
├─ start.sh                  # 서버 실행
├─ testmode.sh               # 테스트 실행
└─ manage.py
```

`secrets.json`, `db.sqlite3`, `media/`(업로드한 파일), `backup/` 은 서버에만 두고 저장소에는 올리지 않습니다.

---

## 코드로 확장하기 | Extending

- **새 페이지 유형**: `templates/cms/pages/` 에 HTML을 만들고 `cms/page_templates.py` 에 한 항목을 추가합니다.
- **관리 화면에 데이터 추가**: `cms/registry.py` 의 `GROUPS` 에 `Section` 을 하나 추가합니다. 수정 기록도 남기려면 `cms/history.py` 의 `TRACKED` 에 추가합니다.
- **디자인**: 색과 간격은 `static/site/site.css` 맨 위에서 바꿉니다.
- **등장 애니메이션**: HTML 요소에 `data-anim`, `data-anim="zoom"`, `data-anim="blur"` 중 하나를 붙입니다. 세부 조정은 `static/site/motion.css` 에서 합니다.
- **CSS·JavaScript를 고친 뒤**: `cms/context_processors.py` 의 `ASSET_VERSION` 을 올려야 방문자에게 새 파일이 보입니다.

---

## 문의 | Contact

오류 제보와 제안은 [GitHub 이슈](https://github.com/wltp0321/imperiumWebsite/issues)로 남겨 주세요.  
Bug reports and suggestions are welcome via [GitHub Issues](https://github.com/wltp0321/imperiumWebsite/issues).
