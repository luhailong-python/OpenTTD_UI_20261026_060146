# 云途万里 · Git 交付记录

本游戏使用独立仓库 [luhailong-python/OpenTTD_UI_20261026_060146](https://github.com/luhailong-python/OpenTTD_UI_20261026_060146)，成果交付分支为 `main`。此目标由当前工作区实际配置的 `origin` 核实，和 OpenTTD 功能参考、美术参考仓库分别管理。

整包美术提交 [`be825ff64da8c97fa9e1dbd2e648a0b22d5220a3`](https://github.com/luhailong-python/OpenTTD_UI_20261026_060146/commit/be825ff64da8c97fa9e1dbd2e648a0b22d5220a3) 已正常推送至 `main`；本记录随后的提交仅同步Git交付说明。使用普通快进推送，未强制覆盖远端历史。提交前核对了1224个暂存文件，文件内容与本地原始字节一致，未包含超过100 MB的新增文件或Python缓存。

完整美术验收以 [FULL_GAME_ACCEPTANCE_STATUS.json](FULL_GAME_ACCEPTANCE_STATUS.json) 为准。美术审计不核验 Git；当前输出的 `gitSubmitted: null` 与 `gitSubmissionChecked: false` 明确表示未核验，并关联本交付记录。Git 是否提交／推送应以远端 `main` 的实际提交和推送回执为准。旧版本中的固定 false 不作为当前 Git 状态依据。Unity 接入仍未开展。

资源及其来源记录要求逐字节保持，`.gitattributes` 禁用自动文本换行转换，以保留 PNG、JSON、提示词和清单 SHA256 的一致性。`reference/`、Python 缓存和临时 QA 目录由 `.gitignore` 排除。

最终复核又清理了主预览及全游戏总览中的旧提交状态、当前界面清单中的临时名称备注，并同步生成模板。桌面与手机预览26项通过，UI静态检查6001项通过；重新执行的整包终检230631项通过、0失败、0警告。全部12212个正式PNG和149整屏、227状态保持原字节，仅总览图的Git信息更新。当前复核证据见[交付复核记录](../records/delivery-final-recheck.json)。

2026-11-28的接续交付补充[三步审阅入口](../previews/art-review/index.html)、[逐图实际参考核查](IMAGE_REFERENCE_REVIEW.md)和[本轮检查记录](../records/current-art-review.json)。这批为整款美术本地审阅包的说明、核查与预览更新，用户审美仍待确认。整款正式发布和母库引用在确认后统一核对；F盘参考库继续只读。

本轮完整总检实际重跑230639项通过、0失败、0警告；审阅页浏览器17项通过，90张保留母图的295次直接参考输入可按历史原件SHA核实。两份原外部路径已不存在的滑条来源，按既有逐字节副本另存精确归档；报告明确其证据边界，没有改写历史生成记录或重绘正式图片。


## 2026-11-30 · 201–205 联机与触控新增美术

新增5张1920×1080整屏、77张正式透明PNG，以及独立文字布局、Border/Pivot、按钮复用表和逐图实际参考清单，已随美术提交 [146f08e1](https://github.com/luhailong-python/OpenTTD_UI_20261026_060146/commit/146f08e133ae0b0773fafcff0ee957935bf2f894) 推送至 `origin/main`。Git LFS回执为88个对象、32 MB，推送范围 `002cd4b1..146f08e1`；无强制推送。当前UI清单154屏、正式资源12289张PNG。

本批仅美术与切图。三张真实新母图均实际打开并直接输入本项目参考；提示词、顺序、SHA和回执保存在 `records/online-mobile/` 与 `source-art/online-mobile/`。新增专项[交付说明](ONLINE_MOBILE_DELIVERY.md)、[逐图参考](ONLINE_MOBILE_REFERENCES.md)和[图审](../records/online-mobile/visual-review.json)独立记录；历史整包审计未回填。原有149屏和公共控件PNG保持原字节，没有修改游戏协议、服务端或Unity C#，没有进行编译或游戏测试。

交付后的总览画布仅裁去未使用的第三行留白，五张整屏和77张正式PNG保持相同字节；该审阅排版修正随本说明单独提交。
