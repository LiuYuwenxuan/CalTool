# ui/tooltip.py
"""轻量悬浮提示组件，用于日历特殊日期展示"""

import tkinter as tk
import tkinter.font as tkfont
from datetime import date, timedelta

# 与主界面保持一致的字体常量（可由外部传入覆盖）
FONT_CN_PLAIN = "楷体"
FONT_CN_BOLD = "宋体"
FONT_NUM = "Times New Roman"


class CalendarTooltip:
    """
    鼠标悬浮提示：
    - 延迟 delay_ms 毫秒显示
    - 内容由 build_lines 回调返回 [(text, kind), ...]
      kind: "cn" / "num" / "bold_cn" / "bold_num"
    - 普通日期可在 build_lines 返回空列表，不弹窗
    """

    def __init__(self, root, delay_ms=400, bg="#fffff0", border="#c0c0c0"):
        self.root = root
        self.delay_ms = delay_ms
        self.bg = bg
        self.border = border
        self._after_id = None
        self._tip = None
        self._current_widget = None
        self._base_size = 10
        self._fonts = {
            "cn": tkfont.Font(family=FONT_CN_PLAIN, size=self._base_size - 1),
            "num": tkfont.Font(family=FONT_NUM, size=self._base_size - 1),
            "bold_cn": tkfont.Font(family=FONT_CN_BOLD, size=self._base_size - 1, weight="bold"),
            "bold_num": tkfont.Font(family=FONT_NUM, size=self._base_size - 1, weight="bold"),
        }

    def update_scale(self, scale: float):
        """根据主窗口缩放调整字号（可略小）"""
        size = max(7, int(round((self._base_size - 1) * scale)))
        for f in self._fonts.values():
            try:
                f.configure(size=size)
            except tk.TclError:
                pass

    def bind_widget(self, widget, content_builder):
        """
        widget: 触发悬浮的控件（cell / label）
        content_builder: callable() -> list[tuple[str, str]]
        """
        widget.bind("<Enter>", lambda e: self._schedule(widget, content_builder), add="+")
        widget.bind("<Leave>", lambda e: self.hide(), add="+")
        widget.bind("<ButtonPress>", lambda e: self.hide(), add="+")

    def _schedule(self, widget, content_builder):
        self.hide()
        self._current_widget = widget
        self._after_id = self.root.after(
            self.delay_ms, lambda: self._show(widget, content_builder)
        )

    def _show(self, widget, content_builder):
        self._after_id = None
        if not widget.winfo_exists():
            return
        try:
            lines = content_builder()
        except Exception as e:
            print(f"[tooltip] content error: {e}")
            return
        if not lines:
            return

        self.hide()
        tip = tk.Toplevel(self.root)
        tip.overrideredirect(True)
        tip.configure(bg=self.border)
        self._tip = tip

        inner = tk.Frame(tip, bg=self.bg, padx=8, pady=6)
        inner.pack(padx=1, pady=1)

        for text, kind in lines:
            row = tk.Frame(inner, bg=self.bg)
            row.pack(anchor="w")
            self._insert_mixed_label(row, text, self._fonts.get(kind, self._fonts["cn"]))

        tip.update_idletasks()
        tw, th = tip.winfo_reqwidth(), tip.winfo_reqheight()

        # 位置：鼠标/控件附近，防止超出屏幕
        px = widget.winfo_rootx() + widget.winfo_width() // 2
        py = widget.winfo_rooty() + widget.winfo_height() + 6
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        if px + tw > sw - 8:
            px = sw - tw - 8
        if py + th > sh - 8:
            py = widget.winfo_rooty() - th - 6
        px = max(4, px)
        py = max(4, py)
        tip.geometry(f"+{px}+{py}")
        tip.lift()

    def _insert_mixed_label(self, parent, text, font):
        """中英文/数字混排使用不同字体，和主界面风格一致"""
        import re
        pattern = re.compile(r"([\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+)|([A-Za-z0-9\-\.\:\/\s]+)")
        pos = 0
        for m in pattern.finditer(text):
            if m.start() > pos:
                tk.Label(parent, text=text[pos:m.start()], bg=self.bg, font=self._fonts["cn"]).pack(side="left")
            if m.group(1):
                tk.Label(parent, text=m.group(1), bg=self.bg, font=self._fonts["cn"]).pack(side="left")
            else:
                tk.Label(parent, text=m.group(2), bg=self.bg, font=self._fonts["num"]).pack(side="left")
            pos = m.end()
        if pos < len(text):
            tk.Label(parent, text=text[pos:], bg=self.bg, font=self._fonts["cn"]).pack(side="left")

    def hide(self):
        if self._after_id:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if self._tip is not None:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None