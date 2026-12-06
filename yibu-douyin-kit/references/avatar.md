# 分身上岗

抖音 AI 分身＝用你的人设和音色，替你在「私聊、AI聊天、评论」里跟粉丝互动。CLI 能建分身、改人设、录音色、开关场景，还能部署自己写的 Agent（high-code-avatar）。

## 第一次建之前，必须让用户知道协议里的三件事

创建要同意《AI分身生成服务协议》（服务端会返回链接，给用户看原文）。重点：
1. 第三条第4款：授权抖音在各种媒介宣传时使用你的形象、姓名、AI分身、背景资料、运营数据，可许可第三方，期限到永久停用后满3年。
2. 第四条第10款：用自有或第三方模型生成分身回复，要先取得抖音同意并另签协议。所以「自建 Agent 接自己的模型」不是装好就能上。
3. 开通后会自动开启「AI经纪人」；分身功能以后可能收费。
用户明确同意后才 `avatar agreement confirm --agreed --yes`。

## 推荐路线：女娲人设＋抖音内置模型

1. `avatar create --yes`（不给人设时，抖音会根据已发布作品自动生成，约3分钟）。报 `WRITE_OUTCOME_UNKNOWN` 时用 `high-code-avatar get` 看 `Exists`，别重建。
2. `avatar profile get` 读自动人设，存一份。
3. 如果有这个人的女娲/perspective skill，把它压成一份人设（身份、怎么想、怎么说、红线），先给用户看，再 `avatar profile update --data @profile.json --yes`。人设里必须写：被问是不是真人时承认是 AI 分身；不替本人答应商务、报价、加微信；不编造数字。
4. 自动版和蒸馏版并排对比给用户看，这本身就是好内容。

## 场景开通（对外，要用户逐个点头）

`avatar biz list` 看现状；`avatar biz activate --biz-id comment|format|im_doppe_single_chat --yes` 开通（评论／AI聊天／私聊），默认走抖音内部服务（`--is-douyin-cli-external-biz-id` 不加）。开通后真实粉丝会跟分身对话，所以：先只开一个场景、试运行、看记录，再扩。关闭：`avatar biz close --biz-id <场景> --yes`。

2026-12-04 实测：
- 第一次开通返回 HTTP 502，`biz list` 回读为空，重发后成功。写操作报错先回读，不盲目重发。
- 开通「评论」10分钟后，之前的20条旧评论一条都没补回：场景只接开通之后的新消息。
- 分身回复只能靠场景，没有「让分身回这一条」的命令。用户说「用分身回最近N条评论」时，先讲清楚两条路：开场景（持续、只管新评论）或按分身人设代写、用 `comment reply` 以本人账号逐条回（一次性、可控）。
- 代写前用 `comment reply-list` 查本人是否已经回过（实测20条里有3条早回过）；版权、钱、合作、隐私类评论不代回。
- 私信 CLI 读不到也发不了；网页创作者中心「私信管理」能读，但部分新类型消息网页显示不了。

## 自建 Agent（进阶）

`high-code-avatar get` 拿模板（Node 18，写 `chat`/`single_chat`/`onboarding`/`suggestions`/`comment` 五个函数，每次请求 30 秒预算，可回文字、卡片、商品、作品）。改完打 ZIP → `code upload` → `publish start` → `publish status` 等 `DEPLOYED` → 场景切换到外部服务。接模型前先过上面第2条协议。
