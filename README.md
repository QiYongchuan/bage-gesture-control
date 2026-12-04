# Bage Gesture Control · 摄像头手势无键盘控制器

> **用一台普通电脑摄像头 + [网易叭哥说](https://bug.youdao.com/)，实现真正“不碰键盘和鼠标”的语音办公与桌面控制。**

这是一个专为 **Windows 桌面 + [网易叭哥说](https://bug.youdao.com/)（AI 语音输入法）** 打造的轻量级本地摄像头手势控制器。  
基于 **MediaPipe Hands** 实时识别单/双手手势，并通过 **Windows 原生 `SendInput` + 硬件扫描码（PS/2 ScanCode）** 精准触发全局快捷键——彻底解决普通 Python 按键库（如 `pyautogui` / `pynput`）无法触发 `Right Alt` / `Right Shift` 底层钩子的问题。

---

## 核心亮点

- **真·硬件扫描码触发**：直接使用 `ctypes` 调用 `user32.SendInput` 注入真实硬件扫描码（`Right Alt: 0xE038`、`Right Shift: 0x36`），稳定唤醒网易叭哥说语音听写与实时翻译，也兼容任意支持快捷键的语音输入工具。
- **点按切换（TOGGLE）不累手**：默认采用点按模式——抬一下食指即可开始说话，**手可以直接放下**；说完比个点赞 👍 结束上屏，或比个 OK 👌 结束并自动按回车发送。
- **单手语音 + 双手实时翻译防误触**：内置双手检测优先级与防误触冷却机制，比出双手食指 ☝️+☝️ 稳稳切进「中译英实时翻译」，绝不抢跑触发单手听写。
- **置顶不抢焦点**：摄像头预览窗默认置顶（Always On Top），点击你的编辑器、浏览器或聊天窗口后，光标焦点稳稳留在目标窗口里。
- **100% 本地运行**：纯本地摄像头推理，不上传任何画面与数据，单文件零繁琐配置。

---

## 手势映射一览

| 手势 | 动作 | 触发按键 | 功能说明 |
| :---: | :--- | :--- | :--- |
| ☝️ | **单手食指（1 指）** | `Right Alt` | 点按开始语音听写（手可放下继续说） |
| 👍 | **拇指点赞** | `Right Alt` | 结束听写 / 翻译，仅文字上屏（不按回车） |
| ☝️☝️ | **双手食指（1+1）** | `Right Shift + Right Alt` | 启动实时翻译；翻译中再次比出则单按 `Right Alt` 结束 |
| ✌️ | **单手剪刀手（2 指）** | `Alt + Tab` | 切换桌面窗口（举着连续切换，放下停住） |
| 🖐️ | **五指张开（5 指）** | `Ctrl + Tab` | 切换终端 / 浏览器标签页 |
| 👌 | **OK 手势** | `Enter` / 确认 | 切窗口中确认选中；说话中结束并 `0.45s` 后自动回车发送；空闲时直接回车 |
| ✊ | **握拳** | `Esc` / 取消 | 取消切窗口，或结束说话/翻译（不按回车） |

### 预览窗口内置快捷键

| 按键 | 功能 |
| :---: | :--- |
| `M` | 切换 **TOGGLE（点按）** / **HOLD（按住）** 模式 |
| `Space` | 暂停 / 恢复手势识别 |
| `Q` | 安全退出并自动释放所有按键状态 |

---

## 快速开始（Windows）

### 1. 环境准备
- 操作系统：**Windows 10 / 11**
- Python：**3.9 – 3.12**
- 摄像头：任意笔记本自带摄像头或 USB 摄像头
- 语音输入工具：推荐搭配免费本地 ASR 工具 [网易叭哥说](https://bug.youdao.com/)（默认语音键 `Right Alt`，翻译组合键 `Right Shift + Right Alt`）

### 2. 安装依赖

```bash
git clone https://github.com/QiYongchuan/bage-gesture-control.git
cd bage-gesture-control
pip install -r requirements.txt
```

### 3. 启动运行

直接运行 Python 脚本：

```bash
python gesture_demo.py
```

或者在 Windows 下直接双击项目根目录的 **`启动手势控制.bat`**。

> **使用提示**：启动后，用鼠标点击一下你要输入的文档 / 终端 / 聊天窗口，让光标停在输入框内，随后即可全程用手势 + 语音操作。

---

## 自定义与二次开发

代码全部收口在单个文件 [`gesture_demo.py`](./gesture_demo.py) 中，结构清晰，方便直接改造成你自己的外设控制方案：

- **修改绑定快捷键**：修改顶部 `VK_RMENU` / `VK_RSHIFT` 与 `SCAN_CODES` 映射，即可适配任意语音输入法、IDE 或游戏快捷键。
- **调整防误触灵敏度**：在主循环中可按个人习惯微调单手/双手持续触发阈值与冷却时间（Cooldown）。
- **扩展更多手势**：在手势分类函数中添加新的关键点几何规则即可绑定自定义组合键（如复制、粘贴、截屏、切桌面等）。

---

## 技术原理简述

1. **视觉识别层**：使用 OpenCV 采集镜像摄像头画面，经 MediaPipe Hands（`max_num_hands=2`）实时提取每只手的 21 个 3D 关键点。
2. **状态机与防抖层**：通过指尖与指节距离比例稳定区分 `INDEX_UP`、`THUMB_UP`、`BOTH_INDEX_UP`、`VICTORY`、`OPEN_PALM`、`OK`、`FIST`，并结合双手互斥保护与状态机（`IDLE` / `MIC_ON` / `TRANSLATING` / `ALT_TAB`）杜绝误触发。
3. **底层按键注入层**：封装 Windows `SendInput` 结构体并传入真实 PS/2 硬件扫描码（含 `KEYEVENTF_EXTENDEDKEY` 扩展键标志），确保系统级和底层钩子程序 100% 稳定响应。

---

## 作者与交流

- **作者**：我真的没有拼多多（[@nopinduoduo](https://x.com/nopinduoduo)）
- 如果觉得好玩或对你有启发，欢迎点个 **Star** ⭐，也欢迎 Fork 二创你自己的手势外设玩法！

## License

本项目基于 [MIT License](./LICENSE) 开源。
