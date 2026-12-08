#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 cn-math-taxonomy 的知识点/题库裁剪、切分，输出到 data/course/。

用法：
    python tools/build_course.py <仓库数据目录> [输出目录]

输出：
    data/course/index.json          学科、年级、数量清单
    data/course/<subject>-<g>.json  一个学科一个年级一个文件（知识点 + 该年级题目）
"""
import json, os, sys, collections

SRC = sys.argv[1] if len(sys.argv) > 1 else r"D:/学习/.ref/cn-math-taxonomy"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "course")

PREFIX = {"cnm": "math", "cnc": "chinese", "cne": "english", "cnp": "physics",
          "cnd": "morality", "cns": "science", "cnh": "history", "cnb": "biology",
          "cng": "geography", "cnz": "politics", "cnk": "chemistry"}

SUBJECTS = [
    ("chinese",  "语文",     "#9f1239"),
    ("math",     "数学",     "#0f6e62"),
    ("english",  "英语",     "#4338ca"),
    ("science",  "科学",     "#047857"),
    ("morality", "道德与法治", "#c2410c"),
    ("physics",  "物理",     "#b45309"),
    ("chemistry", "化学",    "#de3b16"),
    ("biology",  "生物",     "#3f6212"),
    ("history",  "历史",     "#6b5344"),
    ("geography", "地理",    "#0e7490"),
    ("politics", "思想政治", "#3730a3"),
]

SENIOR_LABEL = {
    "math":      {10: "必修一", 11: "必修二", 12: "选必一", 13: "选必二", 14: "选必三"},
    "chinese":   {10: "必修上", 11: "必修下", 12: "选必上", 13: "选必中", 14: "选必下"},
    "english":   {10: "必修一", 11: "必修二", 12: "必修三", 13: "选必一", 14: "选必二", 15: "选必三", 16: "选必四"},
    "physics":   {10: "必修一", 11: "必修二", 12: "必修三", 13: "选必一", 14: "选必二", 15: "选必三"},
    "history":   {10: "必修一", 11: "必修二", 12: "选必一", 13: "选必二", 14: "选必三"},
    "geography": {10: "必修一", 11: "必修二", 12: "选必一", 13: "选必二", 14: "选必三"},
    "biology":   {10: "必修一", 11: "必修二", 12: "选必一", 13: "选必二", 14: "选必三"},
    "chemistry": {10: "必修一", 11: "必修二", 12: "选必一", 13: "选必二", 14: "选必三"},
    "politics":  {10: "必修一", 11: "必修二", 12: "必修三", 13: "必修四", 14: "选必一", 15: "选必二", 16: "选必三"},
}

CN_NUM = "一二三四五六七八九十"


def grade_label(subj, g):
    if g <= 6:
        return CN_NUM[g - 1] + "年级"
    if g <= 9:
        return CN_NUM[g - 1] + "年级"
    return SENIOR_LABEL.get(subj, {}).get(g, "高中")


def stage_of(g):
    if g <= 6:
        return "小学"
    if g <= 9:
        return "初中"
    return "高中"


def load(name):
    with open(os.path.join(SRC, "data", name), encoding="utf-8") as f:
        return json.load(f)


def main():
    topics = load("topics.json")
    qindex = load(os.path.join("questions", "index.json"))
    deps = load("dependencies.json")

    by_id = {t["id"]: t for t in topics}
    # 依赖关系：只用硬依赖，按 topicId 归并
    dep_map = collections.defaultdict(list)
    for d in deps:
        if d.get("strength") != "hard":
            continue
        pre = by_id.get(d.get("prerequisiteId"))
        if not pre:
            continue
        dep_map[d["topicId"]].append({"id": pre["id"], "name": pre["name"],
                                      "why": (d.get("reason") or "").strip()})

    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.endswith(".json"):
            os.remove(os.path.join(OUT, old))

    subj_of = {}
    for t in topics:
        subj_of[t["id"]] = PREFIX.get(t["id"][:3])

    index = {"v": 1, "built": "2026-12-06", "subjects": []}
    total_t = total_q = 0
    stat = []

    for subj, name, color in SUBJECTS:
        meta = qindex["subjects"].get(subj)
        if not meta:
            continue
        with open(os.path.join(SRC, "data", "questions", meta["file"]), encoding="utf-8") as f:
            questions = json.load(f)

        q_by_topic = collections.defaultdict(list)
        orphan = 0
        for q in questions:
            if q["topicId"] not in by_id:
                orphan += 1
                continue
            q_by_topic[q["topicId"]].append(q)
        if orphan:
            print("  ! %s 有 %d 道题找不到知识点，已跳过" % (subj, orphan))

        sub_topics = [t for t in topics if subj_of.get(t["id"]) == subj]
        grades = sorted({t["grade"] for t in sub_topics})
        gmeta = []

        for g in grades:
            ts = [t for t in sub_topics if t["grade"] == g]
            out_topics = []
            qmap = {}
            nq = 0
            for t in ts:
                item = {
                    "id": t["id"],
                    "name": t["name"],
                    "domain": t.get("domain") or "",
                    "chapter": t.get("chapter") or "",
                    "desc": (t.get("description") or "").strip(),
                    "goals": [x.strip() for x in (t.get("mastery_criteria") or []) if x and x.strip()],
                }
                diag = t.get("diagnostic_question") or {}
                if diag.get("question"):
                    item["diag"] = {"q": diag["question"], "a": diag.get("answer") or ""}
                pre = dep_map.get(t["id"])
                if pre:
                    item["pre"] = pre
                out_topics.append(item)

                qs = []
                for q in q_by_topic.get(t["id"], []):
                    qq = {
                        "id": q["id"],
                        "t": q["type"],
                        "p": (q.get("prompt") or "").strip(),
                        "a": str(q.get("answer", "")),
                        "e": (q.get("explanation") or "").strip(),
                        "d": q.get("difficulty") or "basic",
                    }
                    if q.get("choices"):
                        qq["c"] = [{"k": c["key"], "x": c["text"]} for c in q["choices"]]
                    qs.append(qq)
                if qs:
                    qmap[t["id"]] = qs
                    nq += len(qs)

            label = grade_label(subj, g)
            data = {
                "s": subj, "g": g, "label": label, "stage": stage_of(g),
                "topics": out_topics, "q": qmap,
            }
            path = os.path.join(OUT, "%s-%d.json" % (subj, g))
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, separators=(",", ":"))

            gmeta.append({"g": g, "label": label, "stage": stage_of(g),
                          "t": len(out_topics), "q": nq})
            total_t += len(out_topics)
            total_q += nq

        index["subjects"].append({"id": subj, "name": name, "color": color, "grades": gmeta})
        stat.append((name, len(sub_topics), sum(x["q"] for x in gmeta), len(grades)))

    index["totals"] = {"topics": total_t, "questions": total_q}
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))

    print("\n学科\t知识点\t题目\t年级数")
    for row in stat:
        print("%s\t%d\t%d\t%d" % row)
    print("合计\t%d\t%d" % (total_t, total_q))
    sizes = sorted(((os.path.getsize(os.path.join(OUT, f)), f) for f in os.listdir(OUT)), reverse=True)
    print("\n最大文件：")
    for sz, f in sizes[:6]:
        print("  %6.0f KB  %s" % (sz / 1024, f))
    print("目录合计 %.1f MB，%d 个文件" % (sum(s for s, _ in sizes) / 1048576, len(sizes)))


if __name__ == "__main__":
    main()
