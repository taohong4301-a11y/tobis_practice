"""生成考前 10 天（2026/12/3–12/12）的每日学习包和 Anki 卡组。

用法:
    python scripts/make_10day.py

输出（都在 docs/10日冲刺/）:
    00_总览.md                 10 天总表、每天的固定流程、笔记本和复习规则
    Day01_1203.md … Day10_1212.md  每天打开就能做：时间表、今天的单词、要笔译的句子（只有原文）、视译清单、视频章节、答案（写完再看）
    anki_tobis_10days.csv      Anki 卡组：每天一个子卡组 TOBIS::D01 …，句子卡 + 单词卡

每个材料按「① 单词 → ② 笔译（第 N 天）→ ③ 视译（第 N+1 天）→ ④ 视频（第 N+2 天左右）」推进，
视频只看已经写过、说过的内容。
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "10日冲刺"
JA = re.compile(r"[぀-ヿ一-鿿]")

def yt(stem):
    """上传脚本会把链接写进 output/<名字>_youtube.txt；还没上传就返回 None。"""
    f = ROOT / "output" / f"{stem}_youtube.txt"
    return f.read_text(encoding="utf-8").strip() if f.exists() else None


VOL1 = ("Vol.1 第1週", yt("ep01_w1"), "output/ep01_w1_chapters.txt")
VOL2 = ("Vol.2 第2週", yt("ep02_w2"), "output/ep02_w2_chapters.txt")
SH02 = ("跟读音轨 第2週", yt("sh02"), "output/sh02_chapters.txt")
VOL3 = ("Vol.3 第3週", yt("ep03_w3"), "output/ep03_w3_chapters.txt")
GITHUB = "https://github.com/taohong4301-a11y/tobis_practice/blob/master/"


def gh(path):
    """仓库里的文件在 GitHub 上的链接（手机也能点开，私有仓库需要登录 GitHub）。"""
    from urllib.parse import quote
    return GITHUB + quote(path)


def secs(ts):
    parts = [int(x) for x in ts.split(":")]
    return sum(v * 60 ** k for k, v in enumerate(reversed(parts)))


def at(link, ts):
    return f"{link}?t={secs(ts)}" if link and ts else link


def load(path):
    return json.load(open(ROOT / path, encoding="utf-8"))


def pick(path, cond):
    d = load(path)
    return [it for k, it in enumerate(d["items"]) if cond(k, it)], d


# 材料单元：名字 → (文件, 条件, 说明)
UNITS = {
    "N1": ("content/w1_numbers.json", lambda k, it: True, "数字 第1週（20）"),
    "N2": ("content/numbers_02.json", lambda k, it: True, "数字 第2週（20）"),
    "N3": ("content/numbers_03.json", lambda k, it: True, "句中数字（20）"),
    "AE": ("content/ep01_part2_A.json", lambda k, it: it["dir"] == "EN→JA", "A套 英→日（20）"),
    "AJ": ("content/ep01_part2_A.json", lambda k, it: it["dir"] == "JA→EN", "A套 日→英（20）"),
    "T1": ("content/templates_01.json", lambda k, it: k < 15, "出力テンプレート 1–15"),
    "T2": ("content/templates_01.json", lambda k, it: k >= 15, "出力テンプレート 16–30"),
    "P": ("content/phrases_01.json", lambda k, it: True, "会議の定型表現（20）"),
    "B12": ("content/part1_B.json", lambda k, it: it["dialogue"] in ("D1", "D2"), "B套 会話1・2（20 轮）"),
    "B34": ("content/part1_B.json", lambda k, it: it["dialogue"] in ("D3", "D4"), "B套 会話3・4（20 轮）"),
    "CE": ("content/part2_C.json", lambda k, it: it["dir"] == "EN→JA", "C套 英→日（20）"),
    "CJ": ("content/part2_C.json", lambda k, it: it["dir"] == "JA→EN", "C套 日→英（20）"),
    "D12": ("content/part1_D.json", lambda k, it: it["dialogue"] in ("D1", "D2"), "D套 会話D1・D2（20 轮）"),
    "D34": ("content/part1_D.json", lambda k, it: it["dialogue"] in ("D3", "D4"), "D套 会話D3・D4（20 轮）"),
}

# 每天：新写（笔译）、视译（前一天写过的）、视频（再早一天的）、特殊安排
DAYS = [
    dict(n=1, date="12/3（四）", theme="数字打底 + A套 英→日", write=["N1", "N2", "AE"], sight=["N1", "N2"],
         video=[(VOL1, ["数字 英→日", "数字 日→英"]), (VOL2, ["数字 英→日", "数字 日→英"])],
         video_note="第一天只看数字章节（题目很短）：先暂停着做，第二遍不暂停。"),
    dict(n=2, date="12/4（五）", theme="A套 日→英 + 出力テンプレート", write=["AJ", "T1"], sight=["AE"],
         video=[(SH02, ["会話1・2"])],
         video_note="跟读音轨：画面上有日文，慢速→跟读→重叠读。今天只当作「先熟悉明天要写的对话」，不用全部跟上。"),
    dict(n=3, date="12/5（六）", theme="会议定型表現 + B套 会話1・2", write=["P", "B12"], sight=["AJ", "T1"],
         video=[(VOL1, ["Aセット 英→日 1–10", "Aセット 英→日 11–20"])],
         video_note="第一次用视频做 A套：这些句子你已经写过、说过，按倒计时开口即可。"),
    dict(n=4, date="12/6（日）", theme="B套 会話3・4 + テンプレート 16–30", write=["B34", "T2"], sight=["P", "B12"],
         video=[(VOL1, ["Aセット 日→英 1–10", "Aセット 日→英 11–20"])], video_note=""),
    dict(n=5, date="12/7（一）", theme="句中数字 + C套 英→日", write=["N3", "CE"], sight=["B34", "T2"],
         video=[(VOL2, ["定型表現 英→日", "定型表現 日→英", "会話1", "会話2"])], video_note=""),
    dict(n=6, date="12/8（二）", theme="C套 日→英 + 第一次模考", write=["CJ"], sight=["CE", "N3"],
         video=[], mock="E", video_note=""),
    dict(n=7, date="12/9（三）", theme="D套 会話D1・D2 + 模考E复盘", write=["D12"], sight=["CJ"],
         video=[(VOL2, ["会話3", "会話4"]), (VOL3, ["句中数字 英→日", "句中数字 日→英"])], review_mock="E",
         video_note=""),
    dict(n=8, date="12/10（四）", theme="D套 会話D3・D4 + 第二次模考", write=["D34"], sight=["D12"],
         video=[], mock="F", video_note=""),
    dict(n=9, date="12/11（五）", theme="考试彩排（模考G）", write=[], sight=["D34"],
         video=[(VOL3, ["Cセット 英→日 1–10", "Cセット 英→日 11–20", "Cセット 日→英 1–10", "Cセット 日→英 11–20"])],
         mock="G", review_mock="F", video_note=""),
    dict(n=10, date="12/12（六）", theme="减量 + 准备（明天考试）", write=[], sight=[], video=[], video_note=""),
]


def mmdd(day, sep=""):
    m, d = re.match(r"(\d+)/(\d+)", day["date"]).groups()
    return f"{int(m):02d}{sep}{int(d):02d}"


def day_file(day):
    return f"Day{day['n']:02d}_{mmdd(day)}.md"


def unit_items(u):
    path, cond, _ = UNITS[u]
    items, data = pick(path, cond)
    out = []
    for it in items:
        it = dict(it)
        if "dialogue" in it:
            meta = data["dialogues"][it["dialogue"]]
            it["_who"] = meta["scene"].split(" ")[0] + " · " + meta["speakers"][it["speaker"]]["name"].split(" · ")[0]
        out.append(it)
    return out


def vocab_from_note(note):
    """从「要点」里拆出单词卡：(正面, 背面)。正面尽量是英文/数字，背面是日文（练英→日的输出）。"""
    out = []
    for piece in re.split(r"[；;]", note or ""):
        piece = piece.strip()
        if not piece or piece.startswith("型") or len(piece) > 45 or "直訳しない" in piece:
            continue
        piece = piece.split("→")[0].strip()  # 「billion = 10億 → 3.7 × 10 = 37億」只取第一段
        if "=" in piece:
            left, right = [x.strip() for x in piece.split("=", 1)]
            if JA.search(right) and not JA.search(left):
                out.append((left, right))
            elif JA.search(left) and not JA.search(right):
                out.append((right, left))
            else:
                out.append((left, right))
        elif JA.search(piece) and "（" in piece and "）" in piece:  # 汉字（读音）：练认读
            word, reading = piece.split("（", 1)
            out.append((word.strip(), reading.rstrip("）").strip()))
    return out


def chapter_times(path):
    p = ROOT / path
    if not p.exists():
        return {}
    times = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        ts, _, title = line.partition(" ")
        times[title] = ts
    return times


def chapter_hits(video, keys):
    """[(章节名, 开始时间, 直接跳到该章节的链接)]"""
    name, link, chap_file = video
    times = chapter_times(chap_file)
    out = []
    for k in keys:
        hit = [(t, ts) for t, ts in times.items() if t.startswith(k)]
        ts = hit[0][1] if hit else None
        out.append((k, ts, at(link, ts) if link else None))
    return out


def video_lines(videos):
    lines = []
    for video, keys in videos:
        name, link, _ = video
        lines.append(f"- **{name}**：{link or '（还没上传）'}")
        for k, ts, url in chapter_hits(video, keys):
            lines.append(f"  - [ ] [「{k}」{'（' + ts + ' 开始）' if ts else ''}]({url})" if url else f"  - [ ] 「{k}」")
    return lines


def source_list(units):
    lines, k = [], 0
    for u in units:
        lines.append(f"\n**{UNITS[u][2]}**\n")
        for it in unit_items(u):
            k += 1
            who = f"〔{it['_who']}〕 " if "_who" in it else ""
            lines.append(f"{k}. {who}{it['src']}")
    return lines


def answer_table(units):
    lines = []
    for u in units:
        lines.append(f"\n**{UNITS[u][2]}**\n\n| # | 原文 | 参考译文 | 要点 |\n| --- | --- | --- | --- |")
        for k, it in enumerate(unit_items(u), 1):
            cell = lambda s: str(s).replace("|", "\\|")
            lines.append(f"| {k} | {cell(it['src'])} | {cell(it['ref'])} | {cell(it.get('note', ''))} |")
    return lines


def deck_name(day):
    return f"TOBIS::D{day['n']:02d} {mmdd(day, '-')} {day['theme']}"


TIMES = [("08:30–09:30", "① 复习", "60 分"), ("09:40–10:40", "② 单词", "60 分"), ("10:50–12:50", "③ 笔译（写在本子上）", "120 分"),
         ("14:00–15:00", "④ 视译（看原文开口说，手机录音）", "60 分"), ("15:10–16:10", "⑤ 听：视频 / 模考", "60 分"),
         ("16:10–16:30", "收尾：错题进错题本，看一眼明天", "20 分")]


def review_block(day):
    n = day["n"]
    lines = ["- [ ] Anki：先把**所有到期的卡**刷完（手机上也可以）"]
    if n == 1:
        lines.append("- [ ] 翻一遍你之前用台本写过的 A 套笔记：读出声，不熟的题号前画 ✗（今天 ③ 会再写一遍 A 套英→日）")
    if n > 1:
        prev = DAYS[n - 2]
        lines.append(f"- [ ] 错题本：把 **Day{n - 1:02d}** 打 ✗ 的题**重新写一遍**（不看答案写，写完再对）")
    if n > 3:
        old = DAYS[n - 4]
        if old["write"]:
            lines.append(f"- [ ] 出声快速过一遍 **Day{n - 3:02d}** 写过的：" + "、".join(UNITS[u][2] for u in old["write"])
                         + "（看原文直接说译文，卡住的打 ✗）")
    if day.get("review_mock"):
        m = day["review_mock"]
        lines.insert(0, f"- [ ] **先给模考{m}打分**（40 分钟）：对照 `docs/答案/模考{m}_答案.md`，听自己的录音，"
                        "按《00_总览》的三项指标统计，错的抄进错题本")
    return lines


def write_day(day, cards):
    n = day["n"]
    L = [f"# Day{n:02d} · {day['date']} · {day['theme']}\n"]
    if n == 10:
        L += day10()
        return "\n".join(L) + "\n"
    if n == 9:
        L += ["> 今天没有新内容。上午按考试条件做一次完整彩排（模考 G），下午只练熟题。\n",
              "## 时间表\n", "| 时间 | 做什么 |", "| --- | --- |",
              "| 08:30–09:30 | ① 复习：模考F打分 + Anki |",
              "| 09:40–10:40 | ② **模考 G 彩排**（按考试条件：耳机、麦克风、不暂停） |",
              "| 10:50–11:50 | ③ 模考 G 打分（`docs/答案/模考G_答案.md`），错题进错题本 |",
              "| 12:00–12:50 | ④ 错题本：本子上所有 ✗ 的题，出声说一遍 |",
              "| 14:00–15:00 | ⑤ 视译：D套 会話D3・D4（下面的清单） |",
              "| 15:10–16:10 | ⑥ 视频：Vol.3 C套 章节 |",
              "| 16:10–16:30 | 收尾：写「考试当天策略卡」（见《00_总览》） |\n"]
        L += ["## ① 复习\n"] + review_block(day)
        L += ["\n## ② 模考 G 彩排\n", f"- [ ] 视频：{yt('mockG') or '电脑 output 文件夹里的 mockG.mp4'}　**一次做完不暂停**，全程录音。答案：{gh('docs/答案/模考G_答案.md')}（做完再开）"]
        L += ["\n## ⑤ 视译清单（看原文直接说）"] + source_list(day["sight"])
        L += ["\n## ⑥ 视频\n"] + video_lines(day["video"])
        return "\n".join(L) + "\n"

    L += ["## 时间表（时间可以整体挪，顺序别变）\n", "| 时间 | 做什么 | 时长 |", "| --- | --- | --- |"]
    L += [f"| {a} | {b} | {c} |" for a, b, c in TIMES]
    L += ["\n## ① 复习（60 分）\n"] + review_block(day)

    vocab = [c for c in cards if c["day"] == n and c["kind"] == "vocab"]
    L += [f"\n## ② 单词（60 分）\n",
          f"- [ ] Anki：学卡组 **{deck_name(day)}** 里的新卡（{len([c for c in cards if c['day'] == n])} 张：句子卡 + 单词卡）",
          "- [ ] 笔记本：下面的词**每个抄 2 遍、出声读**，读音不会的用红笔标出来\n",
          "| 英文 / 数字 | 日语 |", "| --- | --- |"]
    L += [f"| {c['front']} | {c['back']} |" for c in vocab]

    L += ["\n## ③ 笔译（120 分，写在笔记本上）\n",
          "做法：看原文 → **先在本子上写译文**（想不出就写能写的部分）→ 全部写完再翻到最下面「答案」→ 红笔订正 → 错的题号前画 ✗。",
          "数字题：把换算过程也写出来（例：3.7 billion = 3.7 × 10億 = 37億）。"]
    L += source_list(day["write"])

    L += ["\n## ④ 视译（60 分）\n", "做法：看原文，**直接开口说译文**，手机录音。说不出来就说主干和数字。不要写。"]
    L += source_list(day["sight"]) if n > 1 else ["\n第一天：把今天的数字（N1、N2）看原文直接说，计时；第二遍目标 3 分钟内说完 20 题。"]

    L += ["\n## ⑤ 听（60 分）\n"]
    if day.get("mock"):
        m = day["mock"]
        L += [f"- [ ] **模考 {m}**（约 21 分钟；剩下的时间先只听自己的录音，标出卡住的地方，不看答案）：{yt('mock' + m) or '电脑 output 文件夹里的 mock' + m + '.mp4'}　**一次做完不暂停**，全程手机录音。",
              f"- [ ] 答案在 `docs/答案/模考{m}_答案.md`，**明天第一件事再打开**，今天不要看。",
              "- 听不懂的题也要开口：说出能听到的主语和数字。"]
    else:
        L += video_lines(day["video"])
        if day.get("video_note"):
            L += ["", day["video_note"]]
        L += ["", "做法：听到提示音后在倒计时内开口；看完答案卡再进下一题（可以暂停）。"]

    L += ["\n## 收尾（20 分）\n", "- [ ] 今天所有 ✗ 的题抄进笔记本最后的「错题本」区（题号 + 正确说法）",
          "- [ ] 看一眼明天的 Day 文件，知道要做什么就行"]

    if day["write"]:
        L += ["\n---\n\n## 答案（写完再看）"] + answer_table(day["write"])
    return "\n".join(L) + "\n"


def day10():
    return ["> 明天考试。今天**最多 4 小时**，不学新内容。考前一天累垮比少练一天更伤分数。\n",
            "## 时间表\n", "| 时间 | 做什么 |", "| --- | --- |",
            "| 09:00–10:00 | Anki：所有到期卡 |",
            "| 10:10–11:10 | 错题本：从头到尾出声读一遍（只读正确说法） |",
            "| 11:20–12:00 | 数字 20 题 + 定型表現 20 句 + テンプレート 30 句，全部出声快速过 |",
            "| 14:00–14:40 | 视频：做得最好的一段（例如 Vol.2 会話1），找回感觉 |",
            "| 14:40–15:00 | **CAIS「利用環境チェック」**：耳机、麦克风、网络、浏览器、电源 |",
            "| 15:00–15:20 | 确认考试时间、登录方法；准备笔记用纸和笔；读一遍策略卡 |\n",
            "其余时间休息，早睡。\n",
            "## 考试当天（12/13）\n",
            "- [ ] 考前 30 分钟：出声热身（数字 10 题 + 定型表現 10 句），喝水",
            "- [ ] 按策略卡做：数字最优先；不停下来；Part 3 只说主题和数字，不影响 3 級"]


def overview(cards):
    rows = []
    for d in DAYS:
        rows.append(f"| [Day{d['n']:02d}]({day_file(d)}) | {d['date']} | {d['theme']} | "
                    + ("、".join(UNITS[u][2] for u in d["write"]) or "—") + " | "
                    + ("、".join(UNITS[u][2] for u in d["sight"]) or "—") + " | "
                    + (f"模考{d['mock']}" if d.get("mock") else "、".join(f"{v[0][0]}" for v in d["video"]) or "—") + " |")
    return "\n".join([
        "# 考前 10 天计划（12/3 – 12/12，12/13 考试）\n",
        "> 每天打开对应的 Day 文件，从上往下做。所有句子、答案、视频章节都已经放在文件里，不用再找。\n",
        "## 核心思路：先易后难，一步一步来\n",
        "每一组材料都按这四步走，**视频永远只看已经写过、说过的内容**：\n",
        "1. **单词**（Anki + 本子抄写）",
        "2. **笔译**：看原文，在本子上写译文，再对答案（不看视频，不限时）",
        "3. **视译**：第二天看原文直接开口说（手机录音）",
        "4. **视频**：再过一两天，用视频听着做（有倒计时）\n",
        "## 10 天总表\n",
        "| 天 | 日期 | 主题 | ③ 笔译（新） | ④ 视译（昨天写的） | ⑤ 听 |", "| --- | --- | --- | --- | --- | --- |",
        *rows, "",
        "**12/13 考试。** 第 10 天只做 4 小时，见 Day10。\n",
        "## 每天 6 小时的固定流程（Day01–Day08）\n",
        "| 时间 | 做什么 | 时长 |", "| --- | --- | --- |", *[f"| {a} | {b} | {c} |" for a, b, c in TIMES], "",
        "## 复习规则（每天的 ① 已经帮你写好，照做就行）\n",
        "- **Anki**：每天先把到期的卡刷完。卡组按天分：`TOBIS::D01 …`，当天只学当天的新卡。",
        "- **昨天的 ✗**：不看答案重新写一遍。",
        "- **3 天前的内容**：出声快速过一遍（间隔复习，记得住的关键）。\n",
        "## 笔记本怎么记\n",
        "- 每天新起一页，写日期和 Day 编号。左边写译文，右边留空给红笔订正。",
        "- 错的题在题号前画 **✗**，并抄到本子**最后几页的「错题本」区**：题号 + 正确说法。",
        "- 复习时只看 ✗ 和错题本，不用从头看。\n",
        "## 3 級的考试规则（每天都按这个练）\n",
        "1. **数字一定要对**（数字错 = 重大错误）。",
        "2. 主语和「增 / 减、做 / 不做」的方向要对。",
        "3. **不停下来**：说不完整也要说出主干。",
        "4. 细节放掉。Part 3 不影响 3 級，只说主题和数字。\n",
        "## 模考打分的三项指标（Day07、Day09、Day09 用）\n",
        "- 数字正确率：含数字的题里，数字全对的比例（目标 ≥ 80%）",
        "- 不中断率：倒计时内说出完整句子的比例（目标 ≥ 80%）",
        "- 核心意思传达率：主语 + 方向 + 数字都对的比例（目标 ≥ 60%）\n",
        "## 考试当天策略卡（Day09 收尾时写好）\n",
        "1. 数字一听到就写，当场换算（billion → 億）。2. 倒计时一开始就开口。3. 听到英语出日语，听到日语出英语；当社 = we，御社 = your company。",
        "4. Part 2 每个方向最后 3 题是同一话题。5. 一题没做好就忘掉，下一题重新开始。6. 我最容易犯的错：＿＿＿＿（Day09 填）\n",
        "## 文件\n",
        f"- Anki 卡组：`anki_tobis_10days.csv`（{len(cards)} 张；导入后自动分成 10 个子卡组）。导入：Anki 电脑版「文件 → 导入」，同步后手机也能刷。",
        "- 视频：" + " · ".join(f"{n} {yt(s) or '（未上传）'}" for n, s in [("Vol.1", "ep01_w1"), ("Vol.2", "ep02_w2"), ("跟读音轨", "sh02"), ("Vol.3", "ep03_w3"), ("模考E", "mockE"), ("模考F", "mockF"), ("模考G", "mockG")]),
        "- **全部任务和链接汇总在《10日计划_任务清单.md》**，可以直接复制到日程/待办软件。",
        "- 题目原文件：`content/*.json`；模考答案：`docs/答案/`（做完模考再开）。",
    ]) + "\n"


def chapter_minutes(video, key):
    """某个章节大约多少分钟（到下一章开始为止）。"""
    times = list(chapter_times(video[2]).items())
    for k, (title, ts) in enumerate(times):
        if title.startswith(key):
            if k + 1 < len(times):
                return max(1, round((secs(times[k + 1][1]) - secs(ts)) / 60))
    return None


def task_plan(cards):
    """《10日计划_任务清单.md》：每个任务一行（时长 · 建议时间 · 链接），可以直接复制到日程/待办软件。"""
    anki_url = gh("docs/10日冲刺/anki_tobis_10days.csv")
    anki = f"[🃏 Anki 卡组]({anki_url})"
    L = ["# 考前 10 天任务清单（12/3 – 12/12，12/13 考试）\n",
         "> **用法**：每一行是一个任务，格式是【时长 · 建议开始时间】任务内容 + 链接。",
         "> 时间可以整体挪、也可以拆开放到别的时段；**同一天里尽量按顺序做**（先复习、再新内容、最后视频）。",
         "> 每行都可以直接复制到 Notion / 滴答清单 / 日历里，点链接就能开始。\n",
         "## 常用链接\n",
         f"- 📘 10 天总览（方法、复习规则、笔记本怎么记）：{gh('docs/10日冲刺/00_总览.md')}",
         f"- 🃏 Anki 卡组（{len(cards)} 张，每天一个子卡组）：{anki_url}→ 电脑版 Anki「文件 → 导入」，同步后手机可刷",
         "- 🎬 视频：" + " · ".join(f"[{n}]({yt(s)})" if yt(s) else f"{n}（未上传）" for n, s in
                                [("Vol.1", "ep01_w1"), ("Vol.2", "ep02_w2"), ("跟读音轨", "sh02"), ("Vol.3", "ep03_w3"),
                                 ("模考E", "mockE"), ("模考F", "mockF"), ("模考G", "mockG")]),
         f"- 📝 模考答案（做完再开）：[E]({gh('docs/答案/模考E_答案.md')}) · [F]({gh('docs/答案/模考F_答案.md')}) · [G]({gh('docs/答案/模考G_答案.md')})",
         f"- 📄 A套台本：{gh('docs/台本/A套_Part2短文_40题.md')}\n",
         "> 链接打开 GitHub 文件需要登录 GitHub（私有仓库）。视频是「私享」：要在 YouTube 登录同一个账号才能看，或在 YouTube Studio 改成「不公开 / 公开」。\n"]
    for day in DAYS:
        n = day["n"]
        pack_url = gh(f"docs/10日冲刺/{day_file(day)}")
        pack = f"[📄 学习包]({pack_url})"
        L.append(f"\n---\n\n## Day{n:02d} · {day['date']} · {day['theme']}\n")
        L.append(f"学习包（句子、单词表、答案都在里面）：{pack_url}\n")
        if n == 10:
            L += [f"- [ ] 【60分 · 09:00】Anki：所有到期卡　{anki}",
                  f"- [ ] 【60分 · 10:10】错题本：从头到尾出声读一遍正确说法",
                  f"- [ ] 【40分 · 11:20】数字 20 + 定型表現 20 + テンプレート 30，全部出声快速过　{pack}",
                  f"- [ ] 【40分 · 14:00】做得最好的一段对话，找回感觉：[Vol.2 会話1]({at(VOL2[1], dict(chapter_times(VOL2[2])).get(next((t for t in chapter_times(VOL2[2]) if t.startswith('会話1')), ''), None))})",
                  "- [ ] 【20分 · 14:40】CAIS「利用環境チェック」：耳机、麦克风、网络、浏览器、电源　https://www.cais.or.jp/",
                  "- [ ] 【20分 · 15:00】确认考试时间、登录方法；准备笔记纸和笔；读一遍策略卡（总览最后一节）",
                  "- [ ] 早睡。**今天最多 4 小时，不学新内容**",
                  "\n**12/13 考试**：考前 30 分钟出声热身（数字 10 题 + 定型表現 10 句），按策略卡做。"]
            continue
        if n == 9:
            L += [f"- [ ] 【40分 · 08:30】给模考F打分（答案：{gh('docs/答案/模考F_答案.md')}），错题进错题本",
                  f"- [ ] 【20分 · 09:10】Anki：到期卡　{anki}",
                  f"- [ ] 【60分 · 09:40】**模考 G 彩排**（考试条件：耳机、麦克风、不暂停、全程录音）　{yt('mockG') or '电脑 output/mockG.mp4'}",
                  f"- [ ] 【60分 · 10:50】模考 G 打分（答案：{gh('docs/答案/模考G_答案.md')}）",
                  "- [ ] 【50分 · 12:00】错题本：所有 ✗ 的题出声说一遍",
                  f"- [ ] 【60分 · 14:00】视译：D套 会話D3・D4（看原文直接说）　{pack}"]
            for video, keys in day["video"]:
                for k, ts, url in chapter_hits(video, keys):
                    mins = chapter_minutes(video, k)
                    L.append(f"- [ ] 【{mins or '?'}分】视频：{video[0]}「{k}」　" + (f"[▶ 打开]({url})" if url else "（未上传）"))
            L.append("- [ ] 【20分 · 16:10】写「考试当天策略卡」（总览最后一节），填上自己最容易犯的错")
            continue

        new_cards = len([c for c in cards if c["day"] == n])
        if n == 1:
            L.append(f"- [ ] 【10分 · 08:20】（只做一次）把 Anki 卡组导入电脑版 Anki 并同步到手机　{anki}")
        L.append(f"- [ ] 【30分 · 08:30】① 复习：Anki 刷完所有到期卡　{anki}")
        rb = [x.replace("- [ ] ", "") for x in review_block(day)[1:]]
        if day.get("review_mock"):
            m = day["review_mock"]
            L.append(f"- [ ] 【40分 · 08:30】① 先给模考{m}打分：听自己的录音，对照答案 {gh(f'docs/答案/模考{m}_答案.md')}，错题进错题本")
            rb = [x for x in rb if "模考" not in x]
        for x in rb:
            L.append(f"- [ ] 【15分】① 复习：{x}　{pack}")
        L.append(f"- [ ] 【60分 · 09:40】② 单词：Anki 学新卡（卡组 {deck_name(day)}，{new_cards} 张）+ 本子抄写单词表　{pack}")
        L.append(f"- [ ] 【120分 · 10:50】③ 笔译（写在本子上，写完再看文件最下面的答案）：" + "、".join(UNITS[u][2] for u in day["write"]) + f"　{pack}")
        sight = "、".join(UNITS[u][2] for u in day["sight"])
        L.append(f"- [ ] 【60分 · 14:00】④ 视译（看原文直接说，手机录音）：{sight}　{pack}")
        if day.get("mock"):
            m = day["mock"]
            L.append(f"- [ ] 【60分 · 15:10】⑤ **模考 {m}**（约 21 分钟，不暂停、全程录音；剩下时间只听录音标出卡住的地方，**不看答案**）　{yt('mock' + m) or '电脑 output/mock' + m + '.mp4'}")
        else:
            total = 0
            for video, keys in day["video"]:
                for k, ts, url in chapter_hits(video, keys):
                    mins = chapter_minutes(video, k) or 0
                    total += mins
                    L.append(f"- [ ] 【{mins or '?'}分 · 15:10 起】⑤ 视频：{video[0]}「{k}」　"
                             + (f"[▶ 打开]({url})" if url else "（未上传）"))
            if total < 45:
                L.append(f"- [ ] 【{60 - total}分】⑤ 剩下的时间：上面的章节**再做一遍，第二遍不暂停**（第一遍可以随时暂停）")
        L.append("- [ ] 【20分 · 16:10】收尾：今天 ✗ 的题抄进错题本；看一眼明天的任务")
    return "\n".join(L) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cards, seen = [], set()
    for day in DAYS:
        for u in day["write"]:
            for it in unit_items(u):
                to = "→ 日本語に" if it["dir"] == "EN→JA" else "→ English"
                who = f"〔{it['_who']}〕<br>" if "_who" in it else ""
                cards.append(dict(day=day["n"], kind="sentence", unit=u, front=f"{who}{it['src']}<br><i>{to}</i>",
                                  back=f"<b>{it['ref']}</b><br><br>{it.get('note', '')}"))
                if u.startswith(("N", "T")):  # 数字题和句型题本身就是单词卡，不再拆
                    continue
                for front, back in vocab_from_note(it.get("note", "")):
                    if front in seen:
                        continue
                    seen.add(front)
                    cards.append(dict(day=day["n"], kind="vocab", unit=u, front=front, back=back))

    with open(OUT / "anki_tobis_10days.csv", "w", encoding="utf-8", newline="") as f:
        f.write("#separator:Comma\n#html:true\n#notetype:Basic\n#columns:Front,Back,Deck,Tags\n#deck column:3\n#tags column:4\n")
        w = csv.writer(f, quoting=csv.QUOTE_ALL)
        for c in cards:
            day = DAYS[c["day"] - 1]
            w.writerow([c["front"], c["back"], deck_name(day), f"tobis d{c['day']:02d} {c['kind']} {c['unit']}"])

    for day in DAYS:
        (OUT / day_file(day)).write_text(write_day(day, cards), encoding="utf-8", newline="\n")
    (OUT / "00_总览.md").write_text(overview(cards), encoding="utf-8", newline="\n")
    (OUT / "10日计划_任务清单.md").write_text(task_plan(cards), encoding="utf-8", newline="\n")
    by_day = {}
    for c in cards:
        by_day[c["day"]] = by_day.get(c["day"], 0) + 1
    print("cards:", len(cards), by_day)


if __name__ == "__main__":
    main()
