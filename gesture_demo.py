"""
多多专属 · 摄像头手势无鼠标桌面控制器 (v1.3 网易叭哥说点按+翻译升级版)
================================================================
修复与升级：
  - 全部快捷键使用 Windows 原生 SendInput + 真实硬件扫描码 (ScanCode)，
    精准触发 网易叭哥说 Right Alt (0xE038)、Right Shift (0x36) 与 Ctrl+Tab！
  - 默认采用「点按切换 (TOGGLE)」模式，适配网易叭哥说语音与翻译切换：
    * 单手食指 ☝️      -> 点按 Right Alt 开始说话
    * 拇指点赞 👍      -> 再点按一次 Right Alt 结束说话（仅文字上屏，不按回车）
    * 双手食指 ☝️+☝️   -> 点按 Right Shift + Right Alt 开始翻译；
                          翻译中再次双手食指 -> 单按一次 Right Alt 结束翻译！
  - 摄像头窗口默认置顶 (Always On Top)，点击目标窗口后焦点稳稳留在目标窗口里。

手势映射一览：
  1. ☝️ 单手食指 (1指)       -> 点按 Right Alt 开始说话（手可放下）
  2. 👍 拇指点赞             -> 再按一次 Right Alt 结束说话/翻译（不按回车）
  3. ☝️☝️ 双手食指 (1+1)    -> 开始翻译 (RShift+RAlt)；翻译中再次比出则单按 Right Alt 结束
  4. ✌️ 单手剪刀手 (2指)     -> Alt + Tab 切窗口（举着连切，放下手停住）
  5. 🖐️ 五指张开 (5指)      -> Ctrl + Tab 切命令行 / 浏览器标签页
  6. 👌 OK 手势              -> 万能确认/回车键：
                                * 切窗口中     -> 松开 Alt 选中窗口
                                * 说话/翻译中  -> 点按 Right Alt 结束 + 0.45s 后按 Enter 发送
                                * 空闲时       -> 直接按 Enter 回车键
  7. ✊ 握拳                 -> 万能取消键（取消切屏 / 结束说话或翻译不按回车）
"""

import ctypes
from ctypes import wintypes
import math
import time
import cv2
import mediapipe as mp

# ================= Windows SendInput 硬件扫描码按键引擎 =================
user32 = ctypes.windll.user32

INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

VK_TAB = 0x09
VK_RETURN = 0x0D
VK_CONTROL = 0x11
VK_RSHIFT = 0xA1     # Right Shift (网易叭哥说翻译组合键)
VK_LMENU = 0xA4      # Left Alt
VK_RMENU = 0xA5      # Right Alt (网易叭哥说)
VK_ESCAPE = 0x1B

# 真实 PS/2 硬件扫描码（网易叭哥说/终端/浏览器底层钩子必须校验扫描码）
SCAN_CODES = {
    VK_TAB: 0x0F,
    VK_RETURN: 0x1C,
    VK_CONTROL: 0x1D,
    VK_RSHIFT: 0x36,
    VK_LMENU: 0x38,
    VK_RMENU: 0x38,
    VK_ESCAPE: 0x01,
}

ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", _INPUT_UNION)]


def _send_key(vk: int, is_up: bool = False, extended: bool = False):
    scan = SCAN_CODES.get(vk, user32.MapVirtualKeyW(vk, 0))
    flags = 0
    if extended:
        flags |= KEYEVENTF_EXTENDEDKEY
    if is_up:
        flags |= KEYEVENTF_KEYUP
    inp = INPUT(
        type=INPUT_KEYBOARD,
        union=_INPUT_UNION(
            ki=KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=0)
        ),
    )
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def key_down(vk: int, extended: bool = False):
    _send_key(vk, is_up=False, extended=extended)


def key_up(vk: int, extended: bool = False):
    _send_key(vk, is_up=True, extended=extended)


def tap_key(vk: int, extended: bool = False, hold_sec: float = 0.05):
    key_down(vk, extended=extended)
    time.sleep(hold_sec)
    key_up(vk, extended=extended)


def trigger_ctrl_tab():
    """切换命令行 / 浏览器 / IDE 标签页：Ctrl + Tab"""
    key_down(VK_CONTROL)
    time.sleep(0.03)
    tap_key(VK_TAB, hold_sec=0.05)
    time.sleep(0.03)
    key_up(VK_CONTROL)


def trigger_rshift_ralt():
    """网易叭哥说翻译快捷键：Right Shift + Right Alt"""
    key_down(VK_RSHIFT)
    time.sleep(0.04)
    key_down(VK_RMENU, extended=True)
    time.sleep(0.06)
    key_up(VK_RMENU, extended=True)
    time.sleep(0.04)
    key_up(VK_RSHIFT)


# ================= 手势识别逻辑 =================
def dist2d(a, b) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def classify_hand_gesture(lm) -> str:
    palm_size = max(dist2d(lm[0], lm[9]), 1e-4)

    def is_finger_up(tip_idx, pip_idx):
        return (lm[tip_idx].y < lm[pip_idx].y - 0.015) and (
            dist2d(lm[tip_idx], lm[0]) > dist2d(lm[pip_idx], lm[0]) * 1.04
        )

    def is_finger_folded(tip_idx, pip_idx):
        return (lm[tip_idx].y > lm[pip_idx].y - 0.01) or (
            dist2d(lm[tip_idx], lm[0]) < dist2d(lm[pip_idx], lm[0]) * 1.05
        )

    index_up = is_finger_up(8, 6)
    middle_up = is_finger_up(12, 10)
    ring_up = is_finger_up(16, 14)
    pinky_up = is_finger_up(20, 18)

    index_folded = is_finger_folded(8, 6)
    middle_folded = is_finger_folded(12, 10)
    ring_folded = is_finger_folded(16, 14)
    pinky_folded = is_finger_folded(20, 18)

    pinch_ratio = dist2d(lm[4], lm[8]) / palm_size

    # 1. OK 手势：拇指尖(4)和食指尖(8)捏合，中指 + 无名指(或小指)伸直
    if pinch_ratio < 0.38 and middle_up and (ring_up or pinky_up):
        return "OK"

    # 2. 五指张开（放宽：只要未捏成 OK 且四指全伸直即触发）
    if index_up and middle_up and ring_up and pinky_up:
        return "OPEN_PALM"

    # 3. 仅食指伸出（1 指）
    if index_up and middle_folded and ring_folded and pinky_folded:
        return "INDEX_UP"

    # 4. 剪刀手（2 指）
    if index_up and middle_up and ring_folded and pinky_folded:
        return "VICTORY"

    # 5. 拇指点赞（四指收拢，大拇指明显伸直且向上抬起、远离食指）
    thumb_extended = (
        dist2d(lm[4], lm[2]) > dist2d(lm[3], lm[2]) * 1.15
        and dist2d(lm[4], lm[5]) > palm_size * 0.55
        and dist2d(lm[4], lm[6]) > palm_size * 0.50
    )
    thumb_up = thumb_extended and (lm[4].y < lm[3].y - 0.012) and (lm[4].y < lm[5].y)
    if index_folded and middle_folded and ring_folded and pinky_folded and thumb_up:
        return "THUMB_UP"

    # 6. 握拳
    if index_folded and middle_folded and ring_folded and pinky_folded:
        return "FIST"

    return "NONE"


# ================= 主程序 =================
def main():
    print("=" * 68)
    print("  多多无鼠标桌面控制器 v1.3 已启动！（SendInput 硬件扫描码 + 置顶小窗）")
    print("  ⚠️ 提示：启动后请点一下你要操作的命令行/浏览器窗口，让焦点落在目标窗口！")
    print("  ☝️ 单手食指 (1指)    -> 点按 Right Alt 开始说话（手可放下）")
    print("  👍 拇指点赞          -> 再按一次 Right Alt 结束说话/翻译（不按回车）")
    print("  ☝️☝️ 双手食指 (1+1) -> 点按 RShift+RAlt 开始翻译；再次比出单按 RAlt 结束")
    print("  ✌️ 单手剪刀手 (2指)  -> Alt+Tab 切窗口（举着连切，放下手停住）")
    print("  🖐️ 五指张开 (5指)   -> Ctrl+Tab 切命令行/浏览器标签页")
    print("  👌 OK 手势           -> 确认选中 / 结束说话并按 Enter / 直接按 Enter")
    print("  ✊ 握拳              -> 取消切屏 / 取消说话或翻译（不按回车）")
    print("  [M] 切换 TOGGLE/HOLD | [Space] 暂停 | [Q] 安全退出")
    print("=" * 68)

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] 无法打开摄像头！请检查摄像头是否被其他软件占用。")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils

    hands = mp_hands.Hands(
        max_num_hands=2,
        model_complexity=0,
        min_detection_confidence=0.65,
        min_tracking_confidence=0.6,
    )

    win_name = "Duoduo Gesture v1.3 (Click target window first!)"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, 480, 360)
    cv2.setWindowProperty(win_name, cv2.WND_PROP_TOPMOST, 1)  # 窗口始终置顶

    voice_mode = "TOGGLE"        # 默认点按切换 Right Alt；按 M 可切 HOLD
    is_speaking = False
    is_translating = False
    is_alt_tabbing = False
    paused = False

    stable_gesture = "NONE"
    stable_start = 0.0
    last_trigger_time = {
        "INDEX_UP": 0.0,
        "BOTH_INDEX_UP": 0.0,
        "THUMB_UP": 0.0,
        "OK": 0.0,
        "VICTORY": 0.0,
        "OPEN_PALM": 0.0,
        "FIST": 0.0,
    }
    COOLDOWNS = {
        "INDEX_UP": 1.0,
        "BOTH_INDEX_UP": 1.1,
        "THUMB_UP": 1.0,
        "OK": 0.9,
        "VICTORY": 0.85,
        "OPEN_PALM": 0.90,
        "FIST": 0.9,
    }
    HOLD_REQUIRED = {
        "INDEX_UP": 0.35,        # 略高于双手食指，防止抬起第二只手时单手抢跑
        "BOTH_INDEX_UP": 0.24,
        "THUMB_UP": 0.25,
        "OK": 0.24,
        "VICTORY": 0.24,
        "OPEN_PALM": 0.26,
        "FIST": 0.28,
    }

    status_banner = "READY! Click your browser/terminal so keys go there!"
    banner_until = time.time() + 4.0

    def set_banner(msg: str, duration: float = 1.8):
        nonlocal status_banner, banner_until
        status_banner = msg
        banner_until = time.time() + duration
        print(f"[{time.strftime('%H:%M:%S')}] {msg}")

    def start_speaking():
        nonlocal is_speaking
        if is_speaking or is_translating or is_alt_tabbing:
            return
        if voice_mode == "HOLD":
            key_down(VK_RMENU, extended=True)
        else:
            tap_key(VK_RMENU, extended=True, hold_sec=0.06)
        is_speaking = True
        set_banner(f"KEY SENT: Right Alt ({voice_mode}) -> MIC ON! (Thumb to stop)", 2.5)

    def stop_speaking(send_enter: bool = False):
        nonlocal is_speaking
        if is_speaking:
            if voice_mode == "HOLD":
                key_up(VK_RMENU, extended=True)
            else:
                tap_key(VK_RMENU, extended=True, hold_sec=0.06)
            is_speaking = False
            if send_enter:
                time.sleep(0.45)
                tap_key(VK_RETURN)
                set_banner("KEY SENT: Right Alt + ENTER!", 1.8)
            else:
                set_banner("KEY SENT: Right Alt -> MIC OFF!", 1.8)
        elif send_enter:
            tap_key(VK_RETURN)
            set_banner("KEY SENT: ENTER!", 1.3)

    def start_translation():
        nonlocal is_translating
        if is_alt_tabbing or is_translating:
            return
        if is_speaking:
            stop_speaking(send_enter=False)
            time.sleep(0.15)
        trigger_rshift_ralt()
        is_translating = True
        set_banner("KEY SENT: RShift + RAlt -> TRANSLATE ON! (2xIndex=Stop)", 2.5)

    def stop_translation(send_enter: bool = False):
        nonlocal is_translating
        if not is_translating:
            return
        tap_key(VK_RMENU, extended=True, hold_sec=0.06)
        is_translating = False
        if send_enter:
            time.sleep(0.45)
            tap_key(VK_RETURN)
            set_banner("KEY SENT: Right Alt + ENTER -> TRANSLATE OFF!", 1.8)
        else:
            set_banner("KEY SENT: Right Alt -> TRANSLATE OFF!", 1.8)

    def toggle_translation():
        if is_translating:
            stop_translation(send_enter=False)
        else:
            start_translation()

    def step_alt_tab():
        nonlocal is_alt_tabbing
        if is_speaking:
            stop_speaking(send_enter=False)
        if is_translating:
            stop_translation(send_enter=False)
        if not is_alt_tabbing:
            key_down(VK_LMENU)
            time.sleep(0.03)
            tap_key(VK_TAB, hold_sec=0.05)
            is_alt_tabbing = True
            set_banner("ALT+TAB OPEN! V=Next | OK=Select | Fist=Cancel", 2.5)
        else:
            tap_key(VK_TAB, hold_sec=0.05)
            set_banner("ALT+TAB -> NEXT WINDOW (OK to select)", 1.4)

    def confirm_alt_tab():
        nonlocal is_alt_tabbing
        if is_alt_tabbing:
            key_up(VK_LMENU)
            is_alt_tabbing = False
            set_banner("KEY SENT: Alt UP -> WINDOW SELECTED!", 1.6)

    def cancel_alt_tab():
        nonlocal is_alt_tabbing
        if is_alt_tabbing:
            tap_key(VK_ESCAPE, hold_sec=0.04)
            time.sleep(0.02)
            key_up(VK_LMENU)
            is_alt_tabbing = False
            set_banner("ALT+TAB CANCELLED", 1.4)

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.05)
                continue

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            now = time.time()

            current_gesture = "NONE"
            hand_res = hands.process(rgb)
            if hand_res.multi_hand_landmarks:
                gestures = []
                for hlm in hand_res.multi_hand_landmarks:
                    mp_draw.draw_landmarks(frame, hlm, mp_hands.HAND_CONNECTIONS)
                    gestures.append(classify_hand_gesture(hlm.landmark))

                if len(gestures) >= 2:
                    if gestures[0] == "INDEX_UP" and gestures[1] == "INDEX_UP":
                        current_gesture = "BOTH_INDEX_UP"
                    else:
                        # 画面里出现两只手但尚未同时摆好双食指时，抑制单手 INDEX_UP 防误触
                        non_index = [g for g in gestures if g not in ("NONE", "INDEX_UP")]
                        current_gesture = non_index[0] if non_index else "NONE"
                else:
                    current_gesture = gestures[0]

            if current_gesture != stable_gesture:
                stable_gesture = current_gesture
                stable_start = now

            if not paused and stable_gesture != "NONE":
                held = now - stable_start
                req = HOLD_REQUIRED.get(stable_gesture, 0.26)
                cd = COOLDOWNS.get(stable_gesture, 0.9)
                if held >= req and (now - last_trigger_time[stable_gesture]) >= cd:
                    last_trigger_time[stable_gesture] = now

                    if stable_gesture == "BOTH_INDEX_UP":
                        # 防止放下双手时单手残留误触 INDEX_UP
                        last_trigger_time["INDEX_UP"] = now + 0.5
                        if not is_alt_tabbing:
                            toggle_translation()
                    elif stable_gesture == "THUMB_UP":
                        if is_speaking:
                            stop_speaking(send_enter=False)
                        elif is_translating:
                            stop_translation(send_enter=False)
                    elif stable_gesture == "VICTORY":
                        step_alt_tab()
                    elif stable_gesture == "OK":
                        if is_alt_tabbing:
                            confirm_alt_tab()
                        elif is_translating:
                            stop_translation(send_enter=True)
                        else:
                            stop_speaking(send_enter=True)
                    elif stable_gesture == "FIST":
                        if is_alt_tabbing:
                            cancel_alt_tab()
                        elif is_speaking:
                            stop_speaking(send_enter=False)
                        elif is_translating:
                            stop_translation(send_enter=False)
                    elif stable_gesture == "INDEX_UP":
                        if not is_alt_tabbing and not is_speaking and not is_translating:
                            start_speaking()
                    elif stable_gesture == "OPEN_PALM":
                        if is_alt_tabbing:
                            confirm_alt_tab()
                        elif not is_speaking and not is_translating:
                            trigger_ctrl_tab()
                            set_banner("KEY SENT: CTRL + TAB (Next Tab!)", 1.4)

            # 绘制顶部状态栏
            if paused:
                bar_color = (80, 80, 80)
                state_label = "PAUSED"
            elif is_alt_tabbing:
                bar_color = (20, 120, 220)
                state_label = "ALT+TAB SWITCHING (V=Next | OK=Select)"
            elif is_translating:
                bar_color = (160, 60, 180)
                state_label = "TRANSLATING (RShift+RAlt) -> 2xIndex/Thumb to Stop"
            elif is_speaking:
                bar_color = (40, 40, 220)
                state_label = "MIC ON (Right Alt) -> Show THUMB to Stop"
            else:
                bar_color = (35, 130, 60)
                state_label = "IDLE / READY"

            cv2.rectangle(frame, (0, 0), (640, 68), bar_color, -1)
            cv2.putText(frame, state_label, (12, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (255, 255, 255), 2)
            cv2.putText(
                frame,
                f"HAND: {current_gesture:<13} | VOICE: {voice_mode}",
                (12, 54),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (235, 245, 255),
                1,
            )

            # 底部提示条
            if now < banner_until:
                cv2.rectangle(frame, (0, 430), (640, 480), (20, 20, 20), -1)
                cv2.putText(frame, status_banner[:58], (10, 462), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (100, 255, 180), 2)
            else:
                cv2.rectangle(frame, (0, 442), (640, 480), (25, 25, 25), -1)
                cv2.putText(
                    frame,
                    "1=Talk | Thumb=Stop | 1+1=Trans | 2=Alt+Tab | 5=Ctrl+Tab | OK=Enter",
                    (8, 466),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42,
                    (210, 210, 210),
                    1,
                )

            cv2.imshow(win_name, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):
                break
            elif key in (ord("m"), ord("M")):
                if is_speaking:
                    stop_speaking(send_enter=False)
                if is_translating:
                    stop_translation(send_enter=False)
                voice_mode = "TOGGLE" if voice_mode == "HOLD" else "HOLD"
                set_banner(f"Voice mode -> {voice_mode}", 1.6)
            elif key == ord(" "):
                paused = not paused
                if paused:
                    if is_alt_tabbing:
                        cancel_alt_tab()
                    if is_speaking:
                        stop_speaking(send_enter=False)
                    if is_translating:
                        stop_translation(send_enter=False)
                set_banner("PAUSED" if paused else "RESUMED", 1.5)

    finally:
        key_up(VK_LMENU)
        key_up(VK_RMENU, extended=True)
        key_up(VK_RSHIFT)
        key_up(VK_CONTROL)
        hands.close()
        cap.release()
        cv2.destroyAllWindows()
        print("已安全退出并释放所有按键。")


if __name__ == "__main__":
    main()
