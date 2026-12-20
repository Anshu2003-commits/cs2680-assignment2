import argparse
import json
import os
import subprocess
from openai import OpenAI

MODEL = "qwen/qwen3.6-35b-a3b"
BASE_URL = os.environ.get("CS2680_BASE_URL", "https://openrouter.ai/api/v1")
MAX_STEPS = 15

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "Run a shell command in the working folder and return its output.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "The shell command to run"},
                },
                "required": ["command"],
            },
        },
    },
    {
         "type": "function",
         "function": {
              "name": "read_file",
              "description": "Read a text file inside a working folder and return its contents",
              "parameters": {
                   "type": "object",
                   "properties": {
                        "path": {"type": "string", "description": "File path relative to working folder"},
                   },
                   "required": ["path"]
              }
         }
    }
]


def call_model(client, messages):
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        extra_body={"reasoning": {"effort": "low"}},
    )
    return resp


def run_bash(command, workdir):
    result = subprocess.run(
        command,
        shell=True,
        cwd=workdir,                  # blank 1
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result.stdout + result.stderr

def read_file(path, workdir):
     full_path = os.path.join(workdir, path)
     try:
        with open(full_path, encoding="utf-8") as f:
            return f.read()
     except Exception as e:
         return "ERROR:" + str(e)

def execute_tool(name, argdicts, workdir):
    if name == "bash":
        return run_bash(argdicts["command"], workdir)
    if name == "read_file":
        return read_file(argdicts['path'], workdir)
    return "ERROR: unknown tool" + name

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--problem", required=True)
    parser.add_argument("--log", action="store_true")
    parser.add_argument("workdir")
    args = parser.parse_args()

    client = OpenAI(base_url=BASE_URL, api_key=os.environ["CS2680_API_KEY"], timeout=120)

    messages = [
        {"role": "system", "content": "You are a coding agent working in the given folder."},
        {"role": "user", "content": args.problem},
    ]

    total_cost = 0.0
    for step in range(MAX_STEPS):                                   # blank 1: the limit
        resp = call_model(client, messages)
        total_cost += getattr(resp.usage, "cost", 0) or 0
        reply = resp.choices[0].message
        messages.append(reply)

        if not reply.tool_calls:                                     # blank 2: "did it ask for a tool?"
            print("FINAL:", reply.content)
            break

        for call in reply.tool_calls:
                args_dict = json.loads(call.function.arguments)
                output = execute_tool(call.function.name, args_dict, args.workdir)
                print("STEP", step, "| tool:", call.function.name, args_dict)
                print("TOOL OUTPUT:", output)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
    else:
        raise RuntimeError("step limit reached without a final answer")

    print("total cost:", total_cost)


if __name__ == "__main__":
    main()