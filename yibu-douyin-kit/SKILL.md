---
name: yibu-douyin-kit
description: "一步抖音百宝箱。按固定维度逐段拆解抖音链接、本地视频、截图或文稿，交付带证据的中文标注和可校验 JSON。也支持从主页或上一条视频找到作者，分析作品系列、互动结构和标题套路，以及使用抖音开放 CLI 查热点、复盘和准备投稿。用户说一步拆解、按我的规则打标签或分析这个抖音账号时使用。"
license: MIT
metadata:
  version: "0.2.0"
  upstream_repository: "https://github.com/alchaincyf/huashu-douyin-kit"
---

# 一步抖音百宝箱

按任务读取下表对应的规则。脚本路径相对于本 `SKILL.md` 所在目录，下文用 `$SKILL_DIR` 指代该目录。

| 模式 | 典型请求 | 工作流 | 脚本与规则文件 |
|---|---|---|---|
| 自定义拆解 | 按我的规则拆解这条视频 | 以镜头或语义片段填写 9 个枚举维度和 1 项文案判断依据，交付中文报告及可校验 JSON | [拆解规则](references/video-breakdown.md) · [词表](references/taxonomy.json) · `breakdown.py`、`validate_analysis.py` |
| 对标账号 | 分析这个账号、分析上一条视频的作者 | 核对作者，从同作者作品样本分析系列、互动、标题和节奏 | [账号分析](references/account-analysis.md) · 公共页面或 `account.py` |
| 照妖镜 | 看看我平时刷什么 | 分析自己的观看、点赞、收藏、关注，生成汇总分享卡 | [照妖镜](references/mirror.md) · `collect.py`、`mirror_stats.py`、`render_card.py` |
| 今日抖音 | 今天抖音有什么值得看 | 按兴趣查近期作品并写速览 | [今日抖音](references/daily-digest.md) · `digest.py` |
| 热点 | 找关键词热点 | 查近期关键词作品并归纳选题 | [热点](references/trends.md) · `hot.py` |
| 作品复盘 | 复盘我发过的作品 | 汇总互动、导出 CSV、对比快照 | [复盘](references/review.md) · `works.py` |
| 发布助手 | 准备好这条视频发抖音 | 确认后上传素材并生成投稿参数 | [发布](references/publishing.md) · `publish_prep.py` |
| 分身上岗 | 配置抖音 AI 分身 | 创建分身、维护人设、配置场景 | [分身](references/avatar.md) · CLI `avatar` |

## 选择数据来源

- 用户提供了视频、截图、字幕、文稿或账号样本时，直接使用。拆解、统计和 JSON 校验均可离线执行。视觉标签和文案标签各用对应证据。
- 链接取材优先用 Agent 当前可以访问的抖音公开页面或已授权的官方 CLI。先检查 CLI 版本和所需命令的帮助。只有确实需要 CLI 时才按 [安装与登录](references/install-and-auth.md) 安装并扫码。版本差异见 [接口经验](experience/interface-notes.md)，能力问题见 [能力边界](references/capabilities.md)。
- 视频和账号分析默认使用免费数据来源。素材访问失败时，说明缺失并完成可验证的部分。额外付费接口须经用户明确同意。浏览器遵循正常页面访问流程。
- 分析使用观察到的数据和证据，给出数据来源、样本口径和缺失。素材与结果保存在当前任务目录或用户指定位置，分享只带用户确认的材料。登录由浏览器或官方 CLI 自己管理。

## 涉及抖音账号的写操作

- 上传、投稿、发评论、回评论、创建分身、修改人设和开通场景前，先让用户审阅具体内容和目标，再执行。发布脚本生成投稿参数后停下，实际发布须由用户明确确认。
- 写请求超时或返回 `WRITE_OUTCOME_UNKNOWN` 时，先回读真实状态，避免重复写入。回评论前查看该评论已有回复，跳过已回复的项目。
- 依平台规则标识 AI 生成内容，禁止批量营销、刷量刷评、冒充及批量自动评论。照妖镜和今日抖音的原始个人历史保存在用户指定的本地工作位置，分享卡只带用户同意披露的汇总。

本定制版保留花叔上游原作的版权和 MIT 许可。详见 [项目来源](references/about-author.md) 和 [LICENSE](LICENSE)。
