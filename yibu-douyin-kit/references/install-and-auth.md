# 安装与登录

安装指南（只认这个地址，别装来源不明的版本）：
https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md

macOS / Linux：
```sh
tmp_dir="$(mktemp -d)"
curl --fail --location --proto '=https' --proto-redir '=https' \
  'https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/install.sh' \
  --output "$tmp_dir/install.sh" && sh "$tmp_dir/install.sh"
export PATH="$HOME/.local/bin:$PATH"
```
装完 CLI 在 `~/.local/bin/douyin-open-cli`，CLI 自带的 Skill 在 `~/.agents/skills/douyin-open-cli/`（参数细节查它）。

下载太慢超时：先单独下载 `douyin-open-cli-<版本>-<os>-<arch>.tar.gz` 和 `SHA256SUMS-<版本>`，核对校验和，放进一个目录（再写一个 `VERSION` 文件），`sh install.sh --archive-dir 那个目录`。

登录（agent 用非阻塞流程）：
```sh
douyin-open-cli auth login --begin      # 返回 qr_image_path
# 把 PNG 直接展示给用户（不是只给路径），等他说扫完
douyin-open-cli auth login --complete
douyin-open-cli auth status             # logged_in=true 才算成功
```
二维码约 10 分钟过期，过期就重新 `--begin`。撤销授权：抖音「设置—授权管理」。

使用前让用户知道：一次授权拿到全部默认权限（含观看/搜索历史、发布、分身）；CLI 内置设备 SDK 会上报指标。
