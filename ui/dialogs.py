# ui/dialogs.py
"""双击日期格的日程/生日录入、编辑弹窗"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

import user_data as U

from tkinter import messagebox


class EventDialog(tk.Toplevel):
    """
    用法：
      dlg = EventDialog(parent, default_date=date(...), event=None)
      parent.wait_window(dlg)
      result = dlg.result   # None 取消；dict 保存；"DELETED" 删除
    """

    def __init__(self, parent, default_date: date, event: dict = None):
        super().__init__(parent)
        self.parent = parent
        self.event = event
        self.default_date = default_date
        self.result = None

        self.title("编辑日程" if event else "新增日程")
        self.geometry("420x430")
        self.resizable(False, False)
        self.configure(bg="#f5f5f5")
        try:
            self.transient(parent)
            self.grab_set()
        except Exception:
            pass

        self._init_vars()
        self._build_ui()
        self._load_event()

    def _init_vars(self):
        self.var_cal_type = tk.StringVar(value="公历")
        self.var_type = tk.StringVar(value="日程")
        self.var_title = tk.StringVar()
        self.var_repeat = tk.BooleanVar(value=False)
        self.var_pin_board = tk.BooleanVar(value=False)

        if self.event:
            y = int(self.event.get("year", self.default_date.year))
            m = int(self.event.get("month", self.default_date.month))
            d = int(self.event.get("day", self.default_date.day))
            self.var_cal_type.set(self.event.get("calendar_type", "公历"))
            self.var_type.set(self.event.get("type", "日程"))
            self.var_title.set(self.event.get("title", ""))
            self.var_repeat.set(bool(self.event.get("repeat_yearly", False)))
            self.var_pin_board.set(bool(self.event.get("pin_to_board", self.event.get("type") == "生日")))
        else:
            y, m, d = self.default_date.year, self.default_date.month, self.default_date.day,
            self.var_pin_board.set(self.var_type.get() == "生日")

        self.var_year = tk.IntVar(value=y)
        self.var_month = tk.IntVar(value=m)
        self.var_day = tk.IntVar(value=d)

    def _build_ui(self):
        pad = {"padx": 10, "pady": 4}

        date_frame = tk.LabelFrame(self, text=" 日期 ", bg="#f5f5f5", font=("宋体", 10, "bold"))
        date_frame.pack(fill=tk.X, **pad)

        row = tk.Frame(date_frame, bg="#f5f5f5")
        row.pack(fill=tk.X, padx=6, pady=6)

        tk.Spinbox(row, from_=1900, to=2100, width=6, textvariable=self.var_year,
                   font=("Times New Roman", 10)).pack(side=tk.LEFT)
        tk.Label(row, text=" 年 ", bg="#f5f5f5", font=("楷体", 10)).pack(side=tk.LEFT)

        tk.Spinbox(row, from_=1, to=12, width=4, textvariable=self.var_month,
                   font=("Times New Roman", 10)).pack(side=tk.LEFT)
        tk.Label(row, text=" 月 ", bg="#f5f5f5", font=("楷体", 10)).pack(side=tk.LEFT)

        tk.Spinbox(row, from_=1, to=31, width=4, textvariable=self.var_day,
                   font=("Times New Roman", 10)).pack(side=tk.LEFT)
        tk.Label(row, text=" 日", bg="#f5f5f5", font=("楷体", 10)).pack(side=tk.LEFT)

        cal_row = tk.Frame(date_frame, bg="#f5f5f5")
        cal_row.pack(fill=tk.X, padx=6, pady=(0, 6))
        tk.Radiobutton(cal_row, text="公历", variable=self.var_cal_type, value="公历",
                       bg="#f5f5f5", font=("楷体", 10)).pack(side=tk.LEFT, padx=8)
        tk.Radiobutton(cal_row, text="农历", variable=self.var_cal_type, value="农历",
                       bg="#f5f5f5", font=("楷体", 10)).pack(side=tk.LEFT, padx=8)

        type_frame = tk.LabelFrame(self, text=" 类型 ", bg="#f5f5f5", font=("宋体", 10, "bold"))
        type_frame.pack(fill=tk.X, **pad)
        type_row = tk.Frame(type_frame, bg="#f5f5f5")
        type_row.pack(fill=tk.X, padx=6, pady=6)
        ttk.Combobox(type_row, textvariable=self.var_type, values=U.EVENT_TYPES,
                     state="readonly", width=18).pack(side=tk.LEFT)

        tk.Checkbutton(type_row, text="按年重复", variable=self.var_repeat,
                       bg="#f5f5f5", font=("楷体", 10)).pack(side=tk.LEFT, padx=12)
        tk.Checkbutton(type_row, text="常驻看板显示", variable=self.var_pin_board,
                       bg="#f5f5f5", font=("楷体", 10)).pack(side=tk.LEFT, padx=10)

        title_frame = tk.LabelFrame(self, text=" 标题 ", bg="#f5f5f5",
                                    font=("宋体", 10, "bold"))
        title_frame.pack(fill=tk.X, **pad)
        tk.Entry(title_frame, textvariable=self.var_title, width=40,
                 font=("楷体", 10)).pack(fill=tk.X, padx=6, pady=6)

        detail_frame = tk.LabelFrame(self, text=" 具体事由（可空） ", bg="#f5f5f5",
                                     font=("宋体", 10, "bold"))
        detail_frame.pack(fill=tk.BOTH, expand=True, **pad)
        self.detail_text = tk.Text(detail_frame, height=6, wrap=tk.WORD,
                                   font=("楷体", 10))
        self.detail_text.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        btn_frame = tk.Frame(self, bg="#f5f5f5")
        btn_frame.pack(fill=tk.X, padx=10, pady=8)

        if self.event:
            tk.Button(btn_frame, text="删除", fg="#d32f2f",
                      command=self._on_delete).pack(side=tk.LEFT)
        tk.Button(btn_frame, text="取消", command=self._on_cancel).pack(side=tk.RIGHT, padx=4)
        tk.Button(btn_frame, text="保存", command=self._on_save).pack(side=tk.RIGHT)

        self.var_type.trace_add("write", self._on_type_changed)

    def _on_type_changed(self, *args):
        if self.var_type.get() == "生日":
            self.var_repeat.set(True)
            self.var_pin_board.set(True)

    def _load_event(self):
        if self.event and self.event.get("detail"):
            self.detail_text.insert("1.0", self.event["detail"])

    def _on_cancel(self):
        self.result = None
        self.destroy()

    def _on_delete(self):
        if self.event and messagebox.askyesno("确认删除", "确定删除这条记录吗？", parent=self):
            self.result = "DELETED"
            self.destroy()

    def _validate_and_collect(self):
        y, m, d = self.var_year.get(), self.var_month.get(), self.var_day.get()
        cal_type = self.var_cal_type.get()
        date_str = f"{y}-{m}-{d}"

        try:
            U.parse_date_str(date_str, cal_type)
        except Exception as e:
            msg = str(e)
            if cal_type == "农历":
                messagebox.showerror("输入错误", f"农历日期不合法：{msg}\n请检查是否闰月或该月无此日。", parent=self)
            else:
                messagebox.showerror("输入错误", f"请输入正确的日期格式，例如: 2027-10-01\n({msg})", parent=self)
            return None

        title = self.var_title.get().strip()
        if not title:
            messagebox.showerror("输入错误", "请填写标题。", parent=self)
            return None

        return {
            "date_str": date_str,
            "calendar_type": cal_type,
            "type": self.var_type.get(),
            "title": title,
            "detail": self.detail_text.get("1.0", tk.END).strip(),
            "repeat_yearly": self.var_repeat.get(),
            "pin_to_board": self.var_pin_board.get(),
        }

    def _on_save(self):
        payload = self._validate_and_collect()
        if not payload:
            return
        self.result = payload
        self.destroy()

    # ==================== 日程管理窗口 ====================

class EventManagerDialog(tk.Toplevel):
    """
    管理所有用户记录：查看、编辑、删除
    关闭后可通过 on_changed 回调通知主窗口刷新
    """

    def __init__(self, parent, on_changed=None):
        super().__init__(parent)
        self.parent = parent
        self.on_changed = on_changed
        self.changed = False

        self.title("日程管理")
        self.geometry("560x420")
        self.configure(bg="#f5f5f5")
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self._refresh_list()

    def _build_ui(self):
        top = tk.Frame(self, bg="#f5f5f5")
        top.pack(fill=tk.X, padx=10, pady=8)
        tk.Label(top, text="已保存的日程 / 生日 / 纪念日", bg="#f5f5f5",
                 font=("宋体", 10, "bold")).pack(side=tk.LEFT)
        tk.Button(top, text="关闭", command=self._on_close).pack(side=tk.RIGHT)

        list_frame = tk.Frame(self, bg="#f5f5f5")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        self.listbox = tk.Listbox(list_frame, font=("楷体", 10),
                                  selectmode=tk.SINGLE, activestyle="dotbox")
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        sb = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.listbox.yview)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.configure(yscrollcommand=sb.set)

        self.listbox.bind("<Double-Button-1>", lambda e: self._on_edit())

        btn_row = tk.Frame(self, bg="#f5f5f5")
        btn_row.pack(fill=tk.X, padx=10, pady=8)

        tk.Button(btn_row, text="编辑", command=self._on_edit).pack(side=tk.LEFT)
        tk.Button(btn_row, text="删除", fg="#d32f2f", command=self._on_delete).pack(side=tk.LEFT, padx=8)
        tk.Button(btn_row, text="刷新", command=self._refresh_list).pack(side=tk.LEFT)

        self._events = []

    def _refresh_list(self):
        self.listbox.delete(0, tk.END)
        self._events = U.load_events()
        for ev in self._events:
            utype = ev.get("type", "日程")
            cal = ev.get("calendar_type", "公历")
            y = ev.get("year", "")
            m = ev.get("month", "")
            d = ev.get("day", "")
            title = ev.get("title", "") or "未命名"
            repeat = "每年重复" if ev.get("repeat_yearly") else "单次"
            line = f"【{utype}】{title}  |  {cal} {y}-{m}-{d}  |  {repeat}"
            self.listbox.insert(tk.END, line)

    def _selected_event(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("提示", "请先选择一条记录。", parent=self)
            return None
        idx = sel[0]
        if idx >= len(self._events):
            return None
        return self._events[idx]

    def _on_edit(self):
        ev = self._selected_event()
        if not ev:
            return
        default_date = date.today()
        try:
            default_date = date(int(ev["year"]), int(ev["month"]), int(ev["day"]))
        except Exception:
            pass
        dlg = EventDialog(self, default_date, event=ev)
        self.wait_window(dlg)
        if dlg.result == "DELETED":
            U.delete_event(ev["id"])
            self.changed = True
            self._refresh_list()
        elif isinstance(dlg.result, dict):
            U.update_event(ev["id"], dlg.result)
            self.changed = True
            self._refresh_list()

    def _on_delete(self):
        ev = self._selected_event()
        if not ev:
            return
        if messagebox.askyesno("确认删除", f"确定删除「{ev.get('title', '')}」吗？", parent=self):
            U.delete_event(ev["id"])
            self.changed = True
            self._refresh_list()

    def _on_close(self):
        if self.changed and callable(self.on_changed):
            self.on_changed()
        self.destroy()