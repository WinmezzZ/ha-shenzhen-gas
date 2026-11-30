# 深圳燃气 Home Assistant 集成

通过深圳燃气微信小程序的查询接口，把燃气余额、气费、欠费状态接入 Home Assistant。

## 原理

小程序接口使用 `Authorization: bearer <token>` 认证，无需签名、验证码或 RSA 加密。
token 从小程序抓包获得，会定期失效；失效时集成会自动触发重新认证流程，只需填入新的 token。

## 安装（HACS）

1. HACS → 集成 → 右上角菜单 → 自定义仓库
2. 输入 `https://github.com/WinmezzZ/ha-shenzhen-gas`，类别选「集成」
3. 安装后重启 Home Assistant
4. 设置 → 设备与服务 → 添加集成 → 搜索「深圳燃气」

## 获取 token

1. iPhone 上用抓包工具（如 Stream）抓深圳燃气小程序的请求
2. 找一条 `wechat.szgas.com.cn/api/newcis/...` 的请求
3. 复制请求头里的 `Authorization: bearer xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`
4. 在集成配置里填入 token、客户编号（默认 `60000554002`），其余参数一般不用改

## 传感器

- `sensor.*_balance` — 账户余额（预存款，元）
- `sensor.*_current_fee` — 本期气费（元）
- `sensor.*_owe_status` — 欠费状态
- `sensor.*_info` — 账户信息（户名、地址、手机号、气表等）

每 6 小时自动刷新一次。token 失效时集成进入 reauth 状态，在「设备与服务」里点重新配置，填入新 token 即可恢复。
