# Aurora PPT Workflow Skill

一套面向技术答辩、科研汇报与产品发布场景的 **开源 PPT 工程化制作流程 Skill**。

基于 `python-pptx` + `Pillow` + `Headless Chrome (SVG)` + `LibreOffice / PyMuPDF` 构建，强调 **简约清晰、风格统一、增量版本迭代与所见即所得视觉核验**。

## 核心特点

- **无框编辑式排版体系（Frameless Editorial）**：摒弃堆叠式厚重白卡片，统一采用 `16:9` 网格、`1pt` 极细分割线、统一页眉语法与柔和紫晕截图边框。
- **像素级设备样机嵌图**：通过中心洪泛填充提取透明样机视口，按幻灯片真实物理英寸比例渲染画面并做边缘延展，实现 **0% 拉伸畸变、0 白缝、0 边角溢出**，同时将设备边框与手机灵动岛严格保留在顶层。
- **无损透明矢量标注（Difference Matting）**：利用无头 Chrome 对 SVG 分别在纯黑与纯白底渲染并反解精确 Alpha 通道，轻松制作指向 UI 细节的平滑贝塞尔曲线标注。
- **增量补丁工作流（`v1 -> v2 -> ... -> vN`）**：保留不可变历史版本与独立补丁脚本，支持人工在 PowerPoint / WPS 中调整页序后自动同步提取并重排目录页。
- **全自动渲染核验闭环**：通过独立临时配置的无头 LibreOffice 导出 PDF 并用 PyMuPDF 生成整套拼版总览图（Contact Sheet）与高清单页图，结合形状断言彻底拦截误删、错位与异常换行。

## 目录结构

```text
aurora-ppt-workflow-skill/
├── SKILL.md                         # 核心 Skill 规范（6 阶段完整制作流程）
├── README.md                        # 项目说明与快速上手
├── LICENSE                          # MIT 开源协议
├── references/
│   ├── design-system.md             # 16:9 版心网格、配色 Token、统一页眉与双语字体系
│   ├── visual-qa-checklist.md       # 简约清晰 / 风格统一全篇体检清单与断言模板
│   └── ooxml-pitfalls.md            # python-pptx / OOXML 实战避坑指南
└── scripts/
    ├── ppt_helpers.py               # 可复用工具库（双字体、去阴影、紫晕截图、样机嵌图、二维码、SVG 透明抠图）
    ├── dump_deck.py                 # 全套 PPT 文本、字体、颜色、坐标与 Z-Order 审计脚本
    └── render_qa.py                 # 一键无头渲染单页高清图与 2×4 总览拼版图
```

## 快速安装与使用

### 1. 环境依赖

```bash
pip install python-pptx pillow numpy pymupdf
```

另需本机安装 [LibreOffice](https://www.libreoffice.org/)（用于无头导出 PDF 进行视觉核验）；如需使用透明 SVG 矢量标注功能，需安装 Chrome / Chromium。

### 2. 作为 Agent Skill 引入

将本仓库（或直接复制整个 `aurora-ppt-workflow-skill` 目录）放入你的本地技能目录（如 `.agents/skills/` 或任意支持 `SKILL.md` 规范的工具技能路径）即可自动加载。

### 3. 命令行工具示例

**审计整套 PPT 的页序、字体、颜色与坐标：**

```bash
python scripts/dump_deck.py path/to/deck.pptx --out deck_audit.txt
```

**无头渲染全套总览拼版图与高清单页图（用于视觉质检）：**

```bash
python scripts/render_qa.py path/to/deck.pptx --out ./qa_preview --dpi 150
```

仅渲染指定修改页：

```bash
python scripts/render_qa.py path/to/deck.pptx --out ./qa_preview --slides 2,6,13,16
```

**在自定义补丁脚本中复用视觉组件工具：**

```python
from pathlib import Path
from scripts.ppt_helpers import (
    build_masked_screen_png,
    insert_picture_behind,
    prepare_qr_png,
    render_glow_framed_png,
    set_dual_font,
    set_no_shadow,
)
```

## 六阶段制作流程概览

1. **Token 与母版搭建**：定义画布尺寸、配色 Token、统一页眉与中英双语字体绑定。
2. **无框版式重构**：使用细线分割、左侧色条与数据小多图替代厚重白底卡片，清除默认阴影。
3. **高精视觉素材合成**：统一生成 2x 柔光边框截图、零畸变设备样机屏幕图、无损透明 SVG 标注与圆角静区二维码。
4. **人工协同排页同步**：检查编辑器锁文件与最新保存时间戳，审计实际页序后再进入精修。
5. **简约与统一全篇体检**：统一全篇英文副标题与注解字色、批量清理冗余微提示/角标/过期页码引用、按最新页序自动重排目录。
6. **渲染核验闭环**：无头导出拼版图与关键页特写，逐项核验排版与断言后输出新版本。

## License

[MIT License](LICENSE)
