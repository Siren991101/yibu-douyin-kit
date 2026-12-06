# 一步抖音百宝箱 v0.2.0

把 ZIP 发给能读取附件和文件的 Agent。最外层是完整的 `yibu-douyin-kit/` Skill 文件夹，内含说明、规则、脚本和虚构的校验样例。

## 转发时直接复制

> 请解压这个 ZIP，读取 `yibu-douyin-kit/README.md`，并把整个 `yibu-douyin-kit` 文件夹安装到你支持的 Skill 目录。安装后用这个 Skill 按一步规则拆解我接下来发的视频，或者分析视频作者的账号。数据来源默认走免费路径。现在先验证 Skill 能被找到。

## 安装

| 环境 | 安装方式 |
|---|---|
| Codex | 将整个文件夹复制到 `~/.agents/skills/yibu-douyin-kit/`，或当前项目的 `.agents/skills/yibu-douyin-kit/`。用 `$yibu-douyin-kit` 指定技能。如果已装过同名版，更新已有目录即可。 [Codex Skills 文档](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) |
| Claude Code | 将整个文件夹复制到 `~/.claude/skills/yibu-douyin-kit/` 或项目的 `.claude/skills/yibu-douyin-kit/`，用 `/yibu-douyin-kit` 调用。 [Claude Code Skills 文档](https://code.claude.com/docs/en/skills) |
| Claude 网页等支持导入的 Agent | 在平台的 Skills 管理页上传 ZIP。按平台要求开启代码执行。 [Claude Skills 帮助](https://support.claude.com/en/articles/12512180-use-skills-in-claude) |
| 其他能读取文件的 Agent | 解压，指定 Agent 先读 `SKILL.md`，然后按文中的相对路径加载规则。原生 Skill 安装位置由宿主决定。 |

列表里还看不到时，新开会话后再试。也可以直接给 Agent 指向解压后的 `SKILL.md`。

## 安装后这样说

- 用一步抖音百宝箱，按一步规则拆解这条视频，给我逐段报告和 JSON。［粘贴视频链接或附视频］
- 分析这个账号的内容套路，给出作品样本和互动依据。［粘贴主页链接或附样本数据］
- 分析上一条视频的作者账号，看看同类内容的收藏和评论有什么差异。

逐段拆解使用 10 项输出。人物、地点、产品形态展示、产品表达、动作、消费者的需求、时间点、景别和痛点共 79 个固定标签，另有文案定义判断依据。规则维护入口是 [taxonomy.json](references/taxonomy.json)，机器输出契约是 [analysis.schema.json](references/analysis.schema.json)。账号分析会列出用到的样本、系列、互动指标和标题结构。其他原版功能见 [SKILL.md](SKILL.md)。

## 素材、登录和费用

上传视频、截图、带时间轴字幕或其他已有资料即可离线分析。执行脚本与 JSON 校验需要 Python 3.8 或以上，生成照妖镜卡片另外需要 Python 的 Playwright 和 Chromium。用抖音链接取材时需要宿主具备可用的浏览器或官方 CLI，CLI 的安装和扫码见 [安装与登录](references/install-and-auth.md)。网页登录或 CLI 授权由接收者在自己的环境完成。能取到哪些信息由当时的页面访问状态和 CLI 能力决定。

视频和账号分析默认使用免费来源，Agent 自身额度按所在平台计算。

本项目基于 [花叔的抖音百宝箱](https://github.com/alchaincyf/huashu-douyin-kit)，保留 [原作 MIT 许可](LICENSE)。
