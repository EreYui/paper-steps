# paper-steps · 论文分步讲解

把一篇论文做成能在组会上逐步讲解的离线 HTML，或一份能在 PowerPoint 里继续编辑的答辩稿。**一次调用只生成一种格式**。

A Codex skill for research talks in Chinese. Walk through figures one region at a time, compare experiments, and keep the source and speaker notes with each slide.

![示例第二页。三组矩阵与右侧讲解一一对应，展示编码器、解码器和交叉注意力的可见范围。](docs/attention.png)

*上图来自内置示例的 PPTX 导出。HTML 放映时，每按一次方向键推进一个重点。*

## 安装

把下面这句话发给 Codex。

```text
用 $skill-installer 安装 https://github.com/EreYui/paper-steps/tree/main/skills/paper-steps
```

也可以使用 Codex 自带的安装脚本。

```sh
python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" \
  --repo EreYui/paper-steps --path skills/paper-steps
```

安装后在新对话中输入 `$paper-steps`。如果列表还没有刷新，重新启动 Codex。手动安装时只需复制 [skills/paper-steps](skills/paper-steps) 目录，保留其中的 `SKILL.md`、脚本和资源。

## 怎么用

把论文 PDF 或可访问的论文链接和请求一起发给 Codex。以下是两次独立调用。

**组会精读**

```text
用 $paper-steps 把这篇论文做成 20 分钟组会精读，重点讲架构和训练方法。
先展示系统总图，再逐个高亮模块。让听众能看清哪些参数冻结、数据怎么流动。
```

**正式答辩**

```text
用 $paper-steps 将我的论文和实验结果整理成可编辑的 PPTX。
保留原图编号、对照组和评测条件，把演讲提示放进备注。
```

| 场景 | 默认文件 | 讲解方式 |
| --- | --- | --- |
| 组会、精读、讲原图 | 单文件 HTML | 逐步框选、原图放大、互动刻度、数据对照 |
| 开题、中期、答辩 | PPTX | 同页展开各项证据，保留可编辑文字、原生图表和讲稿 |

明确指定格式时，以本次要求为准。论文精读的未来方向只收录原作者明确提出的内容。原文没有提到时省略。

## 本地试放

在 macOS 或 Linux 上，使用 Python 3.9 及以上版本即可生成 HTML，无需安装第三方 Python 库。

```sh
git clone https://github.com/EreYui/paper-steps.git
cd paper-steps
python3 skills/paper-steps/scripts/build.py skills/paper-steps/assets/example.json outputs/demo.html
```

用浏览器打开 `outputs/demo.html`。图片、脚本和样式已内嵌，查看原文链接时才需要网络。

| 操作 | 效果 |
| --- | --- |
| ← / → 或空格 | 后退、前进或推进一步 |
| A | 切换分步和整页 |
| I | 查看讲稿和出处 |
| F | 切换全屏 |
| 点击图像或参数刻度 | 放大原图或切换对照参数 |
| Esc | 关闭弹窗 |

构建脚本读取 [JSON 分镜](skills/paper-steps/assets/example.json)。在 Codex 中使用时，由技能指导 Codex 阅读论文、整理图表与编写分镜。命令行直接运行时，输入文件需要是分镜 JSON。

**PPTX 的额外依赖**包括 Codex 的 Node.js 和 Python 运行时、Artifact Tool 及 Presentations 插件工具。仓库不分发这些运行时。具备相应环境时，将命令末尾的输出路径改为 `outputs/demo.pptx` 即可。脚本会检查布局和包结构，拒绝覆盖已有文件。

![表 3 的对照示例，两组并列最高的设置同时高亮。](docs/comparison.png)

## 修改和检查

- [分镜与环境配置](skills/paper-steps/references/authoring.md) 说明七种页型、坐标框选、字体与工具路径。
- `python3 -m unittest discover -s tests -v` 用 Python 标准库检查离线 HTML、素材路径、数据范围和覆盖保护。
- 发布演示前检查讲稿和出处。它们会一起保存在文件里。

## 来源与许可

画面布局与讲解节奏参考 [B 站 π1 简析视频](https://www.bilibili.com/video/BV1R7m9zjEQc/)。示例中的可见性矩阵和维度图为本项目绘制的教学示意图，模型配置与翻译得分来自 Vaswani 等人的 [Attention Is All You Need，第 3.2 节及表 3](https://arxiv.org/pdf/1706.03762#page=9)。

本仓库采用 [MIT License](LICENSE)。论文、视频和外部运行时各自保留其原有许可。
