# 版本与迁移

以安装的核心版本为准。下表以 2026-11-26 查到的官方稳定版 v1.19.34 为核对基线。查看固定标签的配置示例，可以避开滚动文档提前收录的开发版选项。[稳定版配置示例](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/docs/config.yaml)

| 版本 | 对配置的影响 |
| --- | --- |
| [v1.19.34](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.34) | Snell 入站和出站支持 `version: 6`。Shadowsocks 监听器支持多用户。CLI 新增 `mihomo generate ss-password 128`，位数还可选 256 或 512，具体长度取决于 cipher。 |
| [v1.19.33](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.33) | 新增 `tun.dns-mode`。可选 `disabled`、`native`、`hijack`，留空沿用原行为。平台前提见 [DNS 与 TUN](dns-tun.md)。 |
| [v1.19.32](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.32) | 负载均衡组支持 `hash-key: in-user`。使用认证入站用户名作为哈希键，适用于 `consistent-hashing` 和 `sticky-sessions`。匿名连接回退到原策略。`round-robin` 搭配此字段会报错。 |
| [v1.19.31](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.31) | 新增 `easytier` 出站和 `tun.stack: mips`。旧设备上需同时核对 GUI 实际内核版本与构建选项。 |

## 旧配置迁移

| 旧写法或现象 | 迁移方法 |
| --- | --- |
| `proxy-groups[].type: relay` | 官方核心会拒绝这个组。链路「客户端 → A → B → 目标」在出站 B 上写 `dialer-proxy: A`，让规则选择 B。多条链复用同一出口时，为各条链建立独立的出口节点名。[代理组解析器](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/adapter/outboundgroup/parser.go) |
| `global-client-fingerprint: chrome` | v1.19.27 移除全局项。需要模拟客户端握手时，在支持该选项的节点上配置 `client-fingerprint: chrome`。`fingerprint` 单独用于证书指纹校验。旧全局项可能只记错误日志，`-t` 仍成功。[发布记录](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.27) |
| 在代理组配置 `interface-name`、`routing-mark` 或 `dialer-proxy` | v1.19.34 在解析时会记错误日志。将所需设置移到实际拨号的节点上，核对订阅生成的每个节点是否继承了预期设置。[解析器](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/adapter/outboundgroup/parser.go) |
| `format: mrs` 与 `behavior: classical` 同时出现 | 先检查规则原文。混合类型保留 classical 并用 YAML 或 text；纯域名、纯 CIDR 可各自转换为 MRS。后缀相同的二进制文件也需要匹配其内部类型。[MRS 读取实现](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/rules/provider/mrs_reader.go) |
| `type: socks` 写在出站 | SOCKS 出站用 `socks5`，`listeners` 中的 SOCKS 入站用 `socks`。[出站解析器](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/adapter/parser.go) |
| `mihomo -update-geo` | 独立核心 v1.19.34 支持 `geo-auto-update`、`geo-update-interval` 和控制器 `POST /configs/geo`。手动刷新会写入核心的数据目录。[控制器实现](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/hub/route/configs.go) |

### Smart 分支

如果配置包含 `type: smart`，先核实二进制是否来自支持 Smart 的分支，如 vernesong/mihomo。沿用该分支时按其版本核对 LightGBM、数据收集及模型配置。迁回官方稳定版时，按需求改成 `url-test`（延迟）或 `fallback`（节点优先级），移除分支专用项，并告知用户选择策略会改变。[Smart 分支](https://github.com/vernesong/mihomo) · [官方代理组](https://wiki.metacubex.one/config/proxy-groups/)

保留 Smart 分支时，`uselightgbm` 和 `collectdata` 是独立的组选项。迁移既有配置要分别核对模型使用和数据收集意图，再处理 `policy-priority` 与采样配置。仅从组类型推断是否启用了模型，会误判实际行为。[Smart 分支字段定义](https://github.com/vernesong/mihomo/blob/1348c4d2dee81f6941443b3d8b8a78a602b3d89c/adapter/outboundgroup/smart.go)
