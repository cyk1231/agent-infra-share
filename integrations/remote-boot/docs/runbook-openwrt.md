# OpenWrt 路线 Runbook（通用版）

> 适用于官方 OpenWrt 支持的设备（示例：H3C TX1801 Plus / ramips mt7621）。所有参数用占位符，现场读取确认。

## 0. 范围与风险

- 本路线会**改写路由器固件**。先备份原厂分区，确认设备型号与镜像完全匹配；刷错会变砖。
- 串口/TFTP 步骤需要 USB-TTL（TX/RX 为 3.3V 电平）与一台有线部署电脑。
- 不在无人接应时操作唯一远控链路；不把生产网卡拔掉来刷机。

## 1. 准备

- 设备与电源、网线、USB-TTL、杜邦线/探针、部署电脑。
- 官方镜像：运行 `python scripts/download_firmware.py`，按 `firmware_manifest.json` 校验 SHA-256；不使用第三方镜像。
- 部署电脑：Python 3.9+、OpenSSH；TFTP/串口步骤安装 `pyserial`、`tftpy`。

## 2. 隔离刷机网络

1. 路由器只接部署电脑，不接家庭主网。
2. 部署电脑刷机网卡设为静态：`192.168.99.10/24`，网关/DNS 留空，记录原设置。
3. 启动 TFTP：`python -c "import tftpy; tftpy.TftpServer('firmware').listen('192.168.99.10', 69)"`。
4. 如防火墙拦截，仅为该 Python 进程临时放行 UDP（刷完删除规则），不要关闭整个防火墙。

## 3. 串口与 RAM 启动

1. 串口参数 `115200 8N1`，无硬件流控；只接 GND/TX/RX，**VCC 不接**。
2. 路由器独立上电，进入 U-Boot 后通过 TFTP 加载 initramfs 并 `bootm`（具体地址以设备 U-Boot 提示为准）。
3. 临时系统起来后先确认板型、分区表与 NAND 容量，再继续。

## 4. 备份与正式写入

1. 备份原厂 MTD 分区到部署电脑（`scripts/backup_mtd.py`，按 `/proc/mtd` 现场定位）。
2. 上传 sysupgrade 镜像并校验哈希，执行 `sysupgrade`；重启后确认从闪存启动、overlay 可写。
3. 关闭中继 DHCP，设置与主网关同段且未被占用的静态管理 IP；接回家庭 LAN 的同一交换机/广播域。

## 5. Tailscale 与 SSH

1. 安装 `tailscale`，登录 Tailnet；确认获得 `100.x` 地址。
2. 安装 `etherwake`；`opkg update && opkg install etherwake`（或镜像自带包管理器）。
3. Dropbear：仅公钥登录，关闭密码与 root 密码登录。
4. 防火墙：只允许 Tailscale 接口访问 22；不开放 WAN 侧管理端口。

## 6. 部署唤醒脚本

```sh
scp scripts/wake-pc.sh root@<RELAY_TS_IP>:/usr/bin/wake-pc
ssh root@<RELAY_TS_IP> 'chmod 755 /usr/bin/wake-pc'
```

在路由器上创建 `/etc/wol.conf`（root-only，`chmod 600`）：

```sh
TARGET_MAC="AA:BB:CC:DD:EE:FF"   # 目标机有线网卡
WOL_IFACE="br-lan"               # 与目标机同一广播域的接口
```

测试：

```sh
ssh root@<RELAY_TS_IP> /usr/bin/wake-pc   # 先在同一 LAN 验证，再切蜂窝网络验证
```

脚本返回的是「已发包」，不是「已开机」；必须做一次真实的 S5 唤醒验收。

## 7. 手机一键入口

- iOS 快捷指令：通过 SSH 执行 `/usr/bin/wake-pc`，主机填中继的 Tailscale IP，端口 22，使用密钥。
- 或部署一个仅 Tailnet 可达的极简网页按钮（不要在公网暴露）。

## 8. 验收清单

- [ ] 外网蜂窝网络 → Tailscale → 中继 SSH 可用
- [ ] 执行 wake-pc 后目标机从 S5 启动，远控上线
- [ ] 中继重启后 Tailscale/SSH/保活自动恢复
- [ ] WAN 侧无管理端口暴露
- [ ] 原厂分区备份可读、固件哈希匹配
- [ ] 实际参数仅记录在本地，不提交仓库

## 9. 回滚

- 保留原厂分区备份与官方恢复方式；刷机失败时按设备 U-Boot 恢复流程处理。
- 不删除备份；不反复试刷不同版本。
