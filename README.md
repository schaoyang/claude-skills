# claude-skills

我自己写的 [Claude Code](https://claude.com/claude-code) 技能（Skills），开箱即用，欢迎拿去玩。

## 技能列表

| 技能 | 说明 |
|---|---|
| [`douyin-turtle-video`](skills/douyin-turtle-video/SKILL.md) | 用代码生成**抖音竖屏养龟科普动画**（1080×1920，默认 25–35 秒、一条只讲透一个点；提示词里写了时长则以你写的为准）：暖色扁平 MG 风格、关键词高亮大标题、信息卡片、字幕、AI 配音 + 代码合成背景音乐和音效。标题/卡片/字幕/配音风格固定，**乌龟角色和场景按选题变**（默认原创卡通巴西龟 + 居家龟缸；指定别的龟种按真实特征重画，指定新场景就重画场景）。还会顺带给出抖音标题、正文和话题标签 |

## 安装

```powershell
git clone https://github.com/schaoyang/claude-skills.git
cd claude-skills
.\install.ps1                 # 安装全部技能到 ~/.claude/skills/
.\install.ps1 douyin-turtle-video   # 或只装某一个
```

也可以手动复制：把 `skills/<技能名>` 整个文件夹复制到 `~/.claude/skills/` 下。

装完重启 Claude Code 即可。

## douyin-turtle-video 怎么用

在 Claude Code 里直接说：

> 做一期乌龟视频：乌龟为什么突然不吃东西？

想换龟或换场景时一起说清（不写就用默认的巴西龟 + 居家龟缸）：

> 做一期乌龟视频，讲草龟和巴西龟有什么不同，乌龟角色用草龟，场景用居家龟缸，时长 60 秒。

Claude 会先给出分镜表（每段讲什么、用什么场景），你确认后它会写文案 → 配音 → 画画面 → 预览关键帧 → 渲染出 mp4。文案规范（一条只讲一个点、前 2 秒钩子、事实核查、发布包等）见 [references/prompt.md](skills/douyin-turtle-video/references/prompt.md)。

**环境要求（Windows）**

| 依赖 | 说明 |
|---|---|
| Python 3.10+ | 首次新建工程会自动装 `edge-tts`、`imageio-ffmpeg`、`numpy` |
| Node.js 20+ | 首次会自动装 `puppeteer-core` |
| 网络 | 首次会自动下载 chrome-headless-shell（约 100 MB）；配音用微软 Edge 在线语音（edge-tts），需联网 |
| 字体（建议） | [Noto Sans SC 思源黑体](https://fonts.google.com/noto/specimen/Noto+Sans+SC)，没装会回退微软雅黑 |

视频工程默认建在 `~/video-demo/<选题名>/`（可用环境变量 `VIDEO_DEMO_ROOT` 改）。30 秒左右的视频渲染比 60 秒更快（60 秒约 1.5 分钟）。

**注意**

- edge-tts 是借用微软 Edge 朗读接口的开源库，不是官方授权的商用服务；做商业推广建议换成正式的语音合成服务或真人配音。
- 发布到抖音时记得勾选「内容由 AI 生成」。
- 技能里的乌龟角色、场景、配色都是原创代码绘制，字体为 OFL 开源字体，背景音乐和音效由代码合成，无第三方素材版权问题。

## 许可

[MIT](LICENSE)
