# 深圳燃气 Home Assistant 集成

通过深圳燃气微信小程序的查询接口，把燃气余额、气费、欠费状态接入 Home Assistant。
专门适配**九江/都昌等使用深圳燃气系统的外地账户**——网上流传的其他集成走深圳本部的
`/api/handle/...` 接口，对外地账户会报「未获取到服务点」「账户编号不存在」「没有查询到对应的渠道信息」，
本集成改用 `/api/newcis/gasBill/...` 接口，外地账户可正常查询。

## 原理

- 接口 `Authorization: bearer token`，token 通过公开的 `client_credentials` 自动获取并定时刷新，**无需抓 token**。
- 查询接口需要小程序请求头里的 `CodeId`（即 openid），必填且长期不变，从抓包获取一次即可。
- 无验证码、无 RSA、无 OCR，依赖极轻。

## 安装（HACS）

1. HACS → 集成 → 右上角菜单 → 自定义仓库
2. 输入 `https://github.com/WinmezzZ/ha-shenzhen-gas`，类别选「集成」
3. 安装后重启 Home Assistant
4. 设置 → 设备与服务 → 添加集成 → 搜索「深圳燃气」

## 获取 CodeId

1. iPhone 上用抓包工具（如 Stream）抓深圳燃气小程序的请求
2. 找一条 `wechat.szgas.com.cn/api/` 开头的请求
3. 复制请求头里的 `CodeId: xxxx`（完整值）
4. 填入集成配置。`CodeId` 相当于账户凭证，请勿外泄。

配置页还有两个可选字段，一般保持默认即可：
- 客户编号（默认 `60000554002`）
- 渠道号（默认 `540403162`，九江渠道；深圳本部是 `538273580`）

## 传感器

- `sensor.*_balance` — 账户余额（预存款，元）
- `sensor.*_current_fee` — 本期气费（元）
- `sensor.*_owe_status` — 欠费状态
- `sensor.*_info` — 账户信息（户名、地址、手机号、客户编号）

每 6 小时自动刷新。CodeId 失效时集成进入 reauth 状态，在「设备与服务」里点重新配置，填入新 CodeId 即可恢复。

## 与其他集成的区别

网上另一个 `ha-shenzhen-gas`（sunsz/Chaxcy 版）只填 CodeId，但它调用的是深圳本部接口：

| 接口 | 本集成 | 其他集成 |
| --- | --- | --- |
| 余额 | `/api/newcis/gasBill/getArrearsDetails` ✅ | `/api/handle/gasThings/getInternetOfThings` |
| 账单 | `/api/newcis/gasBill/getGasBillInfo` ✅ | `/api/handle/gasBill/getUserBillDataInfo` |
| 账户列表 | 不需要 | `/api/newcis/frbindingport/receiveBandingAcctIdList`（外地账户报 40507） |
| 外地账户 | 支持 | 报「没有查询到对应的渠道信息」/「账户编号不存在」 |

如果你就是深圳本地账户，两个集成都可以用；如果是外地账户，请用本集成。
