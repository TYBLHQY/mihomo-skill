---
name: mihomo
description: 编写、审查和迁移 Mihomo（Clash Meta／虚空终端）配置，或排查其订阅、分流、DNS、TUN 和代理连接问题。适用于使用该核心的客户端与路由器。
---

# Mihomo 配置与排查

先确定实际加载配置的核心、版本和入口。独立核心运行 `mihomo -v`，GUI 用户可从内核日志或控制器 `GET /version` 查看。GUI 的应用版本与内嵌核心可能不同，订阅更新也可能覆盖生成的配置。询问或检查当前配置时，隐去订阅令牌、私钥、密码和控制器密钥。

## 从场景选择配置

每个模板都是独立的 `config.yaml`。把 `subscription.example.invalid` 的示例 URL 换成用户自己的订阅，保留原有节点、规则优先级和分组名称，按实际网络调整端口、网段和 DNS。两个 MRS 模板首次取规则集需要能连到其数据源。

| 场景 | 起点 | 需要确认 |
| --- | --- | --- |
| 应用手动设置 HTTP/SOCKS | [本机混合端口](assets/local-proxy.yaml) | 应用指向回环地址和混合端口 |
| Linux 桌面透明接管，按规则分流 | [TUN 与 fake-ip](assets/tun.yaml) | 虚拟网卡权限、默认出口、DNS 接管 |
| 局域网设备手动使用代理 | [局域网共享](assets/lan.yaml) | 替换绑定地址、许可网段和认证口令 |
| 根据服务和地区选择节点 | [地区与服务分组](assets/regional.yaml) | 节点名称能命中地区筛选，Geo 数据可加载 |
| 使用独立更新的域名和 IP 数据 | [纯 MRS 规则集](assets/mrs.yaml) | 域名用 `domain`，地址段用 `ipcidr` |

## 按问题查阅

- 订阅、代理组、链式代理、节点 TLS 与 WireGuard、规则优先级和规则集格式，见[出站与分流](references/routing.md)。
- 解析节点域名、fake-ip、分流 DNS、平台路由和嗅探，见[DNS 与 TUN](references/dns-tun.md)。
- 安装与启动、控制器、监听、Geo 更新、age 和按现象诊断，见[运行与排障](references/operations.md)。
- 从旧配置迁移、核对官方版本与 Smart 分支能力，见[版本与迁移](references/compatibility.md)。

## 验证交付

1. 用目标核心执行 `mihomo -t -d "$workdir" -f "$config"`，两个变量分别指向测试数据目录和候选 YAML 的绝对路径。检查退出状态和日志。遇到缺数据、已移除字段或特定分支选项时，核对该版本的实现。
2. 对规则变化写出一条预期命中和一条对照流量。运行验证时，从实际应用或指定代理端口访问目标，记录应用结果，再用连接记录或日志核对入站、命中规则和最终出站。解析通过、订阅加载、节点测速和目标可访问各自需要对应证据。
3. 修改运行中的配置前保存可恢复的原文件和相关选择。临时切换的组在测试结束后恢复并回读。用户仅要求生成配置时，交付 YAML、需要替换的值及已完成的检查。

本文的兼容性基线是 [MetaCubeX/mihomo v1.19.34](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.34)。其他版本可对照[官方配置手册](https://wiki.metacubex.one/config/)和相应标签的 `docs/config.yaml`。
