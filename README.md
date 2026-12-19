# 동영상 다운로더 (PC용 · Windows)

동영상 주소(URL)를 붙여넣고 **다운로드 시작** 버튼만 누르면, 저장 폴더로 내려받아 주는 Windows용 프로그램입니다.
다운로드 엔진은 [yt-dlp](https://github.com/yt-dlp/yt-dlp) 를 쓰고, 화면(GUI)은 파이썬 기본 라이브러리인 `tkinter` 로 만들어 추가 GUI 패키지가 필요 없습니다.

> ⚠️ **꼭 지켜 주세요** — 본인이 권리가 있거나 다운로드가 허용된 콘텐츠에만 사용하세요. 저작권법과 각 사이트의 이용 약관을 지키는 책임은 사용자에게 있습니다.

---

## 1. 이 프로그램으로 할 수 있는 것

- 동영상 주소(URL) 입력 — **붙여넣기** 버튼 지원
- 저장 폴더 선택 — 기본값은 내 PC의 **다운로드** 폴더
- 다운로드 형식 4가지
  1. 최고 화질 (MP4)
  2. 1080p 이하 (MP4)
  3. 720p 이하 (MP4)
  4. 오디오만 추출 (MP3)
- 진행률 바 + 퍼센트 + 속도 + 남은 시간 + 실행 로그를 실시간 표시
- 다운로드 중에도 화면이 멈추지 않음 (백그라운드 스레드), **취소** 버튼 지원
- `ffmpeg.exe` 자동 감지 (프로그램과 같은 폴더 또는 시스템 PATH)
- `ffmpeg` 가 없어도 기본 다운로드 가능 (영상+음성이 합쳐진 단일 파일로 저장)

## 2. 폴더 구성

```
video-downloader-pc/
├─ app.py                              프로그램 본체 (tkinter GUI + yt-dlp)
├─ requirements.txt                    필요한 파이썬 패키지 (yt-dlp, pyinstaller)
├─ run.bat                             파이썬으로 바로 실행해 보기 (패키지 자동 설치)
├─ build_exe.bat                       내 PC에서 dist\VideoDownloader.exe 빌드
├─ README.md                           이 문서
└─ .github/
   └─ workflows/
      └─ build-exe.yml                 GitHub Actions 자동 빌드 워크플로우
```

---

## 3. 방법 1 — 파이썬 없이 GitHub Actions로 `.exe` 받기 (가장 쉬움)

내 PC에 파이썬을 설치하지 않아도, GitHub가 대신 빌드해서 `.exe` 파일을 올려 줍니다.
GitHub 계정만 있으면 됩니다. (무료 공개 저장소는 Actions 사용 시간 제한이 사실상 없습니다.)

### 3-1. 새 저장소 만들기

1. <https://github.com> 에 로그인합니다. (계정이 없으면 먼저 가입)
2. 오른쪽 위 **+** → **New repository** 를 누릅니다.
3. 설정
   - **Repository name**: 예) `video-downloader-pc`
   - **Public** 선택 (Private 도 되지만 무료 계정은 Actions 사용 시간에 월 한도가 있습니다)
   - 나머지는 그대로 두고 **Create repository** 클릭

### 3-2. 파일 올리기

1. 새 저장소 화면에서 **uploading an existing file** 링크(또는 **Add file → Upload files**)를 누릅니다.
2. 이 `video-downloader-pc` 폴더를 연 다음, **폴더 안의 모든 파일과 폴더를 선택**해서 업로드 영역에 끌어다 놓습니다.
   - `app.py`, `requirements.txt`, `run.bat`, `build_exe.bat`, `README.md`, `.gitignore`, **`.github` 폴더** 를 모두 올려야 합니다.
   - ⚠️ **`.github` 폴더가 안 보인다면**: 파일 탐색기 → 보기 → 표시 → **숨긴 항목** 을 체크하세요. (이름이 점(.)으로 시작하는 폴더라서 기본 숨김이 켜져 있으면 안 보입니다.) `.github` 폴더가 빠지면 자동 빌드가 실행되지 않습니다.
3. 아래 **Commit changes** 버튼을 누릅니다. (메시지는 아무거나, 예: `first commit`)

> **명령줄(git)을 쓸 줄 안다면** 아래처럼 한 번에 올려도 됩니다.
>
> ```bash
> cd video-downloader-pc
> git init
> git add .
> git commit -m "first commit"
> git branch -M main
> git remote add origin https://github.com/<내 GitHub 아이디>/video-downloader-pc.git
> git push -u origin main
> ```

### 3-3. 자동 빌드 확인 (3~5분)

1. 저장소 상단 **Actions** 탭을 누릅니다.
2. 왼쪽 목록에서 **Build VideoDownloader.exe** 를 누릅니다.
3. 가장 위 실행 항목의 아이콘이 초록색 체크(✔)가 되면 빌드 성공입니다.
   - 노란 점(●)은 빌드 중, 빨간 X 는 실패입니다. 실패했다면 실행 항목을 눌러 로그를 확인하세요.
   - 실행 항목이 하나도 없다면 `.github/workflows/build-exe.yml` 파일이 제대로 올라갔는지 확인하세요.

### 3-4. `.exe` 파일 받기 — 두 가지 방법

| 방법 | 어디서 받나 | 특징 |
|---|---|---|
| **Releases (권장)** | 저장소 오른쪽 **Releases** → **최신 빌드 (자동)** → Assets 의 `VideoDownloader.exe` 클릭 | 로그인 없이 바로 다운로드. `main` 브랜치에 푸시할 때마다 최신 빌드로 자동 갱신됩니다. |
| **Artifacts** | **Actions** 탭 → 맨 위 성공한 실행 클릭 → 페이지 맨 아래 **Artifacts** → `VideoDownloader-windows-x64` 클릭 | zip 파일로 받아 압축을 풀어야 합니다. GitHub 로그인이 필요하고, 90일 뒤 자동 삭제됩니다. |

- **정식 버전(태그) 릴리스**를 만들고 싶다면: `git tag v1.0.0` → `git push origin v1.0.0` (또는 GitHub Releases 페이지에서 **Draft a new release** → 새 태그 `v1.0.0` 선택 → Publish). 그러면 Releases에 `v1.0.0` 이 정식 버전으로 올라오고 `VideoDownloader.exe` 가 첨부됩니다.

### 3-5. 받은 파일 실행하기

1. 다운로드한 `VideoDownloader.exe` 를 원하는 폴더에 둡니다. (예: 바탕화면에 새 폴더 `동영상다운로더`)
2. 더블클릭해서 실행합니다.
3. 처음 실행할 때 Windows가 파란 경고창(**Windows의 PC 보호**)을 띄울 수 있습니다.
   서명되지 않은 개인용 프로그램에서 나오는 안내이므로 **추가 정보 → 실행** 을 누르면 됩니다.
   불안하다면 `build_exe.bat` 으로 직접 빌드해도 됩니다(방법 2).

---

## 4. 방법 2 — 내 PC에서 `build_exe.bat` 로 `.exe` 만들기

### 4-0. 준비: Python 설치 (한 번만)

1. <https://www.python.org/downloads/windows/> 에서 최신 Python 3.x (3.10 이상 권장) 설치 파일을 받습니다.
2. 설치 첫 화면에서 **Add python.exe to PATH** 를 꼭 체크한 뒤 **Install Now** 를 누릅니다.

### 4-1. 빌드하기

1. 이 폴더에서 **`build_exe.bat`** 을 더블클릭합니다.
2. 자동으로 진행됩니다.
   - `[1/3]` 필요한 패키지(yt-dlp, PyInstaller) 설치
   - `[2/3]` PyInstaller로 빌드 (처음에는 1~3분 정도)
   - `[3/3]` 완료 → **`dist\VideoDownloader.exe`** 생성
3. `dist\VideoDownloader.exe` 를 원하는 곳에 복사해서 쓰면 됩니다. (필요한 yt-dlp가 하나의 파일 안에 들어 있습니다.)
4. `ffmpeg.exe` 를 쓸 사람은 `dist` 폴더에 같이 넣어 두면 됩니다. (아래 6번 참고)

### 4-2. 파이썬으로 바로 실행해 보기 (개발·테스트용)

**`run.bat`** 을 더블클릭하면 패키지를 자동 확인·설치한 뒤 `python app.py` 로 프로그램을 바로 실행합니다.
명령 프롬프트에서 직접 하려면:

```bat
python -m pip install -r requirements.txt
python app.py
```

---

## 5. 사용 방법

1. 동영상 사이트에서 재생할 동영상의 **주소를 복사**합니다.
2. 앱의 **동영상 주소** 칸에 붙여넣습니다. (`붙여넣기` 버튼 또는 `Ctrl+V`)
3. **저장 폴더** 를 확인합니다. (기본값: 내 PC의 `다운로드` 폴더, `폴더 선택` 으로 변경, `열기` 로 탐색기 열기)
4. **다운로드 형식** 을 고릅니다.
5. **다운로드 시작** 을 누릅니다.
   - 진행률 바와 퍼센트, 속도, 남은 시간, 상태가 실시간으로 표시됩니다.
   - **실행 로그** 영역에서 자세한 진행 내용을 볼 수 있습니다.
   - 중간에 멈추려면 **취소** 버튼을 누릅니다.
6. 완료 안내창이 뜨면 저장 폴더에서 파일을 확인합니다.
   - 파일 이름은 `영상 제목 [영상ID].mp4` (또는 `.mp3`) 형태입니다.
   - 같은 파일이 이미 있으면 다시 받지 않고 건너뜁니다.

### 형식별 동작

| 선택한 형식 | ffmpeg 가 있을 때 | ffmpeg 가 없을 때 |
|---|---|---|
| 최고 화질 (MP4) | 최고 화질 영상 + 최고 음성을 받아 하나로 합침 → MP4 (MP4 영상 조합을 우선) | 영상+음성이 이미 합쳐진 단일 파일 중 최고 화질 (보통 720p 이하) |
| 1080p 이하 (MP4) | 1080p 이하 최고 화질 영상 + 음성을 합침 → MP4 | 1080p 이하 단일 파일 |
| 720p 이하 (MP4) | 720p 이하 최고 화질 영상 + 음성을 합침 → MP4 | 720p 이하 단일 파일 |
| 오디오만 추출 (MP3) | 최고 음질 오디오를 MP3 (192kbps)로 변환 | 안내창이 뜬 뒤 **원본 오디오(m4a 등)** 그대로 저장 |

- 재생목록 주소를 넣어도 재생목록 전체가 아니라 **그 영상 1개**만 받습니다.
- 한 번에 하나씩 다운로드합니다. 여러 개는 주소를 바꿔 반복하세요.

---

## 6. `ffmpeg.exe` 넣는 법 (고화질 병합 · MP3 변환에 필요)

**ffmpeg가 하는 일**: 유튜브 등 고화질 영상은 영상 스트림과 음성 스트림이 따로 나뉘어 있어서, 이 둘을 하나로 합치거나(고화질 MP4), 오디오를 MP3로 바꿀 때 ffmpeg가 필요합니다.
ffmpeg가 없으면 화질이 제한된 단일 파일(보통 720p 이하)로만 받을 수 있고 MP3 변환도 되지 않습니다.

### 방법 A — `ffmpeg.exe` 를 프로그램과 같은 폴더에 두기 (권장)

1. ffmpeg Windows용 빌드를 받습니다.
   - <https://www.gyan.dev/ffmpeg/builds/> → **`ffmpeg-release-essentials.zip`** 클릭 (약 80~100MB)
   - 또는 <https://github.com/BtbN/FFmpeg-Builds/releases> → `ffmpeg-master-latest-win64-gpl.zip`
2. zip 압축을 풉니다.
3. 압축을 푼 폴더 안의 **`bin` 폴더 → `ffmpeg.exe`** 파일만 복사합니다. (`ffprobe.exe` 는 없어도 됩니다)
4. `ffmpeg.exe` 를 **`VideoDownloader.exe` 와 같은 폴더**에 붙여넣습니다.
   - `run.bat` 으로 실행하는 경우에는 `app.py` 와 같은 폴더(`video-downloader-pc` 폴더)에 넣습니다.
   - `build_exe.bat` 으로 빌드한 경우에는 `dist` 폴더에 넣습니다.
5. 앱을 다시 열면(또는 이미 열려 있다면 다음 다운로드 시작 시 자동으로 다시 확인) 화면의 ffmpeg 상태 줄이
   `ffmpeg: 사용 가능 — 고화질 병합 · MP3 변환 지원 (...)` 으로 바뀝니다.

### 방법 B — 시스템 PATH에 추가하기

- 명령 프롬프트(관리자)에서 `winget install Gyan.FFmpeg` 로 설치하거나,
- 직접 받은 ffmpeg의 `bin` 폴더를 Windows **시스템 환경 변수 → Path** 에 추가합니다.
- 앱은 프로그램 폴더에 `ffmpeg.exe` 가 없으면 PATH에서 자동으로 찾습니다.

> `.exe` 안에 ffmpeg를 함께 넣지 않은 이유: ffmpeg는 용량이 커서(80~100MB) 실행 파일이 너무 무거워지고, 배포·업데이트가 번거로워지기 때문입니다. 필요할 때만 위 방법으로 넣으면 됩니다.

---

## 7. 자주 묻는 질문 (문제 해결)

**Q. 다운로드가 실패해요 / "Sign in to confirm you're not a bot", "Unable to extract" 같은 메시지가 나와요.**
A. 사이트가 바뀌었는데 yt-dlp가 오래된 경우가 가장 많습니다. 최신 버전으로 다시 받으세요.
- GitHub Actions 사용자: 저장소에서 아무 파일이나 고쳐 커밋하거나, **Actions → Build VideoDownloader.exe → Run workflow** 로 다시 빌드한 뒤 새 `.exe` 를 받습니다.
- 내 PC 빌드 사용자: `python -m pip install -U yt-dlp` 후 `build_exe.bat` 다시 실행.

**Q. "Unsupported URL" 이 나와요.**
A. yt-dlp가 지원하지 않는 주소이거나 주소가 잘못되었습니다. 지원 사이트 목록: <https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md>

**Q. 로그인하거나 나이 확인이 필요한 영상은 받을 수 없나요?**
A. 이 프로그램은 브라우저 로그인 정보(쿠키)를 사용하지 않습니다. 로그인 없이 볼 수 있는 공개 영상 위주로 사용해 주세요.

**Q. Windows Defender 또는 SmartScreen이 실행을 막아요.**
A. 개인적으로 만든 서명 없는 실행 파일이라 나오는 경고입니다. **추가 정보 → 실행** 을 선택하거나, 불안하면 `build_exe.bat` 으로 직접 빌드하세요. (소스는 `app.py` 하나로 전부 확인할 수 있습니다.)

**Q. `ffmpeg 없음` 이라고 표시되는데 다운로드는 되나요?**
A. 네. 이때는 영상과 음성이 합쳐진 단일 파일(보통 720p 이하)로 다운로드됩니다. 고화질·MP3가 필요하면 6번의 방법으로 `ffmpeg.exe` 를 넣어 주세요.

**Q. 다운로드 중에 취소하면 어떻게 되나요?**
A. 바로 멈추고 상태가 `취소됨` 으로 바뀝니다. 받다 만 파일(`.part`)이 남을 수 있으며, 같은 주소를 다시 받으면 이어받기를 시도합니다.

**Q. 저장 폴더를 바꾸고 싶어요.**
A. `폴더 선택` 버튼으로 고르거나 저장 폴더 칸에 경로를 직접 입력하면 됩니다. 바꾼 폴더는 프로그램을 다시 열면 기본 다운로드 폴더로 되돌아갑니다.

**Q. GitHub Actions에서 빌드가 실패해요.**
A. Actions 실행 화면에서 실패한 단계의 로그를 확인하세요. 대부분 `.github/workflows/build-exe.yml` 이 빠졌거나(저장소 최상위에 `.github` 폴더가 있어야 함) 저장소 Settings → Actions → General 에서 Actions가 허용되어 있지 않은 경우입니다.

**Q. Private 저장소인데 Actions가 돌지 않아요.**
A. 무료 계정의 Private 저장소는 Actions 사용 시간에 월 한도가 있습니다. 저장소를 Public으로 바꾸거나 방법 2(`build_exe.bat`)로 내 PC에서 빌드하세요.

---

## 8. 개인정보 · 안전

- 이 프로그램은 다운로드 기록이나 주소를 어디로도 보내지 않습니다. 모든 처리는 내 PC에서만 이루어집니다.
- 프로그램이 인터넷에 접속하는 때는 ① 동영상 사이트에서 영상을 받을 때, ② GitHub에서 빌드하거나 최신 `.exe` 를 받을 때뿐입니다.

## 9. 라이선스 · 고지

- 다운로드 엔진 [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense)
- [ffmpeg](https://ffmpeg.org/) 는 별도로 설치하는 프로그램이며 각 빌드의 라이선스(LGPL/GPL)를 따릅니다.
- 이 프로그램(`app.py`, 배치 파일, 워크플로우)은 개인 용도로 자유롭게 수정하고 사용할 수 있습니다.
