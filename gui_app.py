"""CustomTkinter desktop interface for the Scribd downloader."""

# SPDX-License-Identifier: AGPL-3.0-or-later

from __future__ import annotations

import os
import importlib.util
import queue
import re
import sys
import threading
import traceback
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk


APP_NAME = "GUI Scribdl-py"
APP_VERSION = "0.1.1"
FONT = "Malgun Gothic"
BG = "#f3f6fa"
CARD = "#ffffff"
TEXT = "#17253d"
MUTED = "#66758c"
ACCENT = "#2563eb"
URL_PATTERN = re.compile(
    r"^(?:https?://)?(?:www\.)?scribd\.com/"
    r"(?:document|presentation|doc|book|article|listen|embeds)/\d+(?:[/?#].*)?$",
    re.IGNORECASE,
)
PAGE_PATTERN = re.compile(r"^\d+(?:\s*-\s*\d+)?(?:\s*,\s*\d+(?:\s*-\s*\d+)?)*$")


def resource_dir() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def configure_playwright_browser() -> None:
    bundled_browsers = resource_dir() / "ms-playwright"
    if getattr(sys, "frozen", False) and bundled_browsers.is_dir():
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(bundled_browsers)


class QueueWriter:
    """Forward print output from the worker thread to the Tk event queue."""

    def __init__(self, messages: queue.Queue):
        self.messages = messages
        self.buffer = ""

    def write(self, value: str) -> int:
        for character in value:
            if character in "\r\n":
                if self.buffer.strip():
                    self.messages.put(("log", self.buffer.strip()))
                self.buffer = ""
            else:
                self.buffer += character
        return len(value)

    def flush(self) -> None:
        if self.buffer.strip():
            self.messages.put(("log", self.buffer.strip()))
        self.buffer = ""


class ScribdlApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1120x790")
        self.minsize(920, 680)
        self.configure(fg_color=BG)

        self.messages: queue.Queue = queue.Queue()
        self.cancel_event: threading.Event | None = None
        self.worker: threading.Thread | None = None
        self.running = False
        self.closing = False
        self.total_urls = 0
        self.finished_urls = 0
        self.successful_urls = 0
        self.current_index = 0
        self.output_var = ctk.StringVar(value=str(Path.home() / "Downloads" / "Scribdl-py"))
        self.pages_var = ctk.StringVar(value="all")
        self.delay_var = ctk.StringVar(value="0.5")
        self.scale_var = ctk.StringVar(value="고해상도 · 2×")
        self.browser_var = ctk.StringVar(value="")
        self.ocr_var = ctk.BooleanVar(value=False)
        self.accept_var = ctk.BooleanVar(value=False)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_header()
        self._build_content()
        self._build_footer()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(120, self._poll_messages)

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, height=82)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)
        mark = ctk.CTkLabel(
            header, text="S", width=46, height=46, corner_radius=13,
            fg_color=ACCENT, text_color="white", font=(FONT, 22, "bold"),
        )
        mark.grid(row=0, column=0, padx=(28, 14), pady=18)
        title_block = ctk.CTkFrame(header, fg_color="transparent")
        title_block.grid(row=0, column=1, sticky="w", pady=14)
        ctk.CTkLabel(title_block, text="GUI Scribdl-py", text_color=TEXT,
                     font=(FONT, 21, "bold")).pack(anchor="w")
        ctk.CTkLabel(title_block, text="접근 권한이 있는 Scribd 문서를 PDF로 보관합니다",
                     text_color=MUTED, font=(FONT, 11)).pack(anchor="w", pady=(2, 0))
        ctk.CTkLabel(header, text=f"DESKTOP · {APP_VERSION}", text_color=ACCENT,
                     fg_color="#eff6ff", corner_radius=10,
                     font=(FONT, 10, "bold"), width=132, height=34).grid(
                         row=0, column=2, padx=28, pady=20, sticky="e")

    def _build_content(self) -> None:
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, padx=24, pady=(20, 14), sticky="nsew")
        content.grid_columnconfigure(0, weight=5, uniform="columns")
        content.grid_columnconfigure(1, weight=6, uniform="columns")
        content.grid_rowconfigure(0, weight=1)
        input_scroll = ctk.CTkScrollableFrame(
            content, fg_color="transparent", corner_radius=0,
            scrollbar_button_color="#cbd7e5", scrollbar_button_hover_color="#aabbd0",
        )
        input_scroll.grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        input_scroll.grid_columnconfigure(0, weight=1)
        self._build_input_card(input_scroll)
        self._build_activity_card(content)

    def _card(self, parent: ctk.CTkFrame, title: str, eyebrow: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=16,
                            border_width=1, border_color="#e2eaf4")
        ctk.CTkLabel(card, text=eyebrow, text_color=ACCENT,
                     font=(FONT, 10, "bold")).pack(anchor="w", padx=20, pady=(18, 2))
        ctk.CTkLabel(card, text=title, text_color=TEXT,
                     font=(FONT, 17, "bold")).pack(anchor="w", padx=20, pady=(0, 12))
        return card

    def _field_label(self, parent: ctk.CTkFrame, text: str) -> None:
        ctk.CTkLabel(parent, text=text, text_color=TEXT,
                     font=(FONT, 11, "bold")).pack(anchor="w", pady=(12, 5))

    def _build_input_card(self, parent: ctk.CTkFrame) -> None:
        card = self._card(parent, "다운로드 설정", "01 · INPUT")
        card.grid(row=0, column=0, sticky="new")

        self._field_label(card, "Scribd 링크 · 한 줄에 하나씩")
        self.url_box = ctk.CTkTextbox(
            card, height=128, corner_radius=10, border_width=1,
            border_color="#d8e2ef", fg_color="#fbfdff", text_color=TEXT,
            font=(FONT, 11), wrap="word",
        )
        self.url_box.pack(fill="x", padx=20)
        url_actions = ctk.CTkFrame(card, fg_color="transparent")
        url_actions.pack(fill="x", padx=20, pady=(7, 0))
        ctk.CTkButton(url_actions, text="TXT 불러오기", width=112, height=29,
                      fg_color="#e8eef7", hover_color="#dbe5f2", text_color=TEXT,
                      font=(FONT, 10), command=self._load_url_file).pack(side="left")
        ctk.CTkButton(url_actions, text="클립보드 붙여넣기", width=132, height=29,
                      fg_color="#e8eef7", hover_color="#dbe5f2", text_color=TEXT,
                      font=(FONT, 10), command=self._paste_urls).pack(side="left", padx=7)
        ctk.CTkButton(url_actions, text="비우기", width=66, height=29,
                      fg_color="transparent", hover_color="#f1f5f9", text_color=MUTED,
                      font=(FONT, 10), command=self._clear_urls).pack(side="right")

        self._field_label(card, "저장 폴더")
        output_row = ctk.CTkFrame(card, fg_color="transparent")
        output_row.pack(fill="x", padx=20)
        ctk.CTkEntry(output_row, textvariable=self.output_var, height=36,
                     corner_radius=9, border_color="#d8e2ef", font=(FONT, 10)).pack(
                         side="left", fill="x", expand=True)
        ctk.CTkButton(output_row, text="찾기", width=58, height=36,
                      fg_color="#e8eef7", hover_color="#dbe5f2", text_color=TEXT,
                      font=(FONT, 10), command=self._choose_output).pack(side="left", padx=(7, 0))

        self._field_label(card, "페이지 · 지연 시간")
        options = ctk.CTkFrame(card, fg_color="transparent")
        options.pack(fill="x", padx=20)
        options.grid_columnconfigure((0, 1), weight=1, uniform="options")
        ctk.CTkEntry(options, textvariable=self.pages_var, height=36,
                     corner_radius=9, border_color="#d8e2ef", font=(FONT, 11),
                     placeholder_text="all / 1-10 / 1,3,5").grid(
                         row=0, column=0, sticky="ew", padx=(0, 5))
        ctk.CTkEntry(options, textvariable=self.delay_var, height=36,
                     corner_radius=9, border_color="#d8e2ef", font=(FONT, 11),
                     placeholder_text="초 · 예: 0.5").grid(
                         row=0, column=1, sticky="ew", padx=(5, 0))
        ctk.CTkLabel(card, text="페이지는 all, 1-10, 1,3,5 형식 · 지연 시간은 초 단위",
                     text_color=MUTED, font=(FONT, 9)).pack(anchor="w", padx=20, pady=(5, 0))

        self._field_label(card, "렌더링 품질")
        self.scale_menu = ctk.CTkOptionMenu(
            card, values=["표준 · 1×", "고해상도 · 2×"], variable=self.scale_var,
            height=36, corner_radius=9, fg_color="#eff6ff", button_color="#dbeafe",
            button_hover_color="#bfdbfe", text_color=TEXT, font=(FONT, 11),
            dropdown_font=(FONT, 11),
        )
        self.scale_menu.pack(fill="x", padx=20)

        ocr_card = ctk.CTkFrame(card, fg_color="#f5f8fc", corner_radius=10)
        ocr_card.pack(fill="x", padx=20, pady=(12, 0))
        ctk.CTkCheckBox(
            ocr_card, text="스캔 페이지 한국어 OCR · 검색 가능한 PDF",
            variable=self.ocr_var, font=(FONT, 10, "bold"), text_color=TEXT,
            fg_color=ACCENT, hover_color="#1d4ed8", border_color="#b8c7d9",
            checkbox_width=18, checkbox_height=18,
        ).pack(anchor="w", padx=12, pady=(9, 2))
        ctk.CTkLabel(
            ocr_card, text="PaddleOCR PP-OCRv5 · 첫 사용 시 모델을 다운로드합니다",
            text_color=MUTED, font=(FONT, 9),
        ).pack(anchor="w", padx=40, pady=(0, 9))

        self._field_label(card, "브라우저 실행 파일 · 선택")
        browser_row = ctk.CTkFrame(card, fg_color="transparent")
        browser_row.pack(fill="x", padx=20)
        ctk.CTkEntry(browser_row, textvariable=self.browser_var, height=36,
                     corner_radius=9, border_color="#d8e2ef", font=(FONT, 10),
                     placeholder_text="비워 두면 Chromium / Chrome / Edge를 찾습니다").pack(
                         side="left", fill="x", expand=True)
        ctk.CTkButton(browser_row, text="찾기", width=58, height=36,
                      fg_color="#e8eef7", hover_color="#dbe5f2", text_color=TEXT,
                      font=(FONT, 10), command=self._choose_browser).pack(side="left", padx=(7, 0))

        button_row = ctk.CTkFrame(card, fg_color="transparent")
        button_row.pack(fill="x", padx=20, pady=(20, 19))
        self.start_button = ctk.CTkButton(
            button_row, text="다운로드 시작", height=43, corner_radius=10,
            fg_color=ACCENT, hover_color="#1d4ed8", text_color="white",
            font=(FONT, 12, "bold"), command=self._start_download, state="disabled",
        )
        self.start_button.pack(side="left", fill="x", expand=True)
        self.stop_button = ctk.CTkButton(
            button_row, text="중단", width=72, height=43, corner_radius=10,
            fg_color="#fee2e2", hover_color="#fecaca", text_color="#b91c1c",
            font=(FONT, 11, "bold"), command=self._stop_download, state="disabled",
        )
        self.stop_button.pack(side="left", padx=(8, 0))

    def _build_activity_card(self, parent: ctk.CTkFrame) -> None:
        card = self._card(parent, "작업 기록", "02 · ACTIVITY")
        card.grid(row=0, column=1, padx=(10, 0), sticky="nsew")
        status_row = ctk.CTkFrame(card, fg_color="#f5f8fc", corner_radius=10)
        status_row.pack(fill="x", padx=20, pady=(0, 14))
        status_row.grid_columnconfigure(0, weight=1)
        self.status_label = ctk.CTkLabel(status_row, text="대기 중", text_color=MUTED,
                                         font=(FONT, 11, "bold"), anchor="w")
        self.status_label.grid(row=0, column=0, padx=12, pady=(9, 0), sticky="ew")
        self.progress_label = ctk.CTkLabel(status_row, text="0%", text_color=ACCENT,
                                           font=(FONT, 10, "bold"))
        self.progress_label.grid(row=0, column=1, padx=12, pady=(9, 0))
        self.progress = ctk.CTkProgressBar(status_row, height=7, corner_radius=4,
                                           progress_color=ACCENT, fg_color="#dbe5f2")
        self.progress.grid(row=1, column=0, columnspan=2, padx=12, pady=(8, 11), sticky="ew")
        self.progress.set(0)

        log_head = ctk.CTkFrame(card, fg_color="transparent")
        log_head.pack(fill="x", padx=20, pady=(0, 6))
        ctk.CTkLabel(log_head, text="실행 메시지", text_color=TEXT,
                     font=(FONT, 11, "bold")).pack(side="left")
        ctk.CTkButton(log_head, text="기록 지우기", width=82, height=25,
                      fg_color="transparent", hover_color="#f1f5f9", text_color=MUTED,
                      font=(FONT, 9), command=self._clear_log).pack(side="right")
        self.log_box = ctk.CTkTextbox(
            card, corner_radius=10, border_width=1, border_color="#e2eaf4",
            fg_color="#fbfdff", text_color="#334155", font=("Consolas", 10),
            wrap="word",
        )
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(0, 12))
        self.log_box.configure(state="disabled")
        ctk.CTkButton(card, text="저장 폴더 열기", width=128, height=31,
                      fg_color="#e8eef7", hover_color="#dbe5f2", text_color=TEXT,
                      font=(FONT, 10), command=self._open_output).pack(
                          anchor="e", padx=20, pady=(0, 16))

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14,
                              border_width=1, border_color="#e2eaf4")
        footer.grid(row=2, column=0, padx=24, pady=(0, 20), sticky="ew")
        footer.grid_columnconfigure(1, weight=1)
        self.accept_check = ctk.CTkCheckBox(
            footer, text="저작권과 Scribd 이용 약관을 확인했고, 저장 권한이 있는 자료만 처리합니다.",
            variable=self.accept_var, command=self._refresh_buttons,
            font=(FONT, 10), text_color=TEXT, fg_color=ACCENT,
            hover_color="#1d4ed8", border_color="#b8c7d9", checkbox_width=19,
            checkbox_height=19,
        )
        self.accept_check.grid(row=0, column=0, padx=16, pady=13, sticky="w")
        ctk.CTkLabel(
            footer, text="개인 보관용 · 접근 제한 우회 및 무단 배포 금지",
            text_color=MUTED, font=(FONT, 9),
        ).grid(row=0, column=1, padx=16, pady=13, sticky="e")

    def _load_url_file(self) -> None:
        path = filedialog.askopenfilename(
            title="URL 목록 파일 선택", filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            content = Path(path).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as error:
            messagebox.showerror("파일을 읽을 수 없습니다", str(error), parent=self)
            return
        current = self.url_box.get("1.0", "end").strip()
        self.url_box.insert("end", ("\n" if current else "") + content.strip() + "\n")

    def _paste_urls(self) -> None:
        try:
            content = self.clipboard_get().strip()
        except Exception:
            messagebox.showinfo("클립보드", "클립보드에 붙여 넣을 텍스트가 없습니다.", parent=self)
            return
        if content:
            current = self.url_box.get("1.0", "end").strip()
            self.url_box.insert("end", ("\n" if current else "") + content + "\n")

    def _clear_urls(self) -> None:
        self.url_box.delete("1.0", "end")

    def _choose_output(self) -> None:
        path = filedialog.askdirectory(title="PDF 저장 폴더 선택", mustexist=False)
        if path:
            self.output_var.set(path)

    def _choose_browser(self) -> None:
        path = filedialog.askopenfilename(
            title="Chromium 또는 Chrome 실행 파일 선택",
            filetypes=[("Applications", "*.exe"), ("All files", "*.*")],
        )
        if path:
            self.browser_var.set(path)

    def _start_download(self) -> None:
        urls: list[str] = []
        invalid: list[str] = []
        for line in self.url_box.get("1.0", "end").splitlines():
            value = line.strip().strip("'\"")
            if not value or value.startswith("#"):
                continue
            if value.isdigit() or URL_PATTERN.fullmatch(value):
                if value not in urls:
                    urls.append(value)
            else:
                invalid.append(value)
        if invalid:
            messagebox.showerror(
                "Scribd 링크를 확인해 주세요",
                "Scribd 문서 링크 또는 숫자 ID만 사용할 수 있습니다.\n\n" + "\n".join(invalid[:5]),
                parent=self,
            )
            return
        if not urls:
            messagebox.showinfo("링크 입력", "Scribd 링크를 한 줄에 하나씩 입력해 주세요.", parent=self)
            return
        if not self.accept_var.get():
            messagebox.showinfo("사용 범위 확인", "아래 이용 범위 확인란에 동의한 뒤 시작해 주세요.", parent=self)
            return
        if self.ocr_var.get():
            missing_ocr = [
                package for package in ("paddleocr", "paddle", "pymupdf")
                if importlib.util.find_spec(package) is None
            ]
            if missing_ocr:
                messagebox.showerror(
                    "OCR 구성 요소가 없습니다",
                    "OCR 기능을 쓰려면 Python 3.12 환경에 requirements-ocr.txt를 설치하거나 "
                    "build.ps1 -IncludeOCR로 빌드해 주세요.",
                    parent=self,
                )
                return

        pages = self.pages_var.get().strip() or "all"
        if pages.lower() != "all" and not PAGE_PATTERN.fullmatch(pages):
            messagebox.showerror("페이지 범위", "all, 1-10 또는 1,3,5 형식으로 입력해 주세요.", parent=self)
            return
        try:
            delay = float(self.delay_var.get().strip() or "0.5")
        except ValueError:
            messagebox.showerror("지연 시간", "0에서 10 사이의 숫자를 입력해 주세요.", parent=self)
            return
        if not 0 <= delay <= 10:
            messagebox.showerror("지연 시간", "지연 시간은 0에서 10초 사이로 설정해 주세요.", parent=self)
            return
        browser_path = self.browser_var.get().strip()
        if browser_path and not Path(browser_path).is_file():
            messagebox.showerror("브라우저 경로", "선택한 브라우저 실행 파일을 찾을 수 없습니다.", parent=self)
            return
        output_dir = Path(self.output_var.get().strip()).expanduser()
        if not str(output_dir):
            messagebox.showerror("저장 폴더", "PDF를 저장할 폴더를 선택해 주세요.", parent=self)
            return
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            messagebox.showerror("저장 폴더", f"폴더를 만들 수 없습니다.\n{error}", parent=self)
            return

        quality = 1 if self.scale_var.get().startswith("표준") else 2
        self.total_urls = len(urls)
        self.finished_urls = 0
        self.successful_urls = 0
        self.current_index = 0
        self.cancel_event = threading.Event()
        self.running = True
        self.progress.set(0)
        self.progress_label.configure(text="0%")
        self.status_label.configure(text=f"0 / {self.total_urls} 문서 처리 중", text_color=ACCENT)
        self._refresh_buttons()
        self._append_log(f"작업 시작 · {len(urls)}개 링크")
        self._append_log(f"저장 위치 · {output_dir}")
        if len(urls) > 1:
            self._append_log("여러 문서는 순서대로 처리합니다.")

        self.worker = threading.Thread(
            target=self._download_worker,
            args=(urls, str(output_dir), pages, delay, quality, browser_path or None,
                  self.ocr_var.get(), self.cancel_event),
            name="scribdl-download", daemon=True,
        )
        self.worker.start()

    def _download_worker(self, urls, output_dir, pages, delay, scale, browser_path,
                         ocr_enabled, cancel_event) -> None:
        configure_playwright_browser()
        try:
            import main as engine

            writer = QueueWriter(self.messages)
            for index, url in enumerate(urls, start=1):
                if cancel_event.is_set():
                    break
                self.messages.put(("document", (index, len(urls))))
                self.messages.put(("log", f"문서 {index}/{len(urls)} 처리 시작"))
                try:
                    with redirect_stdout(writer), redirect_stderr(writer):
                        ok = engine.process_download(
                            url=url,
                            output="",
                            pages=pages,
                            delay=delay,
                            scale=scale,
                            quiet=False,
                            is_batch=len(urls) > 1,
                            browser_path=browser_path,
                            output_dir=output_dir,
                            cancel_event=cancel_event,
                            ocr_enabled=ocr_enabled,
                            progress_callback=lambda phase, current, total: self.messages.put(
                                ("ocr_progress", (phase, current, total))
                            ),
                        )
                    self.messages.put(("result", bool(ok)))
                except Exception as error:
                    self.messages.put(("log", f"오류 · {error}"))
                    self.messages.put(("log", traceback.format_exc()))
                    self.messages.put(("result", False))
            self.messages.put(("done", cancel_event.is_set()))
        except Exception as error:
            self.messages.put(("log", f"실행 오류 · {error}"))
            self.messages.put(("log", traceback.format_exc()))
            self.messages.put(("done", cancel_event.is_set()))

    def _stop_download(self) -> None:
        if self.cancel_event and self.running:
            self.cancel_event.set()
            self.stop_button.configure(state="disabled", text="중단 요청됨")
            self.status_label.configure(text="현재 페이지 처리를 마친 뒤 중단합니다", text_color="#b45309")
            self._append_log("중단 요청 · 현재 페이지 처리 후 멈춥니다.")

    def _poll_messages(self) -> None:
        try:
            while True:
                kind, payload = self.messages.get_nowait()
                if kind == "log":
                    self._append_log(str(payload))
                    match = re.search(r"(\d{1,3})%", str(payload))
                    if match:
                        percent = min(100, int(match.group(1)))
                        overall = (self.finished_urls + percent / 100) / max(1, self.total_urls)
                        self.progress.set(min(1, overall))
                        self.progress_label.configure(text=f"{percent}%")
                elif kind == "document":
                    self.current_index, _total = payload
                    self.status_label.configure(
                        text=f"문서 {self.current_index} / {self.total_urls} 페이지 처리 중",
                        text_color=ACCENT,
                    )
                elif kind == "ocr_progress":
                    phase, current, total = payload
                    if phase == "ocr_model":
                        self.status_label.configure(text="OCR 모델 준비 중", text_color=ACCENT)
                        self.progress.set(self.finished_urls / max(1, self.total_urls))
                        self.progress_label.configure(text="OCR 준비")
                    else:
                        percent = int(100 * current / max(1, total))
                        overall = (self.finished_urls + current / max(1, total)) / max(1, self.total_urls)
                        self.status_label.configure(
                            text=f"OCR · 페이지 {current}/{total}", text_color=ACCENT
                        )
                        self.progress.set(min(1, overall))
                        self.progress_label.configure(text=f"OCR {percent}%")
                elif kind == "result":
                    self.finished_urls += 1
                    if payload:
                        self.successful_urls += 1
                    fraction = min(1, self.finished_urls / max(1, self.total_urls))
                    self.progress.set(fraction)
                    self.progress_label.configure(text=f"{int(fraction * 100)}%")
                    self.status_label.configure(
                        text=f"{self.finished_urls} / {self.total_urls} 문서 처리 완료",
                        text_color=ACCENT,
                    )
                elif kind == "done":
                    self._finish_download(bool(payload))
        except queue.Empty:
            pass
        if self.closing and not self.running:
            self.destroy()
            return
        self.after(120, self._poll_messages)

    def _finish_download(self, cancelled: bool) -> None:
        self.running = False
        self._refresh_buttons()
        if cancelled:
            text = f"중단됨 · 성공 {self.successful_urls}/{self.total_urls}개"
            color = "#b45309"
        elif self.successful_urls == self.total_urls:
            text = f"완료 · {self.successful_urls}개 PDF 저장"
            color = "#15803d"
            self.progress.set(1)
            self.progress_label.configure(text="100%")
        else:
            text = f"일부 완료 · 성공 {self.successful_urls}/{self.total_urls}개"
            color = "#b45309"
        self.status_label.configure(text=text, text_color=color)
        self._append_log(text)
        self.cancel_event = None
        self.worker = None

    def _refresh_buttons(self) -> None:
        if hasattr(self, "start_button"):
            state = "disabled" if self.running or not self.accept_var.get() else "normal"
            self.start_button.configure(state=state)
        if hasattr(self, "stop_button") and not self.running:
            self.stop_button.configure(state="disabled", text="중단")
        elif hasattr(self, "stop_button") and self.running and self.cancel_event and not self.cancel_event.is_set():
            self.stop_button.configure(state="normal", text="중단")

    def _append_log(self, text: str) -> None:
        if not hasattr(self, "log_box"):
            return
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text.rstrip() + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _clear_log(self) -> None:
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def _open_output(self) -> None:
        path = Path(self.output_var.get().strip()).expanduser()
        try:
            path.mkdir(parents=True, exist_ok=True)
            if sys.platform == "win32":
                os.startfile(path)
            else:
                import subprocess
                subprocess.Popen(["xdg-open", str(path)])
        except OSError as error:
            messagebox.showerror("폴더 열기", str(error), parent=self)

    def _on_close(self) -> None:
        if self.running and self.cancel_event:
            self.closing = True
            self._stop_download()
            self.status_label.configure(text="작업을 정리한 뒤 종료합니다", text_color="#b45309")
            return
        self.destroy()


def main() -> None:
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    app = ScribdlApp()
    app.mainloop()


if __name__ == "__main__":
    main()
