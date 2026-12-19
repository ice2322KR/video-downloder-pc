#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
동영상 다운로더 (PC용)

- 동영상 주소(URL)를 입력하면 yt-dlp 로 내려받는 Windows용 GUI 프로그램입니다.
- 화면(GUI)은 파이썬 표준 라이브러리인 tkinter 만 사용합니다. (추가 GUI 패키지 불필요)
- 고화질 영상+음성 병합, MP3 변환에는 ffmpeg 가 필요합니다.
  ffmpeg.exe 가 [이 프로그램과 같은 폴더] 또는 [시스템 PATH] 에 있으면 자동으로 찾아 씁니다.
- ffmpeg 가 없어도 단일 파일(영상+음성이 합쳐진 스트림)로 다운로드는 가능합니다.
"""

from __future__ import annotations

import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, ttk

APP_TITLE = "동영상 다운로더"
APP_VERSION = "1.0.0"

# (내부 키, 화면에 보여 줄 이름)
FORMAT_OPTIONS = [
    ("best", "최고 화질 (MP4)"),
    ("1080", "1080p 이하 (MP4)"),
    ("720", "720p 이하 (MP4)"),
    ("audio", "오디오만 추출 (MP3)"),
]

# yt-dlp 후처리(post-processor) 이름을 알아보기 쉬운 말로 바꿔 표시
POSTPROCESSOR_NAMES = {
    "FFmpegExtractAudio": "MP3 변환",
    "FFmpegMerger": "영상·음성 합치기",
    "FFmpegVideoRemuxer": "MP4 형식 정리",
    "FFmpegVideoConvertor": "형식 변환",
    "MoveFiles": "파일 저장",
    "FFmpegMetadata": "정보 입력",
    "ModifyChapters": "챕터 정리",
}


# ---------------------------------------------------------------------------
# 경로 / ffmpeg 관련 도우미
# ---------------------------------------------------------------------------

def app_dir() -> str:
    """프로그램(.exe 또는 app.py)이 들어 있는 폴더."""
    if getattr(sys, "frozen", False):  # PyInstaller 로 만든 .exe 로 실행 중
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def find_ffmpeg() -> str | None:
    """ffmpeg 실행 파일을 찾는다. 없으면 None.

    찾는 순서:
      1) 프로그램과 같은 폴더의 ffmpeg.exe
      2) (PyInstaller onefile 임시 폴더 _MEIPASS 안에 함께 묶인 경우)
      3) 시스템 PATH
    """
    names = ["ffmpeg.exe"] if sys.platform == "win32" else ["ffmpeg"]
    search_dirs = [app_dir()]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        search_dirs.append(meipass)

    for folder in search_dirs:
        for name in names:
            candidate = os.path.join(folder, name)
            if os.path.isfile(candidate):
                return candidate

    found = shutil.which("ffmpeg")
    return found or None


def verify_ffmpeg(path: str) -> bool:
    """찾은 ffmpeg 가 실제로 실행되는지 확인한다."""
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        result = subprocess.run(
            [path, "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=8,
            creationflags=flags,
        )
        return result.returncode == 0
    except Exception:
        return False


def default_downloads_dir() -> str:
    """기본 저장 폴더: 사용자의 '다운로드' 폴더."""
    if sys.platform == "win32":
        # 윈도우에서 사용자가 다운로드 폴더 위치를 바꿨을 수 있으므로
        # 알려진 폴더(FOLDERID_Downloads)를 먼저 물어본다.
        try:
            import ctypes
            from ctypes import wintypes

            class _GUID(ctypes.Structure):
                _fields_ = [
                    ("Data1", wintypes.DWORD),
                    ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8),
                ]

            # FOLDERID_Downloads = {374DE290-123F-4565-9164-39C4925E467B}
            guid = _GUID(
                0x374DE290,
                0x123F,
                0x4565,
                (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B),
            )
            sh_get_known_folder_path = ctypes.windll.shell32.SHGetKnownFolderPath
            sh_get_known_folder_path.argtypes = [
                ctypes.POINTER(_GUID),
                wintypes.DWORD,
                wintypes.HANDLE,
                ctypes.POINTER(ctypes.c_wchar_p),
            ]
            sh_get_known_folder_path.restype = ctypes.c_long

            ptr = ctypes.c_wchar_p()
            hr = sh_get_known_folder_path(ctypes.byref(guid), 0, None, ctypes.byref(ptr))
            if hr == 0 and ptr.value:
                path = ptr.value
                try:
                    ctypes.windll.ole32.CoTaskMemFree(ctypes.cast(ptr, ctypes.c_void_p))
                except Exception:
                    pass
                if os.path.isdir(path):
                    return path
        except Exception:
            pass

    path = os.path.join(os.path.expanduser("~"), "Downloads")
    if not os.path.isdir(path):
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            path = os.path.expanduser("~")
    return path


# ---------------------------------------------------------------------------
# 표시용 포맷 도우미
# ---------------------------------------------------------------------------

def format_bytes(num) -> str:
    """바이트 수를 '3.2 MB' 같은 문자열로."""
    if num is None:
        return "-"
    try:
        value = float(num)
    except (TypeError, ValueError):
        return "-"
    if value < 0:
        return "-"
    units = ["B", "KB", "MB", "GB", "TB"]
    idx = 0
    while value >= 1024 and idx < len(units) - 1:
        value /= 1024.0
        idx += 1
    if idx == 0:
        return f"{int(value)} B"
    return f"{value:.1f} {units[idx]}"


def format_eta(seconds) -> str:
    """남은 시간(초)을 '00:12' / '1:02:03' 같은 문자열로."""
    if seconds is None:
        return "-"
    try:
        total = int(seconds)
    except (TypeError, ValueError):
        return "-"
    if total < 0:
        return "-"
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def make_friendly_error(message: str) -> str:
    """yt-dlp 오류 메시지를 초보자도 이해할 수 있는 안내문으로 바꾼다."""
    raw = (message or "").strip()
    clean = re.sub(r"^ERROR:\s*", "", raw, flags=re.IGNORECASE)
    low = clean.lower()

    hints = []
    if "ffmpeg" in low:
        hints.append("ffmpeg 관련 문제입니다. ffmpeg.exe를 프로그램 폴더에 넣거나 PATH에 추가한 뒤 다시 시도해 주세요.")
    if "unsupported url" in low:
        hints.append("yt-dlp가 지원하지 않는 주소입니다. 주소가 정확한지 확인해 주세요.")
    if any(k in low for k in ("http error 403", "http error 404", "http error 410")):
        hints.append("주소가 잘못되었거나 접근이 차단된 콘텐츠입니다. (비공개·지역 제한·삭제 등)")
    if any(k in low for k in (
        "video unavailable", "private video", "not available", "removed",
        "members-only", "join this channel", "this video is unavailable",
    )):
        hints.append("영상이 삭제되었거나 비공개·멤버십 전용 영상일 수 있습니다.")
    if any(k in low for k in (
        "sign in", "log in", "login required", "cookies", "age-restricted",
        "confirm your age", "not a bot", "confirm you’re not a bot",
    )):
        hints.append("로그인·나이 확인·로봇 확인이 필요한 영상입니다. 브라우저에서 정상 재생되는지 확인해 주세요.")
    if any(k in low for k in (
        "timed out", "timeout", "connection", "network", "getaddrinfo",
        "urlopen error", "ssl", "proxy", "temporary failure", "name resolution",
    )):
        hints.append("네트워크 연결을 확인하고 잠시 후 다시 시도해 주세요.")
    if any(k in low for k in ("drm", "protected", "copyright")):
        hints.append("보호된(DRM) 콘텐츠는 다운로드할 수 없습니다.")

    parts = ["다운로드에 실패했습니다."]
    if hints:
        parts.append("\n".join("· " + h for h in dict.fromkeys(hints)))
    if clean:
        parts.append(f"자세한 내용: {clean[:400]}")
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# yt-dlp 옵션 만들기
# ---------------------------------------------------------------------------

def build_ytdlp_options(
    fmt_key: str,
    out_dir: str,
    ffmpeg_path: str | None,
    progress_hook,
    postprocessor_hook,
    logger,
    audio_fallback: bool = False,
) -> dict:
    """선택한 형식과 ffmpeg 유무에 맞는 yt-dlp 옵션(dict)을 만든다.

    fmt_key: 'best' | '1080' | '720' | 'audio'
    audio_fallback: ffmpeg 없이 '오디오만'을 선택했을 때 원본 오디오를 그대로 받는 모드
    """
    # 제목이 아주 길면 윈도우 경로 길이 제한(260자)에 걸릴 수 있어 150바이트로 자른다.
    outtmpl = os.path.join(out_dir, "%(title).150B [%(id)s].%(ext)s")

    opts: dict = {
        "outtmpl": outtmpl,
        "noplaylist": True,          # 재생목록 주소여도 해당 영상 1개만
        "quiet": True,               # 콘솔 출력 대신 logger 로만
        "no_warnings": False,
        "noprogress": True,          # 진행률은 progress_hooks 로만 받는다
        "consoletitle": False,
        "color": "no_color",
        "logger": logger,
        "progress_hooks": [progress_hook],
        "postprocessor_hooks": [postprocessor_hook],
        "retries": 3,
        "fragment_retries": 3,
        "socket_timeout": 30,
        "continuedl": True,          # 받다 만 파일(.part)이 있으면 이어받기 시도
        "ignoreerrors": False,
        "overwrites": False,         # 이미 같은 파일이 있으면 건너뜀
    }

    if ffmpeg_path:
        # ffmpeg 실행 파일(또는 그 폴더)을 직접 알려 준다.
        opts["ffmpeg_location"] = ffmpeg_path

    if fmt_key == "audio":
        # 오디오만 뽑기: 음질 좋은 오디오 스트림 하나를 고른다.
        opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
        if ffmpeg_path and not audio_fallback:
            opts["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }]
        # ffmpeg 가 없으면(또는 fallback) postprocessor 없이 원본 오디오(m4a 등)를 그대로 저장
        return opts

    height = {"best": None, "1080": 1080, "720": 720}.get(fmt_key)

    if ffmpeg_path:
        # 영상 스트림과 음성 스트림을 따로 받아 ffmpeg 로 합친다(고화질).
        # MP4(mp4 영상 + m4a 음성) 조합을 우선하고, 없으면 차선책으로 내려간다.
        if height is None:
            opts["format"] = (
                "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
                "bestvideo+bestaudio/best[ext=mp4]/best"
            )
        else:
            h = height
            opts["format"] = (
                f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/"
                f"bestvideo[height<={h}]+bestaudio/"
                f"best[height<={h}][ext=mp4]/"
                f"best[height<={h}]"
            )
        opts["merge_output_format"] = "mp4"
    else:
        # ffmpeg 없이: 영상+음성이 이미 합쳐진 '단일 파일'만 고른다. (보통 720p 이하)
        if height is None:
            opts["format"] = "best[ext=mp4]/best"
        else:
            opts["format"] = (
                f"best[height<={height}][ext=mp4]/best[height<={height}]"
            )

    return opts


# ---------------------------------------------------------------------------
# yt-dlp 로그를 GUI 로 보내는 어댑터
# ---------------------------------------------------------------------------

class YtdlpLogger:
    """yt-dlp 가 내보내는 로그를 (메시지, 레벨) 형태로 전달한다."""

    def __init__(self, sink, error_sink):
        self._sink = sink              # sink(text, level)  level: info | warn | error
        self._error_sink = error_sink  # error_sink(text)

    def debug(self, msg):
        if not msg:
            return
        text = str(msg)
        if text.startswith("[debug] "):
            return  # 너무 자세한 디버그 로그는 생략
        if text.startswith("ERROR:"):
            self._error_sink(text)
            self._sink(text, "error")
        elif text.startswith("WARNING:"):
            self._sink(text, "warn")
        else:
            self._sink(text, "info")

    def warning(self, msg):
        text = str(msg)
        if text:
            self._sink(text, "warn")

    def error(self, msg):
        text = str(msg)
        if text:
            self._error_sink(text)
            self._sink(text, "error")


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

class VideoDownloaderApp:
    POLL_MS = 80            # 이벤트 큐 확인 주기(밀리초)
    PROGRESS_MIN_INTERVAL = 0.1  # 진행률 갱신 최소 간격(초)
    MAX_LOG_LINES = 2000

    def __init__(self, root: tk.Tk):
        self.root = root

        # 작업 스레드 -> UI 스레드로 보내는 이벤트 큐
        self.events: "queue.Queue[tuple]" = queue.Queue()
        self.worker: threading.Thread | None = None
        self.cancel_event = threading.Event()
        self._last_progress_emit = 0.0
        self._last_error_text = ""

        self.ffmpeg_path: str | None = None
        self._ffmpeg_check_cache: dict[str, bool] = {}
        self._ffmpeg_warned = False

        self._yt_dlp = None
        self._ytdlp_import_error: Exception | None = None
        self._DownloadCancelled: type[BaseException] = Exception

        self._log_line_count = 0
        self._disp = {
            "percent": None,
            "downloaded": 0,
            "total": None,
            "speed": None,
            "eta": None,
            "status": "대기 중",
        }

        self.root.title(f"{APP_TITLE} v{APP_VERSION}")
        self.root.geometry("780x680")
        self.root.minsize(660, 600)

        self._apply_dpi_scaling()
        self._setup_style()
        self._build_ui()
        self._import_ytdlp()
        self._refresh_ffmpeg(announce=True)
        self._set_running(False)
        self._render_progress()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(self.POLL_MS, self._poll_events)

    # ------------------------------------------------------------------
    # 화면 꾸미기
    # ------------------------------------------------------------------

    def _apply_dpi_scaling(self) -> None:
        if sys.platform != "win32":
            return
        try:
            dpi = float(self.root.winfo_fpixels("1i"))
            if dpi > 0:
                self.root.tk.call("tk", "scaling", dpi / 72.0)
        except Exception:
            pass

    def _setup_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            themes = style.theme_names()
            for preferred in ("vista", "aqua", "clam"):
                if preferred in themes:
                    style.theme_use(preferred)
                    break
        except tk.TclError:
            pass

        if sys.platform == "win32":
            for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
                try:
                    tkfont.nametofont(name).configure(family="Malgun Gothic", size=10)
                except tk.TclError:
                    pass

        try:
            style.configure("Title.TLabel", font=("Malgun Gothic", 14, "bold"))
            style.configure("Primary.TButton", font=("Malgun Gothic", 10, "bold"), padding=(14, 8))
            style.configure("TButton", padding=(8, 4))
            style.configure("TLabelframe.Label", font=("Malgun Gothic", 10, "bold"))
        except tk.TclError:
            pass

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=14)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)

        # 제목 ------------------------------------------------------------
        header = ttk.Frame(main)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="동영상 다운로더", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="동영상 주소를 붙여넣고 형식을 고른 뒤 [다운로드 시작]을 누르세요.",
            foreground="#4b5563",
        ).grid(row=1, column=0, sticky="w", pady=(2, 10))

        # 주소 ------------------------------------------------------------
        ttk.Label(main, text="동영상 주소 (URL)").grid(row=1, column=0, sticky="w")
        url_row = ttk.Frame(main)
        url_row.grid(row=2, column=0, sticky="ew", pady=(4, 10))
        url_row.columnconfigure(0, weight=1)
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(url_row, textvariable=self.url_var, font=("Malgun Gothic", 10))
        self.url_entry.grid(row=0, column=0, sticky="ew")
        self.url_entry.bind("<Return>", lambda _e: self._on_start())
        self.paste_button = ttk.Button(url_row, text="붙여넣기", command=self._paste_url, width=9)
        self.paste_button.grid(row=0, column=1, padx=(8, 0))

        # 저장 폴더 --------------------------------------------------------
        ttk.Label(main, text="저장 폴더").grid(row=3, column=0, sticky="w")
        dir_row = ttk.Frame(main)
        dir_row.grid(row=4, column=0, sticky="ew", pady=(4, 10))
        dir_row.columnconfigure(0, weight=1)
        self.dir_var = tk.StringVar(value=default_downloads_dir())
        self.dir_entry = ttk.Entry(dir_row, textvariable=self.dir_var, font=("Malgun Gothic", 10))
        self.dir_entry.grid(row=0, column=0, sticky="ew")
        self.browse_button = ttk.Button(dir_row, text="폴더 선택", command=self._choose_folder, width=9)
        self.browse_button.grid(row=0, column=1, padx=(8, 0))
        self.open_dir_button = ttk.Button(dir_row, text="열기", command=self._open_folder, width=6)
        self.open_dir_button.grid(row=0, column=2, padx=(6, 0))

        # 형식 ------------------------------------------------------------
        fmt_frame = ttk.LabelFrame(main, text=" 다운로드 형식 ", padding=(12, 8))
        fmt_frame.grid(row=5, column=0, sticky="ew")
        fmt_frame.columnconfigure(0, weight=1)
        fmt_frame.columnconfigure(1, weight=1)
        self.format_var = tk.StringVar(value="best")
        self.format_radios: list[ttk.Radiobutton] = []
        for idx, (key, label) in enumerate(FORMAT_OPTIONS):
            rb = ttk.Radiobutton(
                fmt_frame,
                text=label,
                value=key,
                variable=self.format_var,
            )
            rb.grid(row=idx // 2, column=idx % 2, sticky="w", padx=(2, 16), pady=4)
            self.format_radios.append(rb)

        # ffmpeg 상태 ------------------------------------------------------
        self.ffmpeg_label = ttk.Label(main, text="", wraplength=700, justify="left")
        self.ffmpeg_label.grid(row=6, column=0, sticky="ew", pady=(8, 8))
        self.ffmpeg_label.bind(
            "<Configure>",
            lambda e: self.ffmpeg_label.configure(wraplength=max(200, e.width - 4)),
        )

        # 시작 / 취소 ------------------------------------------------------
        action_row = ttk.Frame(main)
        action_row.grid(row=7, column=0, sticky="ew", pady=(0, 10))
        self.start_button = ttk.Button(
            action_row, text="다운로드 시작", style="Primary.TButton", command=self._on_start
        )
        self.start_button.pack(side="left")
        self.cancel_button = ttk.Button(action_row, text="취소", command=self._on_cancel, width=8)
        self.cancel_button.pack(side="left", padx=(8, 0))

        # 진행률 -----------------------------------------------------------
        prog_row = ttk.Frame(main)
        prog_row.grid(row=8, column=0, sticky="ew")
        prog_row.columnconfigure(0, weight=1)
        self.progress_bar = ttk.Progressbar(
            prog_row, orient="horizontal", mode="determinate", maximum=100.0, value=0.0
        )
        self.progress_bar.grid(row=0, column=0, sticky="ew")
        self.percent_label = ttk.Label(prog_row, text="", width=8, anchor="e")
        self.percent_label.grid(row=0, column=1, padx=(8, 0))

        self.detail_label = ttk.Label(main, text="", foreground="#374151")
        self.detail_label.grid(row=9, column=0, sticky="w", pady=(4, 10))

        # 실행 로그 ---------------------------------------------------------
        log_frame = ttk.LabelFrame(main, text=" 실행 로그 ", padding=(8, 6))
        log_frame.grid(row=10, column=0, sticky="nsew")
        main.rowconfigure(10, weight=1)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

        log_font = ("Consolas", 9) if sys.platform == "win32" else "TkFixedFont"
        self.log_text = tk.Text(
            log_frame,
            height=8,
            wrap="word",
            state="disabled",
            relief="flat",
            borderwidth=1,
            highlightthickness=0,
            background="#f8fafc",
            foreground="#1f2937",
            font=log_font,
            padx=8,
            pady=6,
        )
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_text.grid(row=0, column=0, sticky="nsew")
        self.log_text.tag_configure("info", foreground="#1f2937")
        self.log_text.tag_configure("warn", foreground="#b45309")
        self.log_text.tag_configure("error", foreground="#b91c1c")
        self.log_text.tag_configure("success", foreground="#15803d")

        self._append_log(f"동영상 다운로더 v{APP_VERSION} 준비 완료.", "info")
        self._append_log("동영상 주소를 입력하고 [다운로드 시작]을 누르세요.", "info")

    # ------------------------------------------------------------------
    # ffmpeg / yt-dlp 감지
    # ------------------------------------------------------------------

    def _refresh_ffmpeg(self, announce: bool = False) -> None:
        path = find_ffmpeg()
        if path:
            if path not in self._ffmpeg_check_cache:
                self._ffmpeg_check_cache[path] = verify_ffmpeg(path)
            if not self._ffmpeg_check_cache[path]:
                path = None

        self.ffmpeg_path = path
        if path:
            self._ffmpeg_warned = False
            short = path if len(path) <= 62 else "..." + path[-59:]
            self.ffmpeg_label.configure(
                text=f"ffmpeg: 사용 가능 — 고화질 병합 · MP3 변환 지원 ({short})",
                foreground="#166534",
            )
            if announce:
                self._append_log(f"ffmpeg 감지됨: {path}", "success")
        else:
            self.ffmpeg_label.configure(
                text="ffmpeg 없음 — 최고 화질 병합과 MP3 변환을 쓰려면 ffmpeg.exe가 필요합니다. (README의 'ffmpeg 준비' 참고)",
                foreground="#b45309",
            )
            if announce:
                self._append_log(
                    "ffmpeg를 찾지 못했습니다. ffmpeg 없이도 단일 파일(보통 720p 이하)로 다운로드할 수 있습니다.",
                    "warn",
                )

    def _import_ytdlp(self) -> None:
        if self._yt_dlp is not None:
            return
        try:
            import yt_dlp  # noqa: F401

            self._yt_dlp = yt_dlp
            try:
                from yt_dlp.utils import DownloadCancelled

                self._DownloadCancelled = DownloadCancelled
            except Exception:
                self._DownloadCancelled = DownloadCancelledFallback
            self._ytdlp_import_error = None
            _patch_subprocess_for_windowed()
        except Exception as exc:  # yt-dlp 미설치 등
            self._yt_dlp = None
            self._ytdlp_import_error = exc

    # ------------------------------------------------------------------
    # 버튼 동작
    # ------------------------------------------------------------------

    def _paste_url(self) -> None:
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            text = ""
        text = (text or "").strip()
        if not text:
            messagebox.showinfo(
                APP_TITLE,
                "클립보드가 비어 있습니다.\n먼저 동영상 주소를 복사해 주세요.",
                parent=self.root,
            )
            return
        first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
        self.url_var.set(first_line)
        self.url_entry.icursor("end")
        self.url_entry.focus_set()

    def _choose_folder(self) -> None:
        current = self.dir_var.get().strip()
        initial = current if current and os.path.isdir(current) else os.path.expanduser("~")
        chosen = filedialog.askdirectory(parent=self.root, initialdir=initial, title="저장 폴더 선택")
        if chosen:
            self.dir_var.set(os.path.normpath(chosen))

    def _open_folder(self) -> None:
        path = self.dir_var.get().strip()
        if not path or not os.path.isdir(path):
            messagebox.showinfo(APP_TITLE, "저장 폴더가 아직 없습니다.", parent=self.root)
            return
        try:
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"폴더를 열 수 없습니다.\n{exc}", parent=self.root)

    def _on_start(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            return

        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning(
                "주소를 입력하세요",
                "다운로드할 동영상 주소(URL)를 입력해 주세요.",
                parent=self.root,
            )
            self.url_entry.focus_set()
            return
        if not re.match(r"^https?://\S+$", url, flags=re.IGNORECASE):
            messagebox.showwarning(
                "주소 형식 확인",
                "http:// 또는 https://로 시작하는 동영상 주소 하나를 입력해 주세요.",
                parent=self.root,
            )
            self.url_entry.focus_set()
            return

        out_dir = self.dir_var.get().strip()
        if not out_dir:
            messagebox.showwarning("저장 폴더 확인", "저장 폴더를 선택해 주세요.", parent=self.root)
            return
        out_dir = os.path.expandvars(os.path.expanduser(out_dir))
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as exc:
            messagebox.showerror(
                "저장 폴더 오류",
                f"저장 폴더를 만들 수 없습니다.\n{out_dir}\n\n{exc}",
                parent=self.root,
            )
            return
        self.dir_var.set(out_dir)

        # 시작할 때마다 ffmpeg 를 다시 확인한다. (실행 중에 ffmpeg.exe 를 넣어도 바로 인식)
        self._refresh_ffmpeg(announce=False)
        ffmpeg_path = self.ffmpeg_path

        fmt_key = self.format_var.get()
        fmt_label = dict(FORMAT_OPTIONS).get(fmt_key, fmt_key)
        audio_fallback = False

        if fmt_key == "audio" and not ffmpeg_path:
            proceed = messagebox.askyesno(
                "ffmpeg가 필요합니다",
                "MP3로 변환하려면 ffmpeg가 필요합니다.\n"
                "지금은 ffmpeg를 찾을 수 없습니다.\n\n"
                "대신 원본 오디오 파일(m4a 등) 그대로 다운로드할까요?\n\n"
                "* ffmpeg.exe를 이 프로그램과 같은 폴더에 넣으면 MP3로 변환할 수 있습니다. (README 참고)",
                parent=self.root,
            )
            if not proceed:
                return
            audio_fallback = True
        elif fmt_key != "audio" and not ffmpeg_path and not self._ffmpeg_warned:
            self._ffmpeg_warned = True
            messagebox.showinfo(
                "ffmpeg 없이 다운로드합니다",
                "ffmpeg를 찾을 수 없어 영상과 음성을 합치지 못합니다.\n"
                "그래서 화질이 제한된 단일 파일(보통 720p 이하)로 다운로드합니다.\n\n"
                "* ffmpeg.exe를 이 프로그램과 같은 폴더에 넣으면 더 높은 화질로 받을 수 있습니다. (README 참고)",
                parent=self.root,
            )

        self._import_ytdlp()
        if self._yt_dlp is None:
            messagebox.showerror(
                "yt-dlp를 불러올 수 없습니다",
                "다운로드 엔진(yt-dlp)을 불러오지 못했습니다.\n\n"
                "· 이 폴더의 run.bat을 실행하면 필요한 패키지를 자동으로 설치한 뒤 실행합니다.\n"
                "· 직접 설치하려면 명령 프롬프트에서:  python -m pip install -r requirements.txt\n\n"
                f"오류: {self._ytdlp_import_error}",
                parent=self.root,
            )
            return

        # 상태 초기화 후 백그라운드 스레드 시작
        self.cancel_event.clear()
        self._last_progress_emit = 0.0
        self._last_error_text = ""
        self._clear_log()
        self._disp.update({
            "percent": 0.0,
            "downloaded": 0,
            "total": None,
            "speed": None,
            "eta": None,
            "status": "준비 중...",
        })
        self._render_progress()

        self._append_log(f"[{time.strftime('%H:%M:%S')}] 다운로드 시작", "info")
        self._append_log(f"  주소: {url}", "info")
        self._append_log(
            f"  형식: {fmt_label}" + (" → ffmpeg 없음: 원본 오디오로 저장" if audio_fallback else ""),
            "info",
        )
        self._append_log(f"  저장 폴더: {out_dir}", "info")
        if not ffmpeg_path and fmt_key != "audio":
            self._append_log(
                "  ffmpeg 없음: 영상과 음성을 합치지 않고 단일 스트림으로 다운로드합니다.",
                "warn",
            )

        self._set_running(True)
        self.worker = threading.Thread(
            target=self._download_worker,
            args=(url, out_dir, fmt_key, ffmpeg_path, audio_fallback),
            daemon=True,
        )
        self.worker.start()

    def _on_cancel(self) -> None:
        if self.worker is None or not self.worker.is_alive():
            return
        self.cancel_event.set()
        self.cancel_button.configure(state="disabled")
        self._disp["status"] = "취소하는 중..."
        self._render_progress()
        self._append_log("취소 요청을 보냈습니다. 잠시만 기다려 주세요...", "warn")

    def _on_close(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            if not messagebox.askyesno(
                "종료 확인",
                "다운로드가 진행 중입니다.\n정말 종료할까요? (받다 만 파일은 남습니다)",
                parent=self.root,
            ):
                return
            self.cancel_event.set()
        self.root.destroy()

    # ------------------------------------------------------------------
    # 다운로드 작업 스레드
    # ------------------------------------------------------------------

    def _download_worker(
        self,
        url: str,
        out_dir: str,
        fmt_key: str,
        ffmpeg_path: str | None,
        audio_fallback: bool,
    ) -> None:
        yt_dlp = self._yt_dlp
        try:
            logger = YtdlpLogger(
                sink=lambda text, level: self.events.put(("log", text, level)),
                error_sink=self._remember_error,
            )
            opts = build_ytdlp_options(
                fmt_key=fmt_key,
                out_dir=out_dir,
                ffmpeg_path=ffmpeg_path,
                progress_hook=self._progress_hook,
                postprocessor_hook=self._postprocessor_hook,
                logger=logger,
                audio_fallback=audio_fallback,
            )
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)

            if self.cancel_event.is_set():
                self.events.put(("cancelled", None))
                return

            filepath = ""
            title = ""
            if isinstance(info, dict):
                title = str(info.get("title") or "")
                for key in ("filepath", "_filename"):
                    candidate = info.get(key)
                    if candidate and os.path.isfile(candidate):
                        filepath = candidate
                        break
                if not filepath:
                    requested = info.get("requested_downloads") or []
                    if requested and isinstance(requested[0], dict):
                        for key in ("filepath", "_filename"):
                            candidate = requested[0].get(key)
                            if candidate and os.path.isfile(candidate):
                                filepath = candidate
                                break
            self.events.put(("done", {"title": title, "folder": out_dir, "filepath": filepath}))
        except self._DownloadCancelled:
            self.events.put(("cancelled", None))
        except Exception as exc:
            if self.cancel_event.is_set():
                self.events.put(("cancelled", None))
                return
            message = str(exc).strip() or exc.__class__.__name__
            self.events.put(("error", {"message": message}))

    def _remember_error(self, text: str) -> None:
        self._last_error_text = text

    def _progress_hook(self, d: dict) -> None:
        """yt-dlp 다운로드 진행 콜백 (작업 스레드에서 실행됨).
        UI 는 직접 건드리지 않고 events 큐에 넣기만 한다.
        """
        if self.cancel_event.is_set():
            raise self._DownloadCancelled()

        status = d.get("status")
        if status == "downloading":
            now = time.monotonic()
            if now - self._last_progress_emit < self.PROGRESS_MIN_INTERVAL:
                return
            self._last_progress_emit = now

            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes") or 0
            percent = None
            if total:
                try:
                    percent = downloaded / float(total) * 100.0
                except (TypeError, ValueError, ZeroDivisionError):
                    percent = None
            self.events.put(("progress", {
                "percent": percent,
                "downloaded": downloaded,
                "total": total,
                "speed": d.get("speed"),
                "eta": d.get("eta"),
                "status": "다운로드 중...",
            }))
        elif status == "finished":
            self.events.put(("progress", {
                "percent": 100.0,
                "downloaded": d.get("downloaded_bytes") or 0,
                "total": d.get("total_bytes") or d.get("total_bytes_estimate"),
                "speed": None,
                "eta": None,
                "status": "다운로드 완료 — 마무리 처리 중...",
            }))
        elif status == "error":
            self.events.put(("phase", "오류가 발생했습니다..."))

    def _postprocessor_hook(self, d: dict) -> None:
        """yt-dlp 후처리(병합·MP3 변환 등) 콜백 (작업 스레드에서 실행됨)."""
        if self.cancel_event.is_set():
            raise self._DownloadCancelled()
        status = d.get("status")
        pp = d.get("postprocessor") or ""
        name = POSTPROCESSOR_NAMES.get(pp, pp or "후처리")
        if status in ("started", "processing"):
            self.events.put(("phase", f"{name} 중..."))
        elif status == "finished":
            self.events.put(("phase", f"{name} 완료"))

    # ------------------------------------------------------------------
    # UI 스레드: 이벤트 큐 처리 (root.after 로 주기적으로 호출)
    # ------------------------------------------------------------------

    def _poll_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                self._handle_event(event)
        except queue.Empty:
            pass
        try:
            self.root.after(self.POLL_MS, self._poll_events)
        except tk.TclError:
            pass

    def _handle_event(self, event: tuple) -> None:
        kind = event[0]
        if kind == "log":
            _, text, level = event
            self._append_log(text, level)
        elif kind == "progress":
            data = event[1]
            self._disp.update({
                "percent": data.get("percent"),
                "downloaded": data.get("downloaded", 0),
                "total": data.get("total"),
                "speed": data.get("speed"),
                "eta": data.get("eta"),
                "status": data.get("status", self._disp["status"]),
            })
            self._render_progress()
        elif kind == "phase":
            self._disp["status"] = str(event[1])
            if self._disp["percent"] is not None:
                self._disp["percent"] = 100.0
            self._render_progress()
        elif kind == "done":
            self._on_done(event[1])
        elif kind == "error":
            self._on_error(event[1])
        elif kind == "cancelled":
            self._on_cancelled()

    def _on_done(self, payload: dict) -> None:
        self._disp.update({"percent": 100.0, "speed": None, "eta": None, "status": "완료"})
        self._render_progress()
        self._set_running(False)

        title = payload.get("title") or ""
        folder = payload.get("folder") or ""
        filepath = payload.get("filepath") or ""

        self._append_log(f"[{time.strftime('%H:%M:%S')}] 다운로드 완료!", "success")
        if filepath:
            self._append_log(f"  저장된 파일: {filepath}", "success")
        elif folder:
            self._append_log(f"  저장 폴더: {folder}", "success")

        lines = ["다운로드가 완료되었습니다."]
        if title:
            lines.append(f"\n제목: {title}")
        if filepath:
            lines.append(f"파일: {filepath}")
        elif folder:
            lines.append(f"저장 폴더: {folder}")
        messagebox.showinfo("완료", "\n".join(lines), parent=self.root)

    def _on_error(self, payload: dict) -> None:
        message = payload.get("message", "")
        self._disp.update({"speed": None, "eta": None, "status": "실패"})
        if self._disp["percent"] is None:
            self._disp["percent"] = 0.0
        self._render_progress()
        self._set_running(False)

        clean = re.sub(r"^ERROR:\s*", "", str(message).strip(), flags=re.IGNORECASE)
        last = re.sub(r"^ERROR:\s*", "", str(self._last_error_text).strip(), flags=re.IGNORECASE)
        if clean and not (last and (clean == last or clean in last or last in clean)):
            text = message if str(message).strip().upper().startswith("ERROR") else f"ERROR: {message}"
            self._append_log(text, "error")
        self._append_log(f"[{time.strftime('%H:%M:%S')}] 다운로드 실패", "error")

        messagebox.showerror("다운로드 실패", make_friendly_error(message), parent=self.root)

    def _on_cancelled(self) -> None:
        self._disp.update({"speed": None, "eta": None, "status": "취소됨"})
        self._render_progress()
        self._set_running(False)
        self._append_log("사용자가 다운로드를 취소했습니다.", "warn")

    # ------------------------------------------------------------------
    # 화면 갱신 도우미
    # ------------------------------------------------------------------

    def _render_progress(self) -> None:
        d = self._disp
        pct = d["percent"]
        if pct is None:
            self.progress_bar.configure(value=0.0)
            self.percent_label.configure(text="")
            size_text = f"{format_bytes(d['downloaded'])} 받는 중"
        else:
            clamped = max(0.0, min(100.0, float(pct)))
            self.progress_bar.configure(value=clamped)
            self.percent_label.configure(text=f"{clamped:.1f}%")
            size_text = ""

        parts = []
        if size_text:
            parts.append(size_text)
        speed = d.get("speed")
        parts.append(f"속도 {format_bytes(speed) + '/s' if speed else '-'}")
        parts.append(f"남은 시간 {format_eta(d.get('eta'))}")
        parts.append(f"상태: {d.get('status', '대기 중')}")
        self.detail_label.configure(text="   ·   ".join(parts))

    def _set_running(self, running: bool) -> None:
        state = "disabled" if running else "normal"
        for widget in (
            self.url_entry,
            self.paste_button,
            self.dir_entry,
            self.browse_button,
            self.open_dir_button,
            *self.format_radios,
        ):
            try:
                widget.configure(state=state)
            except tk.TclError:
                pass
        self.start_button.configure(state="disabled" if running else "normal")
        self.cancel_button.configure(state="normal" if running else "disabled")

    def _append_log(self, message: str, tag: str = "info") -> None:
        if not hasattr(self, "log_text"):
            return
        text = str(message).rstrip("\r\n")
        if not text:
            return
        if tag not in ("info", "warn", "error", "success"):
            tag = "info"
        self.log_text.configure(state="normal")
        for line in text.splitlines():
            self.log_text.insert("end", line + "\n", (tag,))
            self._log_line_count += 1
        if self._log_line_count > self.MAX_LOG_LINES:
            extra = self._log_line_count - self.MAX_LOG_LINES
            self.log_text.delete("1.0", f"{extra + 1}.0")
            self._log_line_count -= extra
        self.log_text.configure(state="disabled")
        self.log_text.see("end")

    def _clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self._log_line_count = 0


class DownloadCancelledFallback(Exception):
    """아주 오래된 yt-dlp 에 DownloadCancelled 가 없을 때 대신 쓰는 예외."""


def _patch_subprocess_for_windowed() -> None:
    """PyInstaller --windowed(.exe)로 실행할 때 ffmpeg 같은 외부 프로그램의
    검은 콘솔 창이 깜빡이지 않도록 subprocess.Popen 에 CREATE_NO_WINDOW 를 붙인다.
    (yt-dlp 를 import 한 뒤에만 적용해 yt-dlp 내부 클래스 정의에 영향을 주지 않는다.)
    """
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return
    if getattr(subprocess, "_vd_no_window_patched", False):
        return
    try:
        create_no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        original_popen = subprocess.Popen

        class _NoWindowPopen(original_popen):  # type: ignore[misc, valid-type]
            def __init__(self, *args, **kwargs):
                kwargs["creationflags"] = kwargs.get("creationflags", 0) | create_no_window
                super().__init__(*args, **kwargs)

        subprocess.Popen = _NoWindowPopen  # type: ignore[misc, assignment]
        subprocess._vd_no_window_patched = True  # type: ignore[attr-defined]
    except Exception:
        pass


def _prepare_std_streams() -> None:
    """--windowed exe 에서는 sys.stdout/stderr 가 None 이 될 수 있어 안전한 대체를 넣는다."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _enable_windows_dpi_awareness() -> None:
    """고해상도(HiDPI) 화면에서 글자가 흐릿해지지 않도록."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # PROCESS_SYSTEM_DPI_AWARE
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def main() -> int:
    _prepare_std_streams()
    _enable_windows_dpi_awareness()
    root = tk.Tk()
    VideoDownloaderApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
