# DNS、TUN 与嗅探

## 一次连接会用到哪些解析器

假设订阅节点名为 `edge.example.net`，浏览器访问 `shop.example.org`，加密 DNS 上游是 `https://dns.example.net/dns-query`。三个域名承担不同的角色。

| 问题 | 配置 | 检查重点 |
| --- | --- | --- |
| 去哪里连接 DNS 上游 | `default-nameserver` | 用能直接到达的 IP 形式解析器引导 `dns.example.net`。系统 DNS 如果又指回 mihomo，就会形成循环。 |
| 去哪里连接代理节点 | `proxy-server-nameserver` | 让 `edge.example.net` 在建立代理连接前就能解析。要按节点域名细分可用 `proxy-server-nameserver-policy`。 |
| 客户端查询目标域名 | `nameserver-policy`、`nameserver`、`fallback` | 命中 policy 时使用指定上游，普通查询使用默认解析器。fake-ip 模式下，客户端可能先收到供核心映射的地址。 |
| 直连出站需要真实目标 IP | `direct-nameserver` | 按网络和目标选择上游。配置 `direct-nameserver-follow-policy: true` 可让这里也使用匹配的域名策略。 |

`respect-rules: true` 让连接 DNS 上游的流量参与路由，出口由实际命中的规则决定。使用它时配置独立可达的 `proxy-server-nameserver`。也可给一个 DNS URL 指定已有的组，如 `'https://1.1.1.1/dns-query#Proxy'`。把节点域名引导到依赖同一节点的出口会使启动失败。[DNS 配置](https://wiki.metacubex.one/config/dns/) · [解析流程](https://wiki.metacubex.one/config/dns/diagram/)

常见的国内上游加备用解析器配置如下。使用 fallback 前要确认备用上游可达，启用 GeoIP 筛选时还需要可加载的数据库。

```yaml
dns:
  enable: true
  default-nameserver: [223.5.5.5]
  nameserver: [https://dns.alidns.com/dns-query, https://doh.pub/dns-query]
  fallback: [tls://1.1.1.1, tls://dns.google]
  fallback-filter:
    geoip: true
    geoip-code: CN
  proxy-server-nameserver: [223.5.5.5]
```

默认 fallback 可与普通上游并发查询，`fallback-filter` 影响采用哪类结果。`fallback-lazy-query: true` 可让核心先评估常规结果再决定是否查询备用上游。比较故障时记录命中策略、A/AAAA、所用上游和代理出口；仅凭解析器的国家不能推断原因。

## fake-ip、redir-host 与嗅探

`fake-ip` 为域名返回虚拟地址，后续连接需要回到持有映射的同一核心。`redir-host` 给客户端返回真实地址。如果仅打印机、局域网服务等需要真实地址，可在 fake-ip 模式下用域名例外。使用规则模式时按顺序返回 `real-ip` 或 `fake-ip`。

```yaml
dns:
  enable: true
  enhanced-mode: fake-ip
  nameserver: [223.5.5.5]
  fake-ip-filter-mode: rule
  fake-ip-filter:
    - DOMAIN-SUFFIX,lan,real-ip
    - DOMAIN-SUFFIX,local,real-ip
    - MATCH,fake-ip
```

需要辨认直接连 IP 的连接时，可按实际端口开启 `sniffer.sniff.HTTP`、`TLS` 或 `QUIC`。`override-destination` 会用嗅探域名替换原目标，先对比开启前后的路由和应用行为。需保留原目标或服务名称不可见时，可按域名、源地址或目标地址缩小范围。[域名嗅探](https://wiki.metacubex.one/config/sniff/)

## TUN 与系统 DNS

从 [Linux 桌面 TUN 模板](../assets/tun.yaml) 起步。`auto-route` 设置系统路由，`auto-detect-interface` 选择出站网卡。TUN 只会收到系统实际送进虚拟网卡的流量，`mode: rule` 仍可将流量分为直连和代理。

| 设置 | 调整时要检查的条件 |
| --- | --- |
| `stack` | `system` 使用系统栈，`gvisor` 使用用户态栈，`mixed` 的 TCP 使用系统栈、UDP 使用 gVisor。v1.19.31 增加 `mips`。按当前构建、网络和应用验证。 |
| `dns-hijack` | 将匹配的 DNS 请求交给内部 DNS 模块，分别考虑 UDP 和 TCP 53。应用自带 DoH 不使用 53 端口。 |
| `dns-mode` | v1.19.33 起，`disabled` 保留系统 DNS，`native` 将 TUN 地址设为系统 DNS，`hijack` 还拦截发往其他接口的 53 端口流量。附加拦截在 Linux 需要 `auto-redirect`，Windows 需要 `strict-route`。留空沿用旧行为。 |
| `auto-redirect`、地址排除 | Linux 路由器检查防火墙和自动路由。用 `route-exclude-address` 保留需绕开的网段。使用地址集合时核对相应 ipcidr provider 和平台支持。 |
| 多网卡与分应用 | 检查实际默认出口。Linux/Android 可按 UID 过滤，Android 可用 `include-package` 或 `exclude-package`。macOS 自定义设备名使用 `utun` 前缀。 |

验证时从实际应用发起请求，结合系统路由、系统解析器和核心日志确认。Linux 上可先用 `ip rule`、`ip route get <目标IP>` 查看路由，使用 systemd-resolved 时可用 `resolvectl status` 检查 DNS。目标连接需要穿过 TUN 才能作为透明接管的证据。[TUN 配置](https://wiki.metacubex.one/config/inbound/tun/) · [固定版本示例](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/docs/config.yaml)
