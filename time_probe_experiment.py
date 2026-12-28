# -*- coding: utf-8 -*-
"""
秒级时间复制 + 主观流逝感 + 信心评分 —— 预实验最小原型 (PsychoPy Coder API)

正式模式: 5/10/15 s 各 4 次, 共 12 试次, 随机顺序 (+2 个练习试次, 可跳过)
测试模式: python time_probe_experiment.py --test   (10 试次, 时长随机)

仅本地最小版本: 不含 tDCS / EEG / LSL / 声光控制 / 闭环 / 网络通信。
"""

import os
import sys
import csv
import random
import argparse
from datetime import datetime

import psychopy
from psychopy import core, visual, event
import pyglet
from pyglet.window import key as pyglet_key

# ---------------------------------------------------------------- 常量
TARGET_MS_LIST = [5000, 10000, 15000]   # 正式模式的标准时长池
N_PER_DURATION = 4                       # 正式模式每个时长的试次数
N_PRACTICE = 2                           # 练习试次数
TEST_N_TRIALS = 10                       # --test 模式的试次数

FIXATION_MS = 500
DELAY_MS = 800
ITI_MS = 1000
MIN_HOLD_MS = 200                        # 按住过短视为误触, 重新提示

SAVE_DIR = "./data"

# ---------------------------------------------------------------- 命令行参数
parser = argparse.ArgumentParser(description="秒级时间复制预实验原型")
parser.add_argument("--subject_id", default="S001", help="被试编号 (仅写入 CSV)")
parser.add_argument("--condition", default="sham", choices=["cathodal", "sham"],
                    help="条件标签 (仅写入 CSV, 不影响流程)")
parser.add_argument("--test", action="store_true",
                    help="测试模式: 10 个试次, 时长随机, 用于自测")
args = parser.parse_args()

# ---------------------------------------------------------------- 全局
win = visual.Window(fullscr=True, units="height",
                    color="black", winType="pyglet", allowStencil=False)

fixation = visual.TextStim(win, text="+", height=0.08, color="white")
target_circle = visual.Circle(win, radius=0.12, fillColor="gray",
                             lineColor="gray", edges=128)
blank = visual.TextStim(win, text="", height=0.05)


def make_text_stim(text):
    return visual.TextStim(win, text=text, height=0.06, color="white",
                          wrapWidth=1.6)


def wait_key(keys, max_wait_sec=None):
    """等待指定按键集合; 返回 (key, t) 或 None。ESC 抛出退出。"""
    event.clearEvents()
    t0 = core.getTime()
    while True:
        if max_wait_sec is not None and (core.getTime() - t0) > max_wait_sec:
            return None
        key_list = list(keys) + ["escape"]
        for k, t in event.getKeys(keyList=key_list, timeStamped=True):
            if k == "escape":
                raise KeyboardInterrupt("ESC pressed by user")
            if k in keys:
                return k, t
        core.wait(0.001)


def show_until_key(text, keys=("space",)):
    stim = make_text_stim(text)
    stim.draw()
    win.flip()
    res = wait_key(keys)
    return res


def draw_center(text):
    stim = make_text_stim(text)
    stim.draw()
    win.flip()


# ---------------------------------------------------------------- 试次流程
def run_trial(trial_index, is_practice, target_ms, clock):
    """返回一行 dict (该试次数据)。clock 为实验起始时刻的基准参考。"""

    # 1. 注视点 500 ms
    fixation.draw()
    win.flip()
    core.wait(FIXATION_MS / 1000.0)

    # 2. 标准时长阶段: 灰色圆显示 target_ms
    standard_onset = core.getTime()
    target_circle.draw()
    win.flip()
    core.wait(target_ms / 1000.0)
    win.flip()                      # 空白一帧, 结束标准阶段

    # 3. 延迟 800 ms 空白
    core.wait(DELAY_MS / 1000.0)

    # 4. 复制阶段: 按住空格复现时长 (用 pyglet 原生按键状态检测按住/释放)
    draw_center("请按住空格键, 复现刚才的时长\n\n准备好后按下并保持, 释放结束\n\n(按空格开始)")
    wait_key(("space",))            # 准备确认
    event.clearEvents()

    # 获取 pyglet 窗口对象, 用于读取实时按键状态
    if not hasattr(win, "_pyglet_key_state"):
        win._pyglet_key_state = pyglet_key.KeyStateHandler()
        win.winHandle.push_handlers(win._pyglet_key_state)
    key_state = win._pyglet_key_state

    def space_held():
        return key_state[pyglet_key.SPACE]

    def esc_held():
        return key_state[pyglet_key.ESCAPE]

    copy_onset = None
    copy_offset = None
    while copy_onset is None:
        # 等待按下 (hold 开始): 轮询直到空格键被按下
        while not space_held():
            if esc_held():
                raise KeyboardInterrupt("ESC pressed by user")
            core.wait(0.005)
        copy_onset = core.getTime()

        # 等待释放 (hold 结束): 轮询直到空格键松开
        draw_center("●")            # 按住期间给一个视觉反馈
        win.flip()
        while space_held():
            if esc_held():
                raise KeyboardInterrupt("ESC pressed by user")
            core.wait(0.005)
        copy_offset = core.getTime()
        event.clearEvents()

        if (copy_offset - copy_onset) * 1000.0 < MIN_HOLD_MS:
            copy_onset = None
            copy_offset = None
            draw_center("按得太短了, 请按住久一点\n\n按空格重新开始")
            wait_key(("space",))
            event.clearEvents()

    reproduced_ms = (copy_offset - copy_onset) * 1000.0
    win.flip()

    # 5. 流逝感评分 1-7
    passage_rating = None
    while passage_rating is None:
        draw_center("刚才这段时间, 你感觉过得快还是慢?\n\n"
                    "1 = 非常慢      7 = 非常快\n\n(按数字键 1-7)")
        res = wait_key(tuple(str(i) for i in range(1, 8)))
        passage_rating = int(res[0])

    # 6. 信心评分 1-7
    confidence = None
    while confidence is None:
        draw_center("你对刚才的时间判断有多确信?\n\n"
                    "1 = 完全不确信      7 = 非常确信\n\n(按数字键 1-7)")
        res = wait_key(tuple(str(i) for i in range(1, 8)))
        confidence = int(res[0])

    # 7. 试次间休息 1000 ms
    core.wait(ITI_MS / 1000.0)

    rel_error = reproduced_ms / target_ms
    abs_error = abs(reproduced_ms - target_ms)
    # flag_outlier: 只打标不删; reproduced < 0.3*target 或 > 3*target
    flag_outlier = int(reproduced_ms < 0.3 * target_ms or reproduced_ms > 3.0 * target_ms)

    # 练习试次反馈: 结束后显示目标 vs 实际复制时长
    if is_practice:
        draw_center(
            f"练习反馈\n\n"
            f"目标时长: {target_ms / 1000.0:.1f} 秒\n"
            f"你复制了: {reproduced_ms / 1000.0:.2f} 秒\n\n"
            f"按空格继续")
        wait_key(("space",))
        event.clearEvents()

    return {
        "subject_id": args.subject_id,
        "condition": args.condition,
        "trial_index": trial_index,
        "is_practice": int(is_practice),
        "target_ms": target_ms,
        "reproduced_ms": round(reproduced_ms, 2),
        "rel_error": round(rel_error, 4),
        "abs_error": round(abs_error, 2),
        "passage_rating": passage_rating,
        "confidence": confidence,
        "flag_outlier": flag_outlier,
        "standard_onset_time": round(standard_onset, 4),
        "copy_onset_time": round(copy_onset, 4),
        "copy_offset_time": round(copy_offset, 4),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


# ---------------------------------------------------------------- 主程序
def build_trial_plan():
    if args.test:
        # 测试模式: 10 试次, 时长随机
        return [(i, False, random.choice(TARGET_MS_LIST))
                for i in range(TEST_N_TRIALS)]
    # 正式模式: 5/10/15 s 各 4 次
    plan = []
    for t in TARGET_MS_LIST:
        plan.extend([t] * N_PER_DURATION)
    random.shuffle(plan)
    return [(i, False, t) for i, t in enumerate(plan)]


def main():
    os.makedirs(SAVE_DIR, exist_ok=True)
    clock = core.getTime()          # 实验起始基准 (仅作参考)

    rows = []
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = os.path.join(
        SAVE_DIR,
        f"{args.subject_id}_{args.condition}_{stamp}.csv",
    )
    fieldnames = [
        "subject_id", "condition", "trial_index", "is_practice",
        "target_ms", "reproduced_ms", "rel_error", "abs_error",
        "passage_rating", "confidence", "flag_outlier",
        "standard_onset_time", "copy_onset_time", "copy_offset_time",
        "timestamp",
    ]

    def save_rows():
        if not rows:
            return
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)

    # 欢迎语
    show_until_key(
        "欢迎参加时间复制实验\n\n"
        "每个试次: 注视点 -> 灰色圆出现(记住它的时长) -> 空白 -> "
        "按住空格复现该时长 -> 两个 1-7 评分\n\n"
        "按空格开始 (ESC 可随时退出)")

    # 练习试次 (可跳过)
    if not args.test:
        res = show_until_key(
            f"接下来是 {N_PRACTICE} 个练习试次, 不计入正式数据\n\n"
            "按空格开始练习, 或按 Q 跳过",
            keys=("space", "q"))
        if res[0] == "space":
            for p in range(N_PRACTICE):
                draw_center(f"练习试次 {p + 1} / {N_PRACTICE}\n\n按空格开始")
                wait_key(("space",))
                t = random.choice(TARGET_MS_LIST)
                try:
                    row = run_trial(p, True, t, clock)
                    rows.append(row)
                except KeyboardInterrupt:
                    save_rows()
                    core.quit()

    # 正式试次
    plan = build_trial_plan()
    for trial_index, is_practice, t_ms in plan:
        if not is_practice:
            draw_center(f"正式试次\n\n第 {trial_index + 1} / {len(plan)} 个\n\n按空格开始")
            wait_key(("space",))
        try:
            row = run_trial(trial_index, is_practice, t_ms, clock)
            rows.append(row)
        except KeyboardInterrupt:
            save_rows()
            core.quit()

    save_rows()
    draw_center(f"实验结束, 感谢参与!\n\n数据已保存到:\n{csv_path}\n\n按任意键退出")
    wait_key(tuple("1234567890qwertyuiopasdfghjklzxcvbnm "))
    win.close()
    core.quit()


if __name__ == "__main__":
    main()
