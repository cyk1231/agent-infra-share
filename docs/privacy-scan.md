# 隐私扫描与脱敏报告

扫描日期：2026-12-02。范围：三个 Skill 源码与文档、Demo 视频帧与素材、示例数据、本仓库全部文本文件。

## 扫描方法

对仓库文本执行正则扫描，覆盖：

- API key / Token / Bearer：`sk-…`、`AIza…`、`ghp_…`、`Bearer …`
- B 站凭据：`SESSDATA`、`bili_jct`、`DedeUserID`、`buvid3`
- 联系方式：邮箱、手机号
- 本机标识：`C:\Users\<name>`、个人缩写、第三方姓名、实验室房号
- 网络标识：IPv4、UID
- 敏感关键词：`password`、`api_key`、`secret`

二进制（Demo 视频、图片）按关键帧人工核对。

## 发现与处理

| 位置 | 发现 | 处理 |
|---|---|---|
| handwriting-digitizer 校准表默认词条 | `c**`、`C**`、`物理楼 6**` | 改为 `user/USER`、`实验楼 101` |
| handwriting Demo 视频 m00 | 画面与文字面板出现第三方姓名、实验室房号、个人缩写 | 图片区域高斯模糊；文字面板换为「实验楼 101 / USER」；稿件文件名改为 `lab-record_demo` |
| bilibili-video-notes 文档 | `C:\Users\Admin`、`D:\speakmore…`、机器实测耗时、特定频道名 | 改为 `%USERPROFILE%`、`<SpeakMore install dir>`、通用耗时表述；移除频道名 |
| personal-memory-protocol | 无个人数据（仅通用模板与示例） | 无需处理 |
| remote-boot 原始材料 | 真实 MAC/IP/Tailscale 地址、主机名、地理位置、校园网名称、学校专用认证二进制、厂商调试入口步骤、固件二进制 | 只保留官方 OpenWrt 路线与通用 WoL/保活文档；上述内容全部不收录；参数改为占位符；固件由官方 manifest 下载 |
| 全仓库 | 未发现 API key、Cookie、Token、`.env` | 无 |

## 保留项（已确认）

- Demo 视频保留**作者本人**的手写笔记与实验记录片段，用于展示真实识别效果，已获作者同意公开分享。
- 手写本身具有个人特征；如不希望公开，可只发布 Skill 与文档，移除 `demos/*.mp4`。
- 示例记忆库为虚构笔记（组会/观点/备份命令），不含真实人物或事件。
- B 站 Skill 只在运行时接收用户自备的 Cookie，不存储、不记录。

## 复核方式

```bash
# 文本复核（示例）
grep -RInE "sk-[A-Za-z0-9]{8,}|ghp_|SESSDATA|bili_jct|1[3-9][0-9]{9}|C:\\\\Users\\\\" .
```

如后续更新 Skill 或 Demo，请重新执行本扫描并更新本报告。
