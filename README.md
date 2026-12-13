# 狸猫TVC (`limao-tvc`)

**高奢商业大片（TVC）端到端复刻与真 3D 实拍合成全流程 Agent Skill**（适用于 Antigravity / Claude Code / Codex 等支持 `SKILL.md` 的 AI 编码与制片 Agent）。

> 给它 **1 条对标商业参考片 + 你的产品实拍图 / Blender 渲染片 / 卖点文档**，即可按 4A 广告导演标准走完 **拆片分工 → AI 光学融光定调 → Google Flow Veo 3.1 1080p 实拍 → 亚像素（`±0.1px`）4K 包装文字追踪印回 → 三层广播级混音 → Remotion 50/60fps 代码合片 → 全幕无盲区排错自检 → `0.00ms` AAC 音画同步交付** 的完整闭环。

---

## 核心特性

- **开案素材智能体检分流**：自动区分并复用本地 **Blender 3D 渲染片**、**干净自然光实拍**、**普通灯光底片（先过 AI 光学融光重打棚拍光）**，仅把实拍成本极高的微观流体/奇观与人物情绪镜头交给 Veo 3.1。
- **彻底解决「AI 写字乱码」与「2D 贴图卡片感」**：
  - 按产品文字精细度动态决策：含细小中英文包装时先擦成**无字纯净真瓶**做 AI 光学融光与 Veo 3.1 真 3D 实拍，再用内置脚本以 **全分辨率二维抛物线亚像素匹配 + 三次平滑曲线 + 浮点 `cv2.warpAffine(INTER_CUBIC)`** 把 4K 矢量文字无抖动（`±0.1px`）印回实拍瓶身，自带实时瓶盖反光与前景水花避让。
- **严格分步确认门禁**：所有 AI 生图/融光首帧必先给用户过目确认再进 Flow 拍视频；拍完出 12 帧盲审选窗；合片前出全幕无盲区总览图与音频试听，确认后才导终版。
- **素材呼吸感优先的节奏规范**：拒绝快鼓点硬砍画面成 0.9s，单 SKU 高奢大片默认 `24–28s` 自然呼吸感，支持按镜独立补帧至真 `60fps` 再 1 帧纯硬切合片。
- **全自动防呆排错与 `0.00ms` 音画归零**：硬断言原生 `>=24fps`、时长余量 `>=+0.12s`、逐帧像素差 `0` 冻帧；自动补偿 Remotion 导出的 `+42.67ms` AAC 编码首帧偏移至 `+0.00ms`；支持头尾局部极速重渲拼接且绝不覆盖旧版。
- **与 `rea-video` 上下游互补**：若已用 `rea-video` 做过逆向拆解可直接接力，不重复拆片。

---

## 目录结构

```text
limao-tvc/
├── SKILL.md                             # 主工作流规范与 5 阶段硬门禁
├── references/
│   ├── prompts_and_lighting.md          # AI 光学融光首帧模板、Veo 防幻觉规则、高奢排版规范
│   └── qa_gates_and_pitfalls.md         # 5 道质检门禁、7 大实战踩坑防复发清单与标杆参数
└── scripts/
    ├── decompose_ref_tvc.py             # 参考片总览分镜图 + ±3 帧硬切转场放大
    ├── blank_package_and_track.py       # 按需无字擦除 + 全分辨率亚像素 (±0.1px) 4K 追踪印字
    ├── mix_broadcast_3layer.py          # BGM 脉冲/尾声分析 + 可插拔 VO/BGM/SFX 三层广播混音
    └── verify_and_finalize_mp4.py       # 帧率/防冻帧硬查 + AAC 0.00ms 归零 + 局部极速拼接
```

---

## 快速安装

### 方式 1：Antigravity 全局安装（推荐）
将本仓库直接克隆到 Antigravity 全局 Skill 自动发现目录：

```powershell
git clone https://github.com/gaofeng202311-cloud/limaotvc.git "$env:USERPROFILE\.gemini\config\skills\limao-tvc"
```

### 方式 2：单项目工作区安装
放入任意项目根目录的 `.agents/skills/limao-tvc/` 下即可生效。

### 环境依赖
- **Python 3.10+**：`pip install opencv-python pillow numpy edge-tts`
- **FFmpeg / FFprobe**（建议 6.0+，已加入系统 `PATH`）
- **Node.js + Remotion + Chrome**（用于 50/60fps 代码合片）
- 可选：**Google Flow**（用于 Veo 3.1 1080p 动态肉片拍摄）

---

## 使用方式

安装完成后，在任意新对话中上传或提供 **对标参考视频 + 产品实拍图 / 卖点文档**，直接对 Agent 说：

> 「用 **狸猫TVC** 帮我参考这条视频，给我的产品做一支高奢商业大片。」

---

## License

MIT License
