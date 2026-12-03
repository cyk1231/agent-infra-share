# 网络保活（通用版）

用于需要网页/客户端认证的网络（校园网、单位网等）：掉线后自动重新认证，保持中继在线。**本文不绑定任何学校或运营商，也不包含账号、密码、门户地址等实际值。**

## 原则

1. 优先使用网络提供方**官方客户端**或官方提供的登录方式；遵守使用规定与账号共享政策。
2. 凭据只保存在设备本地 root-only 文件（`chmod 600`）或系统密钥环；不写入仓库、日志、聊天记录。
3. 低频探测、指数退避；不要高频重试，避免触发风控或验证码。
4. 认证页面/协议可能变更；保活失败要有日志与告警，而不是无限重试。

## 推荐结构

```
cron / systemd timer（每 5 分钟）
        │
        ├── ping 一个可靠目标（网关或公网 IP，2–3 次）
        │       └── 通：退出
        └── 不通：调用官方客户端 / 门户登录脚本
                ├── 成功：记录日志
                └── 失败：退避重试 + 告警（邮件/推送）
```

## 实现选项

- **官方客户端**：如果官方客户端支持无头运行，直接用它，最稳。
- **门户登录脚本**：自己实现时，把门户地址、表单字段、账号密码全部放在本地配置文件；脚本只读配置，不硬编码。示例伪代码：

```sh
#!/bin/sh
# /usr/local/bin/net-keepalive — credentials live in /etc/net-auth.conf (chmod 600)
set -eu
. /etc/net-auth.conf
ping -c 2 -W 3 "$PING_TARGET" >/dev/null 2>&1 && exit 0
curl -fsS --max-time 20 -o /dev/null \
  --data-urlencode "username=$NET_USER" \
  --data-urlencode "password=$NET_PASS" \
  "$PORTAL_ENDPOINT" || logger -t net-keepalive "auth failed"
```

- **路由器自带定时重拨**：部分固件支持定时检测/重拨，优先用原生能力。
- **验证码/二次验证**：无法自动化的网络不要强行绕过；改为人工或官方客户端方案。

## 调度

OpenWrt（busybox cron）：

```sh
# /etc/crontabs/root
*/5 * * * * /usr/local/bin/net-keepalive >/dev/null 2>&1
```

systemd：

```ini
# /etc/systemd/system/net-keepalive.timer
[Unit]
Description=Network keepalive
[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
```

## 安全与合规

- 不使用他人账号；不共享凭据；不绕过计费/认证机制。
- 认证失败日志不含密码；配置文件不入库、不打包分发。
- 如网络方明确禁止自动登录/多设备共享，遵守其规定，改用官方允许的方式。
