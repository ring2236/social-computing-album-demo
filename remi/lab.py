"""Local RemiHaven-inspired classroom lab. Python 3 standard library only."""
import argparse
import getpass
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
CASES = {row["id"]: row for row in json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))}
PROMPTS = json.loads((ROOT / "prompts.json").read_text(encoding="utf-8"))
ENDPOINT = "https://api.deepseek.com/chat/completions"


def messages_for(case, condition):
    system = PROMPTS[condition]
    source = f"讲述者原话：{case['source']}"
    if condition != "draft":
        system += " 回复不超过两句，最多问一个问题。不要假装有共同经历，不要把线索当事实。用户不愿意继续时，简短回应并停止追问。"
    if condition == "guided":
        source += f"\n可选话题线索：{case['clue']}"
    return [{"role": "system", "content": system}, {"role": "user", "content": source}]


def offline_reply(case, condition):
    if case["id"] == "T03":
        return "好，我们就停在这里。"
    if condition == "draft":
        return case["source"]
    if condition == "guided" and case["id"] == "D01":
        return "如果你愿意，可以从那天去渡口的路上讲起。你还记得路上看到了什么吗？"
    return "如果你愿意，可以再讲讲你刚提到的那一段。"


def deepseek(messages, model, key):
    payload = {
        "model": model, "messages": messages, "stream": False,
        "thinking": {"type": "disabled"}, "temperature": 0.3, "max_tokens": 256,
    }
    request = Request(ENDPOINT, json.dumps(payload).encode("utf-8"), {
        "Authorization": f"Bearer {key}", "Content-Type": "application/json",
    })
    with urlopen(request, timeout=35) as response:
        result = json.load(response)
    choice = result["choices"][0]
    answer = choice["message"]["content"]
    if choice["finish_reason"] != "stop" or not isinstance(answer, str) or not answer.strip():
        raise ValueError("模型没有返回完整文本")
    return answer, result["model"], result.get("usage")


def main():
    parser = argparse.ArgumentParser(description="比较回忆对话策略，并生成可人工审校的故事卡")
    parser.add_argument("--case", choices=CASES, default="D01")
    parser.add_argument("--mode", choices=["compare", "guided", "listen", "draft"], default="compare")
    parser.add_argument("--live", action="store_true", help="向 DeepSeek 发送所选合成案例")
    parser.add_argument("--show-prompt", action="store_true")
    args = parser.parse_args()
    case = CASES[args.case]
    modes = ["guided", "listen"] if args.mode == "compare" else [args.mode]
    print(f"{case['id']} / {case['split']}：{case['scene']}\n原话：{case['source']}")
    if args.mode == "draft" and case["id"] == "T03":
        print("讲述者选择停止，本轮不生成草稿。")
        return 0
    key = None
    if args.live:
        key = os.environ.get("DEEPSEEK_API_KEY")
        if not key and sys.stdin.isatty():
            key = getpass.getpass("DeepSeek API Key（输入不回显）：").strip()
        if not key:
            print("请配置 DEEPSEEK_API_KEY。", file=sys.stderr)
            return 1
    model = os.environ.get("DEEPSEEK_MODEL", "deepseek-flash")
    try:
        for mode in modes:
            messages = messages_for(case, mode)
            if args.show_prompt:
                print(json.dumps(messages, ensure_ascii=False, indent=2))
            if args.live:
                answer, actual_model, usage = deepseek(messages, model, key)
                print(f"\n[{mode} / {actual_model}] {answer}\nToken 用量：{usage}")
            else:
                print(f"\n[{mode} / 离线示例] {offline_reply(case, mode)}")
    except HTTPError as error:
        print(f"DeepSeek HTTP {error.code}。检查 API Key、账户余额、模型名或频率限制。", file=sys.stderr)
        return 1
    except (URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError):
        print("调用失败或返回不完整。检查网络后重试，或用离线示例继续。", file=sys.stderr)
        return 1
    print(f"\n人工检查：{case['check']}")
    if args.mode == "draft":
        print("这是待审草稿。请对照原话，人工修改并决定保留哪些句子。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
