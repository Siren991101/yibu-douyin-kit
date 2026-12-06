# 一步抖音百宝箱

按固定维度拆解抖音视频，生成逐段中文报告和带证据的 JSON。也能从视频或主页找到作者，分析作品系列、互动结构、标题和发布节奏。

## 安装与使用

在本仓库的 **Releases** 页面下载 `yibu-douyin-kit-v0.2.0.zip`，发给能读取附件的 Agent，并让它解压、读取 `README.md`、安装整个 Skill 文件夹。也可以把本仓库的 [Skill 目录](yibu-douyin-kit/) 链接发给支持从 GitHub 安装 Skill 的 Agent。安装路径与运行条件见 [安装说明](yibu-douyin-kit/README.md)。

- 「用一步抖音百宝箱按一步规则拆解这条视频，给逐段报告和 JSON。」
- 「分析上一条视频的作者账号，给我作品样本、互动结构和内容套路。」

视频拆解采用 9 个枚举维度、79 个固定标签与一项文案定义判断依据。标签和注释见 [词表](yibu-douyin-kit/references/taxonomy.json)，输出格式见 [JSON Schema](yibu-douyin-kit/references/analysis.schema.json)。已有视频、截图或字幕可离线处理。链接取材默认用免费来源，取材范围随 Agent 的浏览器和官方 CLI 能力而定。

基于 [花叔的抖音百宝箱](https://github.com/alchaincyf/huashu-douyin-kit) 定制，保留 [原作 MIT 许可](LICENSE)。
