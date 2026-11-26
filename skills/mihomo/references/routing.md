# 出站与分流

## 从连接反查配置

一条连接先经过入站，再按 `rules` 从上往下匹配。命中的策略可以是内置出站（如 `DIRECT`、`REJECT`）、具名节点或代理组。组中的 `proxies` 引用节点或其他组，`use` 引用订阅集合。遇到节点缺失、组循环或规则失效时，沿这条引用链逐个核对名称。

## 节点、传输与链式代理

| 需求 | 写法与检查项 |
| --- | --- |
| 对接已有代理 | HTTP 用 `type: http`，SOCKS5 用 `socks5`；根据上游填写认证信息和 UDP 能力。Shadowsocks 的 `cipher`、`password` 必须与服务器一致。 |
| VMess、VLESS、Trojan | 根据服务端逐项匹配认证、TLS 和传输。WebSocket 使用 `network: ws` 和 `ws-opts`；HTTPUpgrade 分享链接在该版本映射为 WS 加 `ws-opts.v2ray-http-upgrade: true`。gRPC 对齐 `grpc-opts.grpc-service-name`。VLESS 的 REALITY 与 ECH 字段分别为 `reality-opts` 和 `ech-opts`。 |
| UDP 或专用出站 | Hysteria/Hysteria2、TUIC、Snell、ShadowQUIC、AnyTLS、Mieru、Sudoku 等各有独立参数。对照固定标签中的同类型示例，保留服务端给定的版本和证书要求。 |
| VPN 或组网 | 官方 v1.19.34 包含 WireGuard、OpenVPN、Tailscale、ZeroTier 和 EasyTier 出站。分别核实身份、地址和路由。MASQUE、TrustTunnel、SSH 等字段见对应协议文档。 |

完整类型可从该版本的出站解析器查到。TLS 服务端名称按协议使用 `sni` 或 `servername`；客户端握手指纹用 `client-fingerprint`，证书固定用 `fingerprint`。遇到证书错误，检查验证名、信任链和时间，保留订阅原有校验设置。[出站协议](https://wiki.metacubex.one/config/proxies/) · [出站类型枚举](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/adapter/parser.go)

要构建「客户端 → 入口 → 出口 → 目标」，让出口通过入口建立连接。如下片段中最终策略选 `Exit`。把域名和登录信息换成真实上游；若底层协议需要 UDP，还需确认前一跳提供相应能力。

```yaml
proxies:
  - name: Entry
    type: socks5
    server: entry.example.net
    port: 1080
  - name: Exit
    type: trojan
    server: exit.example.net
    port: 443
    password: "replace-with-server-password"
    dialer-proxy: Entry
rules:
  - MATCH,Exit
```

WireGuard/WARP 用于多跳时同样先画链路，防止前置组包含依赖它的出口。单 peer 的本地地址放在 `ip`、`ipv6`，对端通过 `server`、`port`、`public-key` 配置。多 peer 使用 `peers[]`，每项设置对端和 `allowed-ips`，可选 `pre-shared-key`。本地 `private-key` 和 `persistent-keepalive` 留在节点层。[WireGuard 配置](https://wiki.metacubex.one/config/proxies/wg/) · [固定版本字段](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/adapter/outbound/wireguard.go)

## 订阅与代理组

`proxy-providers` 的 `type` 可选 `http`、`file` 或 `inline`；相应数据来自 URL、核心数据目录下的文件或 `payload` 列表。配置多个订阅时使用不同缓存路径。`proxy` 控制谁去下载订阅，首次下载的出口必须已经可用。有加密订阅时在对应 provider 配置 `age-secret-key`。

`filter` 和 `exclude-filter` 针对节点名称。`use: [subscription]` 指定来源；只写正则不会自动引入订阅。筛选结果为空时，选一个符合需求的 `empty-fallback`，例如必须经过特定出口时可选 `REJECT`。可从控制器 `/providers/proxies` 与 `/proxies` 对比下载结果和组成员。

需要归一化节点名时，`override.proxy-name` 是按序执行的替换列表。YAML 的 `<<` 合并一层映射；子项再定义整个 `override` 时，要显式保留仍需要的嵌套字段。

```yaml
proxy-providers:
  subscription:
    type: http
    url: "https://subscription.example.invalid/nodes"
    interval: 86400
    override:
      proxy-name:
        - pattern: "^Hong Kong "
          target: "HK "
```

| 策略组 | 行为 |
| --- | --- |
| `select` | 手动选择。可用 `default-selected` 指定初始成员，并通过 `profile.store-selected` 保存选择。 |
| `url-test` | 按指定探测 URL 的延迟选取可用出口。`tolerance` 设置切换容差，单位为毫秒。测速只代表该节点到探测地址的情况。 |
| `fallback` | 优先选列表中靠前的可用节点。顺序应体现用户的主备意图。 |
| `load-balance` | `round-robin` 轮询；`consistent-hashing` 默认按目标散列；`sticky-sessions` 用源地址与目标为键暂存选择。按认证入站用户分配时使用 `hash-key: in-user`，见[版本说明](compatibility.md)。 |

订阅节点的健康检查在 provider 下配置 `health-check`。组选项 `interval` 的单位为秒，`timeout`、`tolerance` 的单位为毫秒。配置测速 URL 和期望状态码时，确认该 URL 真正返回相应状态。[代理集合](https://wiki.metacubex.one/config/proxy-providers/) · [代理组](https://wiki.metacubex.one/config/proxy-groups/)

## 规则顺序与数据格式

从精确例外写到大范围匹配，最后放 `MATCH`。`no-resolve` 让这条 IP 规则跳过主动解析；如果连接已经有目标 IP，规则仍可命中。局域网来源用 `SRC-IP-CIDR`，入站按 `IN-NAME`、`IN-USER` 或 `IN-PORT`，进程可按 `PROCESS-NAME` 或 `PROCESS-PATH` 匹配，进程信息能否取得受系统和权限影响。

```yaml
sub-rules:
  office:
    - DOMAIN-SUFFIX,internal.example,DIRECT
    - MATCH,Proxy
rules:
  - SUB-RULE,(SRC-IP-CIDR,192.168.20.0/24),office
  - AND,((NETWORK,UDP),(DST-PORT,443)),REJECT
  - MATCH,Proxy
```

此片段假设已有名为 `Proxy` 的策略；第二条主规则展示逻辑组合，仅在确实需要拦截该流量时采用。若监听器已用 `proxy` 强制出站，要先检查该设置，再判断规则是否有机会运行。[路由规则](https://wiki.metacubex.one/config/rules/)

| `behavior` | 源文件内容示例 | `format` |
| --- | --- | --- |
| `domain` | `+.example.org` | yaml、text、mrs |
| `ipcidr` | `192.0.2.0/24` | yaml、text、mrs |
| `classical` | `DOMAIN-SUFFIX,example.org`、`DST-PORT,443` 等条件，不带目标策略 | yaml、text |

YAML 规则源使用 `payload:` 列表。text 每行一条。域名通配与域名关键词、CIDR 与带 `IP-CIDR,` 前缀的 classical 规则，须按源文件实际内容区分。例如使用文件名带 `Classical.yaml` 的广告规则时，应检查其 `payload` 再选择 behavior。对 MRS 可用核心做往返验证：

```bash
mihomo convert-ruleset domain text domains.list domains.mrs
mihomo convert-ruleset domain mrs domains.mrs decoded.list
```

IP 文件把上面两处 `domain` 换成 `ipcidr`。核对解码结果包含所需条目，域名集压缩后顺序和条目表示可以变化。[规则集合](https://wiki.metacubex.one/config/rule-providers/) · [MRS 模板](../assets/mrs.yaml)
