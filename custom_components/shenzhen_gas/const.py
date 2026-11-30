"""Constants for the Shenzhen Gas (深圳燃气) integration."""

DOMAIN = "shenzhen_gas"

BASE_URL = "https://wechat.szgas.com.cn"

# 小程序 AppID（深圳燃气）
WX_APPID = "wx6188bb06271804e1"

UPDATE_INTERVAL_HOURS = 6

PLATFORMS = ["sensor"]

# 默认参数（用户可在配置流程中覆盖）
DEFAULT_ACCOUNT_CHANNEL_ID = "540403162"
DEFAULT_CODE_ID = "o3Qsf5Xiopz9PA7IbaHYuvj8WUs0"
DEFAULT_CUST_NO = "60000554002"

USER_AGENT = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 27_2_1 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 "
    "MicroMessenger/8.0.80(0x18005043) NetType/WIFI Language/zh_CN"
)
