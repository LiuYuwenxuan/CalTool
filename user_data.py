# user_data.py
"""用户自定义日程/生日/纪念日数据层（不依赖 Tkinter）"""

import json
import os
import sys
import uuid
from datetime import date, datetime
from pathlib import Path

from borax.calendars.lunardate import LunarDate

# ==================== 配置 ====================

# 可选类型
EVENT_TYPES = ["纪念日", "生日", "重要提醒", "日程", "自定义"]

# 持久化路径：优先 %APPDATA%/CalTool，失败则退回程序目录
def _get_data_path() -> Path:
    # 开发环境：项目目录
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parent / "user_events.json"

    # 打包后：优先 exe 所在目录
    exe_dir = Path(sys.executable).resolve().parent
    candidate = exe_dir / "user_events.json"
    try:
        exe_dir.mkdir(parents=True, exist_ok=True)
        candidate.touch(exist_ok=True)
        return candidate
    except Exception:
        pass

    # 回退到 AppData
    appdata = os.getenv("APPDATA")
    if appdata:
        d = Path(appdata) / "CalTool"
        d.mkdir(parents=True, exist_ok=True)
        return d / "user_events.json"

    return Path(__file__).resolve().parent / "user_events.json"

DATA_PATH = _get_data_path()


# ==================== 基础读写 ====================

def load_events() -> list:
    """读取全部用户记录，文件不存在或损坏时返回空列表"""
    if not DATA_PATH.exists():
        return []
    try:
        with DATA_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        return []
    except Exception:
        return []

def _normalize_event(ev: dict) -> dict:
    if "pin_to_board" not in ev:
        ev["pin_to_board"] = (ev.get("type") == "生日")
    return ev

def load_events() -> list:
    """读取全部用户记录，文件不存在或损坏时返回空列表"""
    if not DATA_PATH.exists():
        return []
    try:
        with DATA_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [_normalize_event(ev) for ev in data if isinstance(ev, dict)]
        return []
    except Exception:
        return []

def save_events(events: list) -> None:
    """保存全部用户记录"""
    try:
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        with DATA_PATH.open("w", encoding="utf-8") as f:
            json.dump(events, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[user_data] save_events failed: {e}")


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ==================== 日期解析与校验 ====================

def parse_date_str(s: str, calendar_type: str = "公历"):
    """
    解析 YYYY-M-D / YYYY-MM-DD
    公历返回 date；农历返回 dict（含 solar_date）
    失败抛出 ValueError
    """
    parts = [int(x) for x in str(s).strip().split("-")]
    if len(parts) != 3:
        raise ValueError("日期格式错误")
    y, m, d = parts
    if calendar_type == "农历":
        if not (1 <= m <= 12 and 1 <= d <= 30):
            raise ValueError("农历日期不合法")
        try:
            lunar = LunarDate(y, m, d)
            solar = lunar.to_solar_date()
            return {
                "calendar_type": "lunar",
                "year": y, "month": m, "day": d,
                "is_leap_month": False,
                "solar_date": solar,
            }
        except Exception as e:
            raise ValueError(f"农历日期不存在或暂不支持：{e}")
    else:
        try:
            dt = date(y, m, d)
            return {
                "calendar_type": "solar",
                "year": y, "month": m, "day": d,
                "is_leap_month": False,
                "solar_date": dt,
            }
        except Exception as e:
            raise ValueError(f"公历日期不合法：{e}")


# ==================== 生命周期：自动推导起点 ====================

def auto_start_date(record: dict) -> date:
    """根据记录自身的年月日（公历或农历）推导起点公历日期"""
    if record.get("calendar_type") == "lunar":
        try:
            return LunarDate(
                int(record["year"]),
                int(record["month"]),
                int(record["day"])
            ).to_solar_date()
        except Exception:
            return date(int(record["year"]), 1, 1)
    else:
        try:
            return date(int(record["year"]), int(record["month"]), int(record["day"]))
        except Exception:
            return date(int(record["year"]), 1, 1)


# ==================== 生日计算 ====================

def _next_solar_birthday(birth_month: int, birth_day: int, today: date) -> date:
    """公历生日：下一次生日（2/29 平年回退 2/28）"""
    y = today.year
    try:
        cand = date(y, birth_month, birth_day)
    except ValueError:
        cand = date(y, birth_month, birth_day - 1)
    if cand < today:
        y += 1
        try:
            cand = date(y, birth_month, birth_day)
        except ValueError:
            cand = date(y, birth_month, birth_day - 1)
    return cand


def _next_lunar_birthday(lunar_month: int, lunar_day: int,
                         is_leap: bool, today: date):
    """农历生日：下一次生日（返回农历年和对应公历日期）"""
    today_lunar = LunarDate.from_solar_date(today.year, today.month, today.day)
    ly = today_lunar.year

    def build(year):
        return LunarDate(year, lunar_month, lunar_day).to_solar_date()

    try:
        cand = build(ly)
    except Exception:
        cand = None

    if cand is None or cand < today:
        ly += 1
        cand = build(ly)
    return ly, cand


def calc_birthday_info(record: dict, today: date) -> dict:
    if record.get("calendar_type") == "农历":
        ly, next_solar = _next_lunar_birthday(
            record["month"], record["day"],
            record.get("is_leap_month", False), today
        )
        birth_year = record.get("year", ly)
        age = ly - birth_year
        label = f"农历{record['month']}月{record['day']}日"
    else:
        next_solar = _next_solar_birthday(record["month"], record["day"], today)
        birth_year = record.get("year", next_solar.year)
        age = next_solar.year - birth_year
        label = f"{record['month']}月{record['day']}日"
    days = (next_solar - today).days
    return {"days": days, "next_solar": next_solar, "age": age, "label": label}


# ==================== CRUD ====================

def add_event(payload: dict) -> dict:
    events = load_events()
    rec = {
        "id": str(uuid.uuid4()),
        "type": payload.get("type", "日程"),
        "calendar_type": payload.get("calendar_type", "公历"),
        "title": payload.get("title", "").strip(),
        "detail": payload.get("detail", "").strip(),
        "repeat_yearly": bool(payload.get("repeat_yearly", False)),
        "created_at": _now_str(),
        "pin_to_board": bool(payload.get("pin_to_board", payload.get("type") == "生日")),
    }
    parsed = parse_date_str(payload["date_str"], rec["calendar_type"])
    rec.update({
        "year": parsed["year"],
        "month": parsed["month"],
        "day": parsed["day"],
        "is_leap_month": parsed["is_leap_month"],
        "solar_date": parsed["solar_date"].isoformat(),
    })
    rec["start_date"] = auto_start_date(rec).isoformat()
    events.append(rec)
    save_events(events)
    return rec

def update_event(event_id: str, payload: dict) -> bool:
    events = load_events()
    for i, ev in enumerate(events):
        if ev.get("id") == event_id:
            ev["type"] = payload.get("type", ev.get("type"))
            ev["calendar_type"] = payload.get("calendar_type", ev.get("calendar_type"))
            ev["title"] = payload.get("title", "").strip()
            ev["detail"] = payload.get("detail", "").strip()
            ev["repeat_yearly"] = bool(payload.get("repeat_yearly", ev.get("repeat_yearly", False)))
            ev["pin_to_board"] = bool(payload.get("pin_to_board", ev.get("pin_to_board", ev.get("type") == "生日")))
            parsed = parse_date_str(payload["date_str"], ev["calendar_type"])
            ev.update({
                "year": parsed["year"],
                "month": parsed["month"],
                "day": parsed["day"],
                "is_leap_month": parsed["is_leap_month"],
                "solar_date": parsed["solar_date"].isoformat(),
            })
            ev["start_date"] = auto_start_date(ev).isoformat()
            events[i] = ev
            save_events(events)
            return True
    return False


def delete_event(event_id: str) -> bool:
    events = load_events()
    new_events = [e for e in events if e.get("id") != event_id]
    if len(new_events) == len(events):
        return False
    save_events(new_events)
    return True


# ==================== 生命周期与查询 ====================

def event_matches_date(ev: dict, target: date, for_cell: bool = False) -> bool:
    """
    判断记录是否落在 target 这一天：
    - 农历记录：每年把农历(月,日)换算成当年公历日期再匹配，而不是用出生年的 solar_date 月日
    - 公历记录：按公历(月,日)匹配
    - for_cell=True：target 必须 >= 记录起始公历日
    """
    # 起点公历日期
    try:
        start_solar = date.fromisoformat(ev.get("solar_date", ""))
    except Exception:
        start_solar = auto_start_date(ev)

    if for_cell and target < start_solar:
        return False

    repeat = bool(ev.get("repeat_yearly", False))
    cal_type = ev.get("calendar_type", "公历")
    m = int(ev.get("month", 0))
    d = int(ev.get("day", 0))
    y0 = int(ev.get("year", target.year))

    if cal_type == "农历":
        # 目标年份必须不早于录入农历年
        if target.year < y0:
            return False
        try:
            lunar_target = LunarDate.from_solar_date(target.year, target.month, target.day)
            if lunar_target.month == m and lunar_target.day == d:
                if repeat:
                    return True
                return target.year == y0
            return False
        except Exception:
            return False
    else:
        if target.month == m and target.day == d:
            if repeat:
                return True
            return target.year == y0
        return False

def get_events_for_date(target: date, for_cell: bool = False) -> list:
    return [ev for ev in load_events() if event_matches_date(ev, target, for_cell=for_cell)]

def get_all_events_sorted() -> list:
    return load_events()