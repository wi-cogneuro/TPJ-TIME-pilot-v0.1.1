TPJ-TIME 最小时间复制原型
版本: v0.1.1
日期: 2026-12-28

GitHub: GitHub: https://github.com/wi-cogneuro/TPJ-TIME-pilot-v0.1.1
DOI: https://doi.org/10.5281/zenodo.25719964

内容:
- 最小 PsychoPy / Python 程序 (5 / 10 / 15 s 时间复制 + 流逝感 1-7 + 信心 1-7)
- 开发者自测 CSV (10 试次, 无 tDCS, 仅工程可行性验证)
- 开发者正式模式流程测试 CSV (pilot_developer_formal_mode_test_v0.1.csv)
- 说明: 本原型不包含 tDCS / EEG / LSL / 声光 / 闭环控制。

数据性质声明 (重要):
  data/ 目录下所有 CSV 均为开发者流程测试, 非正式人体 sham 数据, 含一次外部干扰
  (测试中途被外人打断, 可能导致提前释放按键)。仅用于验证练习反馈、随机化、
  异常标记 (flag_outlier) 和 ESC 保存, 不作科学结论, 不进入主分析。

运行:
  自测模式 (10 试次, 时长随机, 用于工程自测):
    python time_probe_experiment.py --test
  正式模式 (12 试次 = 5/10/15 s 各 4 次, 随机顺序, 前接 2 个练习试次):
    python time_probe_experiment.py --subject_id S001 --condition cathodal
  参数:
    --subject_id   被试编号 (仅写入 CSV)
    --condition    cathodal / sham (仅写入 CSV, 不影响流程)
    --test         测试模式
  退出: 任意时刻按 ESC 安全退出并保存已采集数据。

试次流程:
  注视点 500 ms -> 灰色圆 (target_ms: 5000/10000/15000) -> 空白 800 ms ->
  按住空格复现时长 (无秒数/进度条提示) -> 流逝感 1-7 -> 信心 1-7 -> 休息 1000 ms。
  练习试次结束后显示反馈: "目标 X 秒, 你复制了 Y 秒", 数据标记 is_practice=1, 分析时排除。

数据字段 (CSV, 保存在 ./data/):
  subject_id, condition, trial_index, is_practice,
  target_ms, reproduced_ms, rel_error, abs_error,
  passage_rating, confidence, flag_outlier,
  standard_onset_time, copy_onset_time, copy_offset_time, timestamp
  - rel_error  = reproduced_ms / target_ms
  - abs_error  = abs(reproduced_ms - target_ms)
  - flag_outlier = 1 当 reproduced_ms < 0.3*target_ms 或 > 3*target_ms (只打标, 不自动删)

免责声明:
  开发者自测不是正式人体证据, 不用于主假设检验。
  正式人体 tDCS 实验需机构伦理审查与设备 / 场地合作。
