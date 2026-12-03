# 远程开机与网络保活（Remote Boot）

让一台**常供电的路由器/小盒子**成为远程中继：人在外面经 Tailscale 到达中继，中继在本地 LAN 发 WoL 魔术包唤醒台式机；中继同时负责网络掉线后的自动重新认证与保活。

```
手机 / 笔记本 ──Tailscale──> 常开中继（路由器 / 小盒子）
                                   │ SSH（仅密钥）
                                   │ wake-pc.sh → etherwake → WoL 魔术包
                                   ▼
                             台式机（有线，S5 待机供电）
                                   │ 启动后自己的 Tailscale / Sunshine 上线
                                   ▼
                             继续使用现有远控
```

## 两条路线

| 路线 | 说明 | 公开性 |
|---|---|---|
| A. 官方 OpenWrt（推荐） | 给支持的设备刷官方 OpenWrt，装 Tailscale + dropbear + etherwake + `wake-pc.sh` | 完全公开、可复现，见 `docs/runbook-openwrt.md` |
| B. 免刷机 | 实机验证过依赖厂商未公开调试入口的路线；步骤不公开，避免传播厂商后门用法 | 不收录 |
| C. 独立中继 | 不想刷机也不碰原厂系统：用树莓派 / 迷你主机 / 旧手机（Termux）做常开中继，跑同一套 WoL + Tailscale 逻辑 | 公开、推荐替代 |

本目录包含路线 A（及 C 复用）的脚本与参考资料；固件二进制不随仓库分发，由官方 manifest 下载并校验。

## 前置条件

- 目标电脑：**有线**连接；BIOS 与网卡允许 WoL（含 S5/关机唤醒）；与中继处于**同一二层广播域**（避开二级 NAT、访客网、端口隔离）。
- 中继：常供电；能运行 SSH、Tailscale、`etherwake`（或等价工具）。
- Tailscale 账号；目标机与中继各自登录同一 Tailnet。
- 校园网/单位网保活：使用所在网络**官方客户端或自建门户登录脚本**，凭据只保存在设备本地 root-only 文件，仓库不含任何账号密码。

## 最小步骤（OpenWrt）

1. 核对型号与分区，仅使用官方镜像；`python scripts/download_firmware.py` 下载并按 manifest 校验 SHA-256。
2. 按 `docs/runbook-openwrt.md` 串口/TFTP 临时启动 → 备份原厂分区 → sysupgrade 正式写入 → 关闭 DHCP、设静态管理 IP，再接入家庭 LAN。
3. 安装 `tailscale`、`etherwake`；Dropbear 关闭密码登录，只留 SSH 公钥。
4. 部署 `scripts/wake-pc.sh` 到 `/usr/bin/wake-pc`，按 `config/wol.conf.example` 写 `/etc/wol.conf`（root-only）。
5. 先在同一 LAN 测试，再从 Tailscale 测试；手机快捷指令执行 `ssh root@<中继Tailscale-IP> /usr/bin/wake-pc`。
6. 保活：按 `docs/keepalive.md` 用官方客户端或门户脚本 + 定时探测；不要高频重试，不把凭据写入仓库。

## 安全边界

- 不开放公网管理端口（WAN 侧 Telnet/HTTP/HTTPS 一律关闭），只经 Tailscale 到达。
- SSH 仅密钥；root 密码登录关闭；防火墙只放行 Tailscale 接口上的 22 端口。
- WoL 只在本地 LAN 广播，不需要公网 UDP 9，不做 DMZ/UPnP。
- 固件只来自官方地址并校验哈希；不刷第三方 Bootloader，不做超频。
- 保活遵守所在网络的使用规定；不使用他人账号，不共享凭据。

## 排查要点

| 现象 | 优先检查 |
|---|---|
| 发包成功但电脑不醒 | 有线 MAC 是否为目标网卡、是否同一二层域、BIOS/网卡 WoL、S5 供电（ErP） |
| Tailscale 能 ping 不通 SSH | 防火墙是否只放行 Tailscale 接口、Dropbear 是否监听、密钥是否授权 |
| 中继掉线后不恢复 | 保活脚本日志、认证页面是否变更、是否触发风控/验证码 |
| 刷机后管理地址冲突 | 中继 DHCP 是否关闭、静态 IP 是否与主网关同段且未占用 |

## 验收

- 从外网（手机蜂窝网络）经 Tailscale 执行一次唤醒，目标机从 S5 启动并远控上线。
- 中继重启后 Tailscale、Dropbear、保活服务自动恢复。
- 关闭公网管理端口后，外部扫描不可达；仅 Tailnet 内可 SSH。
- 记录实际参数到本地（不入库）：中继 Tailscale IP、目标有线 MAC、接口名、固件版本。
