# 从材料到演示

## 如何只生成用户要的那一份

把技能根目录记为 `SKILL`。可以用实际 SKILL.md 所在目录的绝对路径。下列命令在本次任务的项目根目录执行，`work/talk/` 存放本次分镜与原图。按用途把 `TARGET` 填成一个文件路径。组会示例用 `outputs/组会.html`，正式答辩用 `outputs/答辩.pptx`。

```sh
SKILL="${CODEX_HOME:-$HOME/.codex}/skills/paper-steps"
TARGET="outputs/组会.html"
python3 "$SKILL/scripts/build.py" work/talk/story.json "$TARGET" --work work
```

脚本只接受一个输出路径，不覆盖已有文件。修订时先写工作目录，检查后替换自己刚生成的版本。只想试用时，用 `"$SKILL/assets/example.json"` 代替上面的分镜路径。这份示例讨论 Transformer 的头数，勿把它当作用户的研究资料。

- HTML 构建只需 Python 3.9 或更高版本。图像与播放器完全内嵌。方向键或空格翻步，A 切换整页，I 查看出处和讲解备注，F 全屏，问号显示帮助。点击原图放大，点击刻度改参数。打印只保留各页完整状态。
- PPTX 构建由 Python 调用 Codex 自带的 Node 与 Artifact Tool，使用 Presentations 插件中的布局、图表和校验工具。无需安装 python-pptx。默认查找 `~/.cache/codex-runtimes/codex-primary-runtime/dependencies` 与 Codex 插件缓存。路径有变化时将 `PAPER_STEPS_RUNTIME` 指向含 node 和 python 的 dependencies 目录，将 `PAPER_STEPS_TOOLS` 指向对应版本 Presentations 的 container_tools 目录。如缺少这些工具，按当前可用的演示文稿环境实现同样的静态布局，并说明无法验证的部分。不要自行改成 HTML。
- PPTX 的正文字体在 Linux 上默认用 Noto Sans CJK SC，在 macOS 上用苹方。可用环境变量 `PAPER_STEPS_SANS` 指定已安装的字体。支持混合字体时，`PAPER_STEPS_SERIF` 和 `PAPER_STEPS_MONO` 分别指定标题与等宽字体。新版工具默认使用同一字体族，用户明确指定多种字体时才将相应要求原文传给 `PAPER_STEPS_FONT_REQUEST`。请勿传入无关信息。换字体后复查换行和数字。

## 分镜

根对象包含 `title`、`source` 和 `slides`。每页写 `kind`、`section`、`ref`、`title`、`takeaway`。短出处 `ref` 在右上角，完整 `source` 放进讲解备注，页面可覆盖全稿来源。选填 `tag` 表示比较条件、图的读法或作者判断。用 `notes` 字符串数组写演讲提示，另用每步的 `say` 控制口播。HTML 备注和 PPT 备注都会随文件分享，请只写适合读者看到的内容。

| kind | 何时用 | 需要补充的字段 |
| --- | --- | --- |
| open | 一个问题引出材料或时间线 | stops 为 2 至 5 组 [定位词, 短问题]。标题可用换行分成两行 |
| focus | 纵向图、局部图与讲解 | image、alt、steps。每步含 box、label、text、say。一页 1 至 3 步 |
| wide | 横向总图、保留完整坐标轴 | image、alt。可用 steps 依次给出 box 和 say。PPT 会同时显示所有框，静态稿应精简重点 |
| pair | 两个方法、两张照片或前后帧对照 | panels 有两项，各含 image、alt、label、text、say。尽量保持两图比例和条件一致 |
| scale | 给定参数的若干可选设置 | left、right、legend、points 和 select。points 为 2 至 7 组 [选项, 结果]，等距展示各选项，不表达数值距离。select 为初选下标 |
| bars | 同单位、同基准的非负数值对比 | measure 含单位，values 为 2 至 6 组 [短名称, 数字]，max 为大于最大值的轴上界，digits 为显示小数位，highlight 为强调项的下标数组，context 为实验条件。steps 可选，每步用 say、highlight 讲一组比较 |
| argument | 答辩总结、概念或证据边界 | lead 写主判断，detail 写条件。steps 中 1 至 3 项各含 label、text、say。需要区分时写明哪些来自原文，哪些是个人判断 |

下标从 0 开始。静态 PPT 用全页的 highlight 和 takeaway，保留所有解释，把分步口播收进备注。横条图的轴从零开始。百分数、负值、误差线、多系列与原始工作簿关联等需求，应另用匹配的原生图表或保留论文原图。不要把缺失值写成 0。

### 精确框选

图片使用同目录或子目录内的 PNG、JPEG，按比例完整放入画面。先看原图和图注，按实际保存的图片测量，不要按整页 PDF 或屏幕比例估算。box 的四项依次为左边距、上边距、宽、高，各自除以原图宽度或高度。原点为左上角。例如一张 1000 × 800 的图中，重点从 (100, 160) 到 (400, 320)，则填写 `[0.10, 0.20, 0.30, 0.20]`。脚本会自动补偿等比缩放后的留白。

```json
{
  "kind": "focus",
  "section": "模型结构",
  "ref": "Vaswani et al.  /  §3.2.3",
  "title": "解码器怎样读到原句？",
  "image": "visibility.png",
  "alt": "三类注意力的可见性示意图",
  "steps": [
    {
      "box": [0.02, 0.67742, 0.96, 0.29],
      "label": "交叉注意力",
      "text": "解码器根据已有译文，查询原句的编码结果。",
      "say": "看第三张矩阵。译文的每个位置都能查询原文的全部四个位置。"
    }
  ],
  "takeaway": "生成下一个词时，解码器能同时参考原句和已有译文。"
}
```

### 画面参考和边界

以 1280 × 720 为基准。左右各留 56 像素，第一条横线在 y=60，标题约 38 像素，主体置于 y=150 至 610。第二条横线在 y=632。开篇和数据页用 #FAF8F2，原图页用白色。青绿 #18766A、赭色 #A65E24、蓝 #236987 用于标记，黄色 #F6D769 与灰蓝 #BECAD4 用于比较。这些是从视频估计的设计值，可按演示场地调整。

- [00:13](https://www.bilibili.com/video/BV1R7m9zjEQc/?t=13) 有点阵波形和移动的日期轴。内置开篇沿用点阵和定位点，使用固定顺序，未复刻连续滚动。
- [01:42](https://www.bilibili.com/video/BV1R7m9zjEQc/?t=102) 到 01:53 从局部回到全图。可先放 focus 再放 wide，保留同一原图出处和色彩含义。
- [04:16](https://www.bilibili.com/video/BV1R7m9zjEQc/?t=256) 的并排视频可用两张同条件关键帧替代。内置版式处理静态图片。
- [07:37](https://www.bilibili.com/video/BV1R7m9zjEQc/?t=457) 用刻度说明参数含义。[09:07](https://www.bilibili.com/video/BV1R7m9zjEQc/?t=547) 到 09:10 左图区域和右侧解释同步增加。适合把一次点击对应到一处证据。
- [10:50](https://www.bilibili.com/video/BV1R7m9zjEQc/?t=650) 用双色横条和直接标数，讲清比较条件。[15:13](https://www.bilibili.com/video/BV1R7m9zjEQc/?t=913) 回到论文图并把讲者意见单独标明。

示例依据 Vaswani 等人 [Attention Is All You Need 第 3.2 节](https://arxiv.org/pdf/1706.03762#page=4)绘制三张教学示意图。可见性矩阵中的 1 表示允许读取，0 表示屏蔽。维度与翻译得分来自[表 3 的 base 和 A 组](https://arxiv.org/pdf/1706.03762#page=9)。制作其他主题时，请替换示例中的数据、图片和出处。
