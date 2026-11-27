# Security

## 不要提交

- `.env`、API Key、数据库密码；
- 真实租房合同、聊天记录、姓名、电话、身份证；
- `uploads/`、`data/samples/private/`、`data/cache/`。

## 密钥泄露

如果发现 Key 被提交：

1. 立即去 DeepSeek 控制台轮换；
2. 从 Git 历史里删除（`git filter-repo` / BFG）；
3. 检查是否产生异常调用费用。

## 报告漏洞

请通过 GitHub Security Advisory 或项目维护者私下报告，不要在公开 Issue 里贴真实合同/密钥。

- 邮箱：**3201344892@qq.com**
- 邮件标题建议：`[安居签 Security] ...`

## 数据边界

本项目是风险提示工具，不存储用户合同到公网；本地运行时，上传文件只落在本机 `uploads/`。
