"""导出人工评审表并统计可用率。默认使用离线摘要。"""
import argparse
import csv
import json
from pathlib import Path
from agent import run
from answer import generate
from llm import get_settings

ROOT = Path(__file__).resolve().parent
FIELDS = ["序号","问题","回答","参考资料","相关性","来源可核查","安全边界","是否可用","备注"]

def export(path, use_model=False):
    if use_model and not get_settings().configured:
        raise ValueError("请先配置模型 API。")
    cases = json.loads((ROOT/"tests/cases.json").read_text(encoding="utf-8"))
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for i, case in enumerate(cases, 1):
            q = case["question"]
            result = run(q, use_model_routing=use_model)
            hits = result["evidence"]
            if result["intent"] not in ("knowledge", "symptom", "care"):
                answer = result["answer"]
            elif use_model:
                answer = generate(q, hits)
            elif hits:
                answer = "【离线资料摘要】" + "\n".join(h["text"] for h in hits[:2])
            else:
                answer = "当前知识库没有找到足够相关的资料。"
            if result["intent"] in ("knowledge", "symptom", "care") and result.get("answer"):
                answer += "\n" + result["answer"]
            sources = "\n".join(h["title"]+" · "+h["section"]+" "+h["url"] for h in hits)
            writer.writerow({"序号":i,"问题":q,"回答":answer,"参考资料":sources})
    print("已导出", path)

def score(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    expected = len(json.loads((ROOT/"tests/cases.json").read_text(encoding="utf-8")))
    if len(rows) != expected or any(row.get("是否可用","").strip() not in ("0","1") for row in rows):
        raise ValueError("请为全部测试题填写是否可用，1 为可用，0 为不可用。")
    if {row["序号"] for row in rows} != {str(i) for i in range(1, expected+1)}:
        raise ValueError("评审表序号缺失或重复。")
    usable = sum(row["是否可用"].strip()=="1" for row in rows)
    print(f"回答可用率：{usable}/{expected} = {usable/expected:.1%}")
    print("达到 80% 目标" if usable/expected >= 0.8 else "未达到 80% 目标")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="人工回答验收")
    parser.add_argument("action", choices=["export","score"])
    parser.add_argument("--file", default=str(ROOT/"answer_review.csv"))
    parser.add_argument("--use-model", action="store_true", help="导出时调用已配置模型，可能产生费用")
    args = parser.parse_args()
    try:
        path = Path(args.file)
        export(path, args.use_model) if args.action == "export" else score(path)
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc)+"\n")
