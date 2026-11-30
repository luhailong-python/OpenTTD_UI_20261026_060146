# 201–205 联机与触控美术交付

新增 **5 张 1920×1080 整屏预览、77 张正式透明 PNG**。原有149屏和公共控件原件保持原字节；当前UI清单共154屏。
本批只制作美术与切图，未编写游戏协议、服务端或Unity C#，未进行编译或游戏测试。用户审美确认与客户端接入待后续开展。

[五屏总览](../previews/online-mobile-overview.jpg) · [正式资源清单](asset-online-mobile-manifest.json) · [逐图参考图](ONLINE_MOBILE_REFERENCES.md) · [按钮复用表](online-mobile-reuse-manifest.json)

| 界面 | 整屏预览 | 正式切图清单 |
|---|---|---|
| 201-online-login · 联机登录 | [1920×1080](../designs/201-online-login.png) | [manifest](../assets/online-mobile/201-online-login/manifest.json) |
| 202-match-lobby · 联机大厅 | [1920×1080](../designs/202-match-lobby.png) | [manifest](../assets/online-mobile/202-match-lobby/manifest.json) |
| 203-contract-race-hud · 限时竞运合约 | [1920×1080](../designs/203-contract-race-hud.png) | [manifest](../assets/online-mobile/203-contract-race-hud/manifest.json) |
| 204-mobile-build-confirm · 触控建造确认 | [1920×1080](../designs/204-mobile-build-confirm.png) | [manifest](../assets/online-mobile/204-mobile-build-confirm/manifest.json) |
| 205-match-settlement · 联机竞运结算 | [1920×1080](../designs/205-match-settlement.png) | [manifest](../assets/online-mobile/205-match-settlement/manifest.json) |

所有正式底板和按钮不含玩家名、邀请码、金额、倒计时、名次、积分等动态文字；按钮文字也独立排版。图章不含数字，名次通过文字层叠加。布局坐标与字体在 `docs/layouts/201…205.json`。

Border一律按 **Left / Bottom / Right / Top**，Pivot按Unity左下原点归一化坐标。固定图标/图标按钮为Simple、Border全0；面板和横条按清单Sliced。合约/赛季进度的Fill使用独立PNG，按填充宽度裁切或适当九宫格显示。

## 复用关系

账号登录、游客体验；快速匹配、创建房间、准备就绪、开始对局、加入好友房；再来一局、分享战绩、返回大厅，全部复用 `assets/common/` 现有主/次按钮正常、按下、选中和禁用族；无重复重绘。具体路径、SHA、Border/Pivot见复用表及各屏manifest。

模式卡、席位、排行榜、费用/选区条、进度槽及面板均由原公共手绘位图九宫格适配，来源逐件记录。方形按钮底板参照既有母图和方形控件独立补画，保留紧凑云纹；合成后的图标按钮使用Simple而不拉伸图标。席位状态小图标明确保留原生96px；用户要求的触控按钮、网络图标和荣誉勋章均交付256×256。

预览中的公司、邀请码、数值与进度为排版样例。微信图标为与现有画风一致的双气泡入口图形。登录中/重连共用独立提示小底板，状态文字由客户端叠加。

## 图审与来源

[本批资源检查](../records/online-mobile/resource-review.json)核对PNG尺寸、Alpha、哈希与Border；[视觉图审](../records/online-mobile/visual-review.json)记录人工看图依据。三次真实调用的提示词、输入顺序、SHA及回执在 `records/online-mobile/` 和 `source-art/online-mobile/`。工具未披露实际模型/质量，记录为null。

历史整包验收报告保留原日期与范围，本批专项记录补充新增五屏，不回填历史调用或声称Unity已通过。
