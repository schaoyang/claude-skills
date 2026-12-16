---
name: douyin-turtle-video
description: 用代码生成抖音竖屏养龟科普动画视频（1080×1920、约 60 秒、扁平矢量 MG 风格：场景随主题切换（客厅鱼缸/户外/可按主题新画）+ 原创卡通巴西龟 + 关键词高亮大标题 + 信息卡片 + 字幕 + 晓晓 AI 配音 + 代码合成底乐音效），并给出抖音标题/正文/话题。当用户说"做一期乌龟视频"、"养龟科普视频"、"再做一个和晒背那个一样风格的视频"、"抖音科普动画"、"用代码做视频"且题材是乌龟/养宠科普时使用。触发词：乌龟视频、养龟科普、抖音视频、竖屏动画、MG 动画、晒背视频风格。
---

# 抖音养龟科普动画（代码生成）

模板来自第一期「乌龟为什么天天要晒背」（60 秒竖屏成片，效果已验证）。
**风格固定，场景随主题变。**
- 固定：暖色扁平配色、同一只原创乌龟角色、标题样式、信息卡片、字幕、画面分区、配音与底乐。
- 随主题变：每段用什么场景（`script.json` 的 `scene` 字段）。现有场景不合适就按 `references/scenes.md` 新画；一期里可以多次切换场景，自动交叉淡化转场。

## 目录

```
~/.claude/skills/douyin-turtle-video/
├─ SKILL.md
├─ template/            模板工程（不要直接改，新建工程时复制）
│  ├─ script.json       文案：每段 scene / title / text / captions，voice、rate、gap、target
│  ├─ tts.py            edge-tts 配音 + 生成 timeline.json（带 scene）
│  ├─ scene.html        画面：render(t) 确定性动画；场景层 #scenes（tank / outdoor / …）+ 乌龟角色层 + 卡片 + 标题 + 字幕
│  ├─ render.js         逐帧渲染（preview / 全量：8 个 chrome-headless-shell 并行，边截边编码 → video.mp4）
│  └─ audio.py          混音：配音 + 底乐 + 音效 → mix.wav
├─ scripts/
│  ├─ new_project.py    复制模板到 video-demo/<slug>/，检查并安装依赖
│  └─ build.py          tts / preview / render / audio / mux / all
└─ references/
   ├─ scenes.md         场景系统：画面分区、配色规则、现有场景、新增场景步骤、场景点子（规划/改场景前必读）
   └─ style.md          颜色坐标参数、乌龟已有动作、踩坑记录（改画面前必读）
```

工程目录统一放在 `~/video-demo/<slug>/`（Windows 即 `%USERPROFILE%\video-demo\<slug>\`，可用环境变量 `VIDEO_DEMO_ROOT` 改）。puppeteer-core 装在 `video-demo/node_modules`、chrome-headless-shell 装在 `video-demo/.browsers`，各期共用。

## 流程

`SK = ~/.claude/skills/douyin-turtle-video/scripts`，`P = ~/video-demo/<slug>`

### 1. 确认选题 + 规划场景
- 选题、时长（默认 60 秒）。用户只给选题时直接开工，不要追问风格（风格就是模板）。
- **按主题规划每段场景**：读 `references/scenes.md`，先列一张「段落 → 场景 → 乌龟动作 → 信息卡片」分镜表给用户；需要新场景时写明构思。用户确认（或明确说直接做）后再动手。

### 2. 新建工程
```bash
python $SK/new_project.py <slug>        # slug 用英文下划线，如 turtle_not_eating
```

### 3. 写文案 `script.json`
- 结构（7 段左右，id 可改但 scene.html 里引用的 id 要同步）：
  1. **钩子**：反常识问题 + 乌龟动作演示，前 3 秒抛出问题
  2~5. **原因一/二/三 + 后果**，每段一个信息卡片
  6. **养龟记住 N 点**：清单逐条弹出
  7. **结尾**：关注我，养龟不踩坑
- `scene`：该段场景 id（`tank` / `outdoor` / 新增场景），不写默认 `tank`
- `title`：两行，关键词用 `{}` 包住（如 `"天天要{晒背}？"`），第二行 ≤ 7 字
- `captions`：把 `text` 拆成短句，**每句 ≤ 15 字**（避开抖音右侧按钮），拼起来与 `text` 一致
- 总字数约 260~280 字 ≈ 60 秒（晓晓 +8%）
- **科普内容必须准确**；不确定的数字/说法不写；不照搬任何博主（如「龟龟老师」）的角色、台词、画面

### 4. 配音
```bash
python $SK/build.py $P tts      # 打印每段时长与 TOTAL；不足 target 自动补齐
```
- 超过 62 秒就删减文案重跑；短于 55 秒可适当加句子。
- edge-tts 会把文案发到微软在线服务；内部/敏感内容先问用户，改用 Windows 离线语音。

### 5. 改画面 `scene.html`
- 先读 `references/scenes.md` 和 `references/style.md`。
- **场景**：按分镜表复用或新画（`#scenes` 里加 `<g id="scene-xxx" class="scene">`，在 JS 的 `SCENES` 登记 `bask` 落脚点 / `clip` / `ambient`）。没被引用的场景不会显示，可以保留。
- **乌龟**：不要重画角色；新动作在 `#turtle` 的 `<g>` 结构上加（legFront/legBack/neckHead/head/eye/lid/mouth/shell），走位写在 `turtlePose(t, home)`。
- 模板里的鱼缸专属效果（晒灯熄灭、水珠、细菌、UVB 波纹、电池卡片等）是第一期的分镜，新一期按主题删改。
- 段落动画的时间点一律取 `SEG.<id>.start`、`capStart(id, i)`、`segEnd(id)`，**不要写死秒数**（换文案后配音时长会变）。
- 每段替换/新增信息卡片：在「信息卡片」区按 `card()` + `popIn()` 模式写，并在 `renderCards(t)` 里控制出现时机。
- 段 id 变了时，`renderTurtle` / `renderAmbient` / `renderCards` 里引用的 `SEG.hook / heat / uvb / soft / dry / tips / end` 要一起改。

### 6. 预览（必须先预览再全量）
```bash
python $SK/build.py $P preview 2 8 15 25 35 45 58    # 生成 preview_*.jpg 和拼图 sheet.jpg
```
用 Read 看 `sheet.jpg`（必要时看单张全幅），检查：乌龟落脚点正确（不悬空、不被裁）、卡片不压乌龟、标题/字幕不溢出、关键词底纹对齐、**换场景的段开始前约 0.2 秒**那一帧过渡正常。有问题改完再预览。

### 7. 全量渲染 + 混音 + 合成
```bash
python $SK/build.py $P render       # 约 1.5 分钟（headless-shell），输出 video.mp4；用 run_in_background
python $SK/build.py $P audio
python $SK/build.py $P mux <slug>_60s.mp4
```
- 合成后用 ffmpeg 看一下 `Duration` 和 `yuv420p`、`1080x1920`、音频 stereo。

### 8. 交付
向用户汇报：成片路径、分段内容表；同时给出
- 抖音标题 3~4 个备选（第一个与视频钩子一致）
- 正文（emoji 分点 + 结尾互动提问）
- 5~8 个话题标签（`#乌龟 #养龟 #巴西龟 #养龟知识 #萌宠科普 …` + 本期主题词）
- 封面帧建议（2~3 秒钩子画面）
- 提醒：发布时勾选「内容由 AI 生成」；系列可统一前缀「养龟小课堂｜」
- 如实说明只抽查了关键帧、没有实际播放听音，请用户播放确认

## 注意

- 全量渲染 60 秒约 1.5 分钟（8 个 chrome-headless-shell 并行、截图直接管道给 ffmpeg 边截边编码）；找不到 headless-shell 会退回完整 Chrome，慢 3~4 倍。调画面仍优先用 preview。
- 帧率 30，画布 1080×1920 固定；改尺寸要同步 render.js 的 W/H 和 scene.html 所有坐标。
- 字体用 Noto Sans SC（思源黑体，OFL 可商用）；本机没装会回退微软雅黑，画面略有差别，建议安装。不要用苹方（授权限制）。
- `video.mp4`（无音频）、`audio/`、`preview_*.jpg`、`sheet.jpg` 是中间产物，交付后可提醒用户删除。
