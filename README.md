
# IMPERIUM SERVER 웹 v2 | IMPERIUM SERVER Website v2

⚡ **IMPERIUM SERVER v2**는 마인크래프트 유저들을 위한 최신 공식 커뮤니티 및 서버 소개 웹사이트입니다.  
This is the **v2 version** of the official community and server introduction website for Minecraft players.

v2에서는 기존 웹사이트 기능을 모두 포함하면서, **향상된 UI/UX, 반응형 디자인, 관리자 기능 강화, 프로젝트 & 팀원 소개 페이지**를 새롭게 제공합니다.  
Version 2 includes all previous features plus **enhanced UI/UX, responsive design, improved admin functionalities, and new project & crew introduction pages**.

---

## 🚀 프로젝트 개요 | Project Overview

**IMPERIUM SERVER v2**는 Django 기반으로 구축된 최신 서버 웹입니다.  
서버 콘텐츠와 커뮤니티 정보를 효율적으로 관리하고 전달하는 것을 목표로 합니다.  
IMPERIUM SERVER v2 is a Django-powered web project, designed to efficiently manage and deliver server content and community information.

---

## 🔧 주요 기능 | Key Features

- 📢 **서버 소개 및 공지사항 게시**  
  Server introduction and announcements

- 🛠️ **관리자 전용 CRUD 시스템 (공지/프로젝트/팀원)**  
  Admin-only CRUD system for notices, projects, and crew members

- 📱 **완전 반응형 디자인 (모바일/PC 대응)**  
  Fully responsive design for mobile and desktop

- 🔐 **reCAPTCHA v3 기반 스팸 방지 기능 (테스트되지 않음)**  
  Spam protection using Google reCAPTCHA v3 (Not tested)

---

## ⚙️ 기술 스택 | Tech Stack

| 항목 | 내용 |
|------|------|
| 백엔드 / Backend | Django (Python) |
| 프론트엔드 / Frontend | HTML (Django Templates), CSS·JavaScript (빌드·CDN 없음) |
| 서버 / Server | Hypercorn (ASGI) |
| 데이터베이스 / Database | SQLite |
| 배포 / Deployment | Linux 서버 (Self-hosted) |
| 보안 / Security | Google reCAPTCHA v3 |

---

## 📂 프로젝트 구조 | Project Structure

```

wltp_website_v2/
├─ venv/                             # 가상 환경 설정 폴더
├─ about_crew/                       # 크루 소개 앱
├─ about_crewones/                   # 팀원 소개 앱
├─ about_crewones_settings           # (사용 안 함) 옛 팀원의 세팅 테이블을 지우는 마이그레이션만 남아 있음
├─ worklog/                          # 작업 로그·비하인드 앱
├─ dm/                               # 회원 간 메시지 앱
├─ account/                          # 사용자 계정 관리 서비스
├─ notice/                           # 공지사항 앱
├─ projects/                         # 프로젝트 앱
├─ config/                           # Django 프로젝트 설정
├─ main/                             # 메인 앱 (홈, 네비게이션 등)
├─ blog/                             # 블로그 앱
├─ cms/                              # 관리 화면(/manage/), 사이트 문구, 새 페이지
├─ projects/                         # 프로젝트 소개 앱
├─ about_crewones/                   # 팀원 소개 앱
├─ media/                            # 이미지 등 미디어 정적 파일
├─ static/                           # 정적 파일 (CSS, JS)
├─ templates/                        # HTML 템플릿
├─ .gitignore
├─ README.md
├─ secrets.json
├─ start.sh
├─ testmode.sh
└─ manage.py

```

---

## 📫 문의 및 기여 | Contact & Contribution

오류 제보, 제안, 또는 기여는 GitHub 이슈 또는 Pull Request로 환영합니다.  
Bug reports, suggestions, or contributions are welcome via GitHub Issues or Pull Requests.

- GitHub: [https://github.com/wltp0321/wltp_website_v2](https://github.com/wltp0321/wltp_website_v2)

---

## 📌 참고 | Notes

- 이 프로젝트는 **v2 버전** 기준으로 Django 5.2.3 이상에서 개발되었습니다.
- 스타일은 `static/site/site.css` 하나에 모여 있고, 색·간격은 파일 맨 위 토큰에서 바꿉니다.
- 관리자(staff) 권한을 통해 **프로젝트/공지/팀원 CRUD 기능**을 사용할 수 있습니다.


2026-06-21 : 웹훅을 추가하였습니다

---

## 🛠️ 콘텐츠 관리 | Content Management

관리자(staff)로 로그인하면 사용할 수 있습니다. 모든 변경은 다음 화면 요청부터 바로 반영됩니다.

- **수정 모드**: 사이트 오른쪽 아래 버튼을 눌러야 항목의 이동·수정·삭제·추가 버튼이 나오고, 점선 안의 글자를 바로 고칠 수 있습니다. "수정 끝내기"를 누르면 꺼집니다.
- **순서 바꾸기**: 팀원, 프로젝트, 메인 박스, 크루 특징의 점 여섯 개 손잡이를 끕니다. 손잡이에서 방향키를 눌러도 됩니다.
- **메인 박스**: 메인 화면의 "박스 추가". 이동할 곳, 배경색, 호버 색, 번짐 정도를 미리 보면서 정합니다.
- **글쓰기**: 블로그, 작업 로그, 공지가 같은 편집기(`static/site/writer.js`)를 씁니다. 저장할 때 `cms/richtext.py` 가 위험한 HTML을 지웁니다.
- **관리 화면** `/manage/`: 표에서 바로 고치고, 체크박스로 골라 한꺼번에 바꾸거나 지웁니다. 댓글은 글마다 모아 봅니다.
- **상단 메뉴** `/manage/menu/`: 순서, 폴더, 이름, 표시 여부.
- **수정 기록** `/manage/history/`: 1년 동안 보관. 이전 값과 비교하고 칸별로 되돌리거나 삭제한 항목을 되살립니다. 메시지와 비밀번호는 기록하지 않습니다.
- **회원과 권한** `/manage/members/`: 최고 관리자(superuser)가 관리자 비밀번호나 OTP로 한 번 더 확인해야 열립니다. `/admin/` 의 회원 화면도 같은 잠금을 씁니다.

관리 명령:

```bash
python manage.py unused_tables                    # 코드에서 쓰지 않는 DB 테이블 보기
python manage.py unused_tables --delete           # backup/ 에 저장한 뒤 삭제
python manage.py reset_admin_security <아이디>     # 관리자 비밀번호·OTP를 잊었을 때 초기화
```

코드로 확장하는 방법:

- 새 페이지 유형: `templates/cms/pages/` 에 HTML을 만들고 `cms/page_templates.py` 에 한 항목 추가
- 등장 애니메이션: HTML 요소에 `data-anim`(또는 `data-anim="zoom"`, `data-anim="blur"`)만 붙이면 됨. 세부 조정은 `static/site/motion.css`
- 새 모델을 관리 화면에 추가: `cms/registry.py` 의 `GROUPS` 에 `Section` 하나 추가
- CSS/JS를 고친 뒤: `cms/context_processors.py` 의 `ASSET_VERSION` 을 올려 브라우저 캐시 갱신

### 업데이트 적용

```bash
cp db.sqlite3 db.backup.sqlite3        # 1. DB 백업
venv/bin/pip install -r requestment.txt # 2. 새 패키지(segno: OTP용 QR) 설치
venv/bin/python manage.py migrate       # 3. 테이블 추가·정리 (지우는 내용은 backup/ 에 저장)
venv/bin/python manage.py test          # 4. 확인 후 서버 재시작
```
