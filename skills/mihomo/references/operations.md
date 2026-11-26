# 运行与排障

## 启动与配置来源

独立核心按系统和 CPU 架构从官方发布页选取构建。GUI、OpenWrt 包或系统服务可能使用另一个二进制、数据目录或订阅合并结果。先查看进程启动参数和最终加载配置；Linux 的 systemd 服务可查看 `systemctl cat <服务名>` 与 `journalctl -u <服务名>`。[官方发布](https://github.com/MetaCubeX/mihomo/releases) · [客户端列表](https://wiki.metacubex.one/startup/client/client/)

```bash
mihomo -v
mihomo -h
mihomo -t -d /path/to/test-data -f /absolute/path/to/config.yaml
# 准备好对应权限和端口后再启动
mihomo -d /path/to/data -f /absolute/path/to/config.yaml
```

`-d` 给出 provider 缓存、Geo 数据和运行状态的目录。显式传入配置绝对路径，避免当前工作目录不同导致读取另一份文件。测试副本若要使用 file provider 或已有的 Geo 数据，将其按相对路径复制到测试目录中。

## 监听和控制器

`mixed-port` 可同时接受 HTTP 和 SOCKS。若另配 `port` 或 `socks-port`，应使用不同的端口。局域网共享用专用 LAN 地址、相应网段和代理认证，见[局域网模板](../assets/lan.yaml)。`authentication` 和 `skip-auth-prefixes` 影响代理入口，控制器通过独立的 `secret` 认证。运行本地面板可配置 `external-controller: 127.0.0.1:9090` 和 `external-ui: ui`，把面板放到核心数据目录下的 `ui/`。

为不同应用提供固定出口，可给每个监听器命名并绑定回环地址。下面的 `Work` 须替换为已有节点或组；需要按域名分流时，可移除 `proxy` 并在主规则中按 `IN-NAME,work-in,...` 匹配。

```yaml
listeners:
  - name: work-in
    type: mixed
    listen: 127.0.0.1
    port: 17891
    proxy: Work
```

加密入站须核对相应协议的 `users`、TLS 和密钥格式。v1.19.34 的 Shadowsocks 多用户入站在支持的传统 AEAD cipher 下留空服务端 password，并为每个用户配置独立密码。对于 `2022-blake3-aes-*`，保留服务端 PSK 和用户 PSK，客户端使用 `服务端PSK:用户PSK`。用户名可供 `IN-USER` 分流。Snell 的两端也要使用彼此支持的协议版本。[入站示例与字段](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/docs/config.yaml)

需要转发特定地址和端口时可用 `tunnels` 配置监听地址、目标、TCP/UDP 与出站；需要核心同步时间时使用 `ntp`，写系统时间另需权限。实验性开关根据具体兼容问题和目标版本选用。[官方配置索引](https://wiki.metacubex.one/config/)

## 控制器能提供哪些证据

下列 GET 路径相对于实际控制器。启用认证时发送 `Authorization: Bearer <secret>`。只读排查先看用户正在使用的实例；连接列表可能包含其他应用的域名和进程，摘录时只保留相关字段。[控制器 API](https://wiki.metacubex.one/api/)

| 请求 | 可观察内容 |
| --- | --- |
| `GET /version`、`GET /configs` | 核心版本、运行模式和公开的运行时配置字段。 |
| `GET /providers/proxies`、`GET /proxies` | 各 provider 的节点，以及组的实际成员与当前选择。 |
| `GET /providers/rules`、`GET /rules` | 规则集是否加载、条目数、活动规则顺序。 |
| `GET /connections` | 活跃连接的入站元数据、目标、命中规则和出站链。短连接可能在采样前关闭，可结合日志。 |

要区分站点故障与代理故障，可从**实际代理端口**请求同一目标并记录 HTTP 状态、必要响应内容和所用出口。命令行测试显式指定代理，并避免本地 `NO_PROXY` 覆盖该目标：

```bash
curl --noproxy '' --proxy http://127.0.0.1:7890 -sS -o /dev/null \
  -w '%{http_code}\n' https://example.org/
```

一次 403 表明该次 HTTP 请求收到了拒绝响应。若目标是验证登录或内容可用，还需检查对应页面或接口。面板的延迟成功只覆盖其测速 URL。临时切换出口后回读原组选择并恢复。

## 按现象缩小范围

| 现象 | 下一项检查 |
| --- | --- |
| 测试配置通过，但运行时起不来 | 查看实际 `listen` 地址是否存在、端口是否被占用，TUN 是否有权限。读取启动日志中的第一个错误。 |
| 订阅成功但组为空 | 对照 provider 的节点名、组的 `use`、过滤正则与 `exclude-type`。单独检查健康探测 URL。 |
| 规则配置在磁盘上，连接仍走错组 | 查看运行模式、固定出口监听器、活动规则顺序、旧连接和 Geo/provider 内容。用新建连接复测。 |
| TUN 启用后只有部分应用失败 | 分别查系统路由、IPv4/IPv6、应用 DoH、UDP、fake-ip 例外以及代理端点的引导解析。见 [DNS 与 TUN](dns-tun.md)。 |
| 提示证书或握手错误 | 比对时间、服务端名称、信任链、协议传输参数。服务端证书指纹与客户端握手指纹分别处理。 |
| 内存或耗电变化 | 在相同流量下比较 RSS、连接数、测速频率及日志量。Geo 数据按使用的数据库与 loader 检查，耗电按平台实测。 |

## 加密和维护命令

`mihomo age keygen` 生成密钥，支持的接收者还可用 `keygen-pq`。在本地保存私钥，再用公钥加密。加密订阅通过 provider 的 `age-secret-key` 解密；加密主配置可查看目标核心 `-age-secret-key` 启动参数。命令行传参可能被本机进程列表记录。[固定版本 age 实现](https://github.com/MetaCubeX/mihomo/blob/v1.19.34/component/age/age.go)

```bash
mihomo age encrypt "$recipient" config.yaml config.yaml.age
mihomo age decrypt "$identity" config.yaml.age recovered.yaml
```

Geo 数据可通过 `geo-auto-update: true` 与 `geo-update-interval`（小时）定期更新。独立核心手动更新支持 `POST /configs/geo`。MRS 规则集则由各自 provider 的 `interval`（秒）更新。[版本与迁移](compatibility.md)
