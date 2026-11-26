# Mihomo Skill

面向 Mihomo（原 Clash.Meta）的中文配置与排障技能，可用于 Claude Code 和支持 Agent Skills 的工具。仓库提供五份独立 YAML，涵盖本机 HTTP/SOCKS、桌面 TUN、局域网共享、地区与服务分流，以及纯 MRS 规则集。[技能入口](skills/mihomo/SKILL.md)

配置与命令按 **MetaCubeX/mihomo v1.19.34** 核对（2026-11-26）。旧配置迁移、v1.19.31 至 v1.19.34 的相关变化，以及 Smart 分支的适用范围见[版本与迁移](skills/mihomo/references/compatibility.md)。[上游发布记录](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.34)

## 安装与使用

在 Claude Code 会话中添加本仓库的 marketplace 并安装插件：

```text
/plugin marketplace add TYBLHQY/mihomo-skill
/plugin install mihomo-skill@tyblhqy-mihomo
```

Claude Code 2.1.275 起也支持一步安装：

```text
/plugin install mihomo-skill --marketplace TYBLHQY/mihomo-skill
```

从插件调用技能：

```text
/mihomo-skill:mihomo 帮我检查为什么局域网域名没有走直连
```

更新已安装的插件可在终端执行：

```bash
claude plugin marketplace update tyblhqy-mihomo
claude plugin update mihomo-skill@tyblhqy-mihomo
```

也可通过 Skills CLI 安装到项目。全局安装在 add 命令后加 `-g`。手动安装请复制整个 `skills/mihomo/` 目录，以包含参考文档和模板。

```bash
npx skills add TYBLHQY/mihomo-skill --skill mihomo
npx skills update mihomo
```

## 配置与排障

| 从这里开始 | 主要内容 |
| --- | --- |
| [五个场景模板](skills/mihomo/assets/) | 每份均可单独用作 `config.yaml`；使用前替换示例订阅及本机参数 |
| [出站与分流](skills/mihomo/references/routing.md) | 订阅、代理组、链式代理、WireGuard、路由规则与规则集格式 |
| [DNS 与 TUN](skills/mihomo/references/dns-tun.md) | 节点域名引导解析、fake-ip 例外、系统 DNS、路由和嗅探 |
| [运行与排障](skills/mihomo/references/operations.md) | 核心启动、入站和控制器、按现象诊断、age 与 Geo 更新 |

## 复现检查

需要目标版本的 `mihomo`、Python 3 和 PyYAML。在仓库根目录运行：

```bash
python3 evals/check_templates.py --check-mrs
```

脚本在临时数据目录对每个模板运行 `mihomo -t`。地区模板需要 Geo 数据，可从核心的默认来源下载，也可加 `--geo-dir /path/to/data` 复用已有的 `GeoSite.dat` 和 `geoip.metadb`。加 `--check-mrs` 会额外下载每个不同的远程 MRS，用模板声明的类型解码并检查内容非空。省略该参数只做配置和类型检查。测试不会启用 TUN 或连接示例订阅。

[技能评估用例](evals/evals.json)包含场景、输入和可核对的预期结果，可用于单独评估模型作答。配置加载、规则数据读取、实际网站访问应分别验证。

[MIT 许可证](LICENSE)
