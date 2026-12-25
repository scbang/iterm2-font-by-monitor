#!/usr/bin/env python3
import asyncio, subprocess, json, os, sys, time
import iterm2

__version__ = "1.2.0"

# 자기 자신 파일이 바뀌면 재시작(execv). 외부 실행은 iterm2 패키지/쿠키 못 찾음 →
# iTerm2가 띄운 이 프로세스가 env 물려받아 재접속하는 게 유일하게 신뢰됨.
# 수동 재시작 = 이 파일을 touch.
_SELF = os.path.realpath(__file__)
_MTIME = os.path.getmtime(_SELF)

# iTerm2 Scripts Console는 메모리에만 있어 파일로 못 읽음 → 로그 파일에도 기록
_LOG = os.path.splitext(_SELF)[0] + ".log"
def log(msg):
    print(msg)
    try:
        with open(_LOG, "a") as f:
            f.write(msg + "\n")
    except Exception:
        pass

# {"default": 13, "sizes": {"모니터 이름": 크기}}. 파일이 없으면 전부 해상도로 정한다.
# 같은 이름의 모니터가 2대면 키는 "이름#디스플레이ID" 다(로그에 찍힌다).
CONFIG = os.path.expanduser("~/.config/iterm2-font-by-monitor.json")

def _mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None

def _read(path):
    try:
        with open(path) as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("not an object")
        return data, None
    except FileNotFoundError:
        return {}, None
    except (OSError, ValueError) as e:
        return {}, e

def system_language():
    try:
        out = subprocess.check_output(["defaults", "read", "-g", "AppleLanguages"], timeout=5).decode()
    except (OSError, subprocess.SubprocessError):
        return "en"
    first = out.split('"')[1:2] or [out.strip("() \n")]
    return "ko" if first[0].startswith("ko") else "en"

def load_language(path):
    value = _read(path)[0].get("language")
    return value if value in ("ko", "en") else system_language()

LANGUAGE = load_language(CONFIG)

def t(ko, en):
    return ko if LANGUAGE == "ko" else en

def load_config(path):
    data, error = _read(path)
    if error is None:
        try:
            sizes = {str(k): int(v) for k, v in data.get("sizes", {}).items()}
            return int(data.get("default", 13)), sizes
        except (ValueError, TypeError, AttributeError) as e:
            error = e
    log(t(f"설정 파일을 읽지 못해 기본값을 쓴다: {error}", f"Could not read the settings file, using defaults: {error}"))
    return 13, {}

def update_config(path, change):
    # 읽을 수 없는 설정 파일은 덮어쓰지 않고 예외로 알린다.
    data, error = _read(path)
    if error is not None:
        raise error
    change(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)

def save_size(path, key, size):
    update_config(path, lambda data: data.setdefault("sizes", {}).__setitem__(key, size))

def save_language(path, language):
    update_config(path, lambda data: data.__setitem__("language", language))

_CONFIG_MTIME = _mtime(CONFIG)
DEFAULT, SIZES = load_config(CONFIG)

def suggest_size(w, h):
    # NSScreen 폭(points, Retina 스케일 반영값)으로 대충 산출. 물리크기·DPI는 모르니
    # 근사일 뿐이다. 다르게 쓰려면 설정 파일에 지정한다.
    w = max(w, h)  # 세로/회전 모니터 대비 긴 변 기준
    if w >= 3840:  # 4K
        return 16
    if w >= 2560:  # QHD/UWQHD
        return 15
    if w >= 1920:  # FHD·대형
        return 14
    return DEFAULT  # 소형·노트북

# macOS 기본 내장 JXA(ObjC 브리지)로 NSScreen 목록 (Cocoa 좌표, iTerm frame과 동일계)
# — /usr/bin/python3엔 pyobjc 없어서 AppKit import 불가 → JXA 사용
# 각 원소: [x, y, w, h, 모니터이름, 디스플레이ID]
SCREEN_DUMP = r'''
ObjC.import("AppKit");
var out = [], scr = $.NSScreen.screens;
for (var i = 0; i < scr.count; i++) {
  var s = scr.objectAtIndex(i), f = s.frame;
  var name = ObjC.unwrap(s.localizedName);
  var id = ObjC.unwrap(s.deviceDescription.objectForKey($("NSScreenNumber")));
  out.push([f.origin.x, f.origin.y, f.size.width, f.size.height, name, id]);
}
JSON.stringify(out);
'''

def _key(name, sid, scr_list):
    # 동일 이름 여러 대면 ID로 구분
    dup = sum(1 for e in scr_list if e[4] == name) > 1
    return f"{name}#{sid}" if dup else name

def _log_roster(scr_list):
    log(t("=== 현재 모니터 (아래 따옴표 안이 설정 파일의 키) ===", "=== Monitors (the quoted names are the keys for the settings file) ==="))
    for x, y, w, h, name, sid in scr_list:
        log(f'  "{_key(name, sid, scr_list)}"  ({int(w)}x{int(h)})')

# osascript 는 부를 때마다 WindowServer Mach 포트를 하나 남기고, 가득 차면 강제 로그아웃된다.
# 확인: `top -l 1 -pid $(pgrep -x WindowServer) -stats ports` 를 수백 회 호출 전후로 비교한다.
REFRESH_SEC = 60
FORCE_MIN_SEC = 10
_cache = {"screens": [], "at": None, "sig": None, "missed": set()}
def screens(force=False):
    # REFRESH_SEC 캐시. force=True(캐시에 없는 화면)는 FORCE_MIN_SEC 까지 앞당긴다
    now = time.monotonic()
    age = None if _cache["at"] is None else now - _cache["at"]
    if age is None or age >= (FORCE_MIN_SEC if force else REFRESH_SEC):
        _cache["at"] = now                       # 실패해도 다음 주기까지 기다린다
        raw = subprocess.check_output(
            ["osascript", "-l", "JavaScript", "-e", SCREEN_DUMP], timeout=5).decode()
        new = json.loads(raw)
        sig = tuple(sorted(e[5] for e in new))   # 디스플레이ID 집합
        if sig != _cache["sig"]:                 # 구성 바뀜(또는 첫 실행) → 키 목록 출력
            _cache["sig"] = sig
            _log_roster(new)
        if new != _cache["screens"]:
            _cache["missed"].clear()
        _cache["screens"] = new
    return _cache["screens"]

def _match(frame, scr_list):
    cx = frame.origin.x + frame.size.width / 2
    cy = frame.origin.y + frame.size.height / 2
    for x, y, w, h, name, sid in scr_list:
        if x <= cx < x + w and y <= cy < y + h:
            return name, sid
    return None

def key_for(frame):
    scr_list = screens()
    m = _match(frame, scr_list)
    spot = (frame.origin.x, frame.origin.y, frame.size.width, frame.size.height)
    if m is None and spot not in _cache["missed"]:   # 모니터가 바뀐 것일 수 있다
        at = _cache["at"]
        scr_list = screens(force=True)
        m = _match(frame, scr_list)
        if m is None and _cache["at"] != at:         # 새로 조회해도 화면 밖 → 같은 자리는 다시 앞당기지 않는다
            _cache["missed"].add(spot)
    if m is None:
        return None
    return _key(m[0], m[1], scr_list)

def size_for(key):
    if key in SIZES:                   # 수동 지정 우선
        return SIZES[key], False
    scr = screens()                    # 미등록 → 해상도로 자동 제안
    for x, y, w, h, name, sid in scr:
        if _key(name, sid, scr) == key:
            return suggest_size(w, h), True
    return DEFAULT, True

async def apply(session, size):
    profile = await session.async_get_profile()
    family = profile.normal_font.rsplit(" ", 1)[0]  # 패밀리 유지, 크기만 교체
    p = iterm2.LocalWriteOnlyProfile()
    p.set_normal_font(f"{family} {size}")
    await session.async_set_profile_properties(p)

async def bounded(call):
    # 연결이 끊기면 응답이 영영 안 와서, 기다리다 멈춘 프로세스가 iTerm 이 죽은 뒤에도 남는다
    try:
        await asyncio.wait_for(call, 10)
        return True
    except asyncio.TimeoutError:
        log(t("iTerm 응답 없음(10초)", "No response from iTerm2 for 10 seconds"))
        return False

async def register_menu(connection, app):
    @iterm2.ContextMenuProviderRPC
    async def save_font_size_for_monitor(session_id=iterm2.Reference("id")):
        try:
            session = app.get_session_by_id(session_id)
            window, _ = app.get_window_and_tab_for_session(session)
            key = key_for(await window.async_get_frame())
            if key is None:
                raise ValueError(t("창이 어느 모니터에 있는지 알 수 없다", "cannot tell which monitor the window is on"))
            font = (await session.async_get_profile()).normal_font
            size = round(float(font.rsplit(" ", 1)[1]))
            save_size(CONFIG, key, size)         # 설정 변경을 감지한 본 루프가 다시 시작해 적용한다
            log(t(f'저장: "{key}" = {size}', f'Saved: "{key}" = {size}'))
        except Exception as e:
            log(t(f"글꼴 크기를 저장하지 못했다: {e!r}", f"Could not save the font size: {e!r}"))

    await save_font_size_for_monitor.async_register(
        connection, t("이 모니터의 글꼴 크기로 저장", "Save Font Size for This Monitor"),
        "io.github.scbang.font-by-monitor.save")

    @iterm2.ContextMenuProviderRPC
    async def switch_font_script_language(session_id=iterm2.Reference("id")):
        try:
            save_language(CONFIG, t("en", "ko"))
        except Exception as e:
            log(t(f"언어를 바꾸지 못했다: {e!r}", f"Could not change the language: {e!r}"))

    # 지금 언어를 못 읽는 사람이 고르는 메뉴라 바꿀 언어로 적는다.
    await switch_font_script_language.async_register(
        connection, t("Font by Monitor: Switch to English", "모니터별 글꼴: 한국어로 바꾸기"),
        "io.github.scbang.font-by-monitor.language")

async def main(connection):
    app = await iterm2.async_get_app(connection)
    await register_menu(connection, app)
    # session_id -> 마지막 적용 모니터 키. 창이 아닌 pane(세션) 단위로 추적해야
    # pane을 다른 창(=다른 모니터)으로 드래그해 옮겨도 재적용된다.
    # (창 단위로 추적하면 목적지 창의 모니터 key가 그대로라 이사온 pane이 옛 폰트 유지)
    last = {}
    warned = set()   # 미등록 모니터 key 중복 경고 방지
    open(_LOG, "w").close()                      # 시작 시 로그 비움
    log(f"font_by_monitor {__version__}")
    last_clear = time.monotonic()
    while True:
        if os.path.getmtime(_SELF) != _MTIME or _mtime(CONFIG) != _CONFIG_MTIME:   # 파일 바뀌면 재시작
            log(t("파일 변경 감지 → 재시작", "File changed, restarting"))
            os.execv(sys.executable, [sys.executable] + sys.argv)
        if time.monotonic() - last_clear > 3600:  # 1시간마다 로그 비움(무한 누적 방지)
            open(_LOG, "w").close()
            last_clear = time.monotonic()
            _cache["sig"] = None                  # 비운 뒤 현재 모니터 roster 다시 찍히게
        if connection.websocket.close_code is not None:
            log(t("iTerm 연결 끊김 → 종료", "Disconnected from iTerm2, exiting"))          # iTerm 이 다시 뜨면 AutoLaunch 가 새로 띄운다
            os._exit(0)
        seen = set()
        for win in app.terminal_windows:
            try:
                frame = await asyncio.wait_for(win.async_get_frame(), 10)
                key = key_for(frame)
            except Exception:
                key = None
            if not key:
                continue
            size, suggested = size_for(key)
            if suggested and key not in warned:
                warned.add(key)
                log(t(f'[새 모니터] "{key}" -> 해상도 기반 폰트 {size} 자동 적용. 바꾸려면 설정 파일에 이 키를 추가.',
                      f'[New monitor] "{key}" -> font size {size} from its resolution. Add this key to the settings file to change it.'))
            applied = False
            for tab in win.tabs:                # 창의 모든 탭·pane을 각각 추적
                for session in tab.sessions:
                    sid = session.session_id
                    seen.add(sid)
                    if last.get(sid) == key:
                        continue
                    last[sid] = key
                    if not await bounded(apply(session, size)):
                        last.pop(sid, None)     # 다음 바퀴에 다시 적용
                        continue
                    applied = True
            if applied:                         # 폰트 변경 시 iTerm이 창을 grid 유지하려 rescale함
                await bounded(win.async_set_frame(frame))  # → 원래 픽셀 크기 복원(행×열만 리플로우)
        for sid in [s for s in last if s not in seen]:  # 닫힌 pane 정리
            del last[sid]
        await asyncio.sleep(1.5)

iterm2.run_forever(main)
