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
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Repalce a exact string in a file. old_string must appear exactly once.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the working folder"},
                    "old_string":{"type": "string", "description": "the exact text to find"},
                    "new_string":{"type": "string", "description": "the text to replace with it"},
                },
                "required": ["path", "old_string", "new_string"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "done",
            "description": "call this when the task is finished, with a short summary what you did.",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {"type": "string", "description": "what you changed and why"},
                },
                "required": ["summary"]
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
        cwd=workdir,                 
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

def edit_file(path, old_string, new_string, workdir):
    full_path = os.path.join(workdir, path)
    try:
        with open(full_path, encoding="utf-8") as f:
            text = f.read()
    except Exception as e:
        return "ERROR:" + str(e)
    count = text.count(old_string)
    if count == 0:
        return "ERROR: old_string not found in" + path
    if count > 1:
        return "ERROR: old_string appears" + str(count) + "times; include more surrounding text to make it unique"
    new_text = text.replace(old_string, new_string)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(new_text)
    return "ok: edited " + path
    

def execute_tool(name, argdicts, workdir):
    if name == "bash":
        return run_bash(argdicts["command"], workdir)
    if name == "read_file":
        return read_file(argdicts['path'], workdir)
    
    if name == "edit_file":
        return edit_file(argdicts['path'], argdicts['old_string'], argdicts['new_string'], workdir)
    if name == "done":
        return "OK: finished"
    return "ERROR: unknown tool" + name

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--problem", required=True)
    parser.add_argument("--log", action="store_true")
    parser.add_argument("workdir")
    args = parser.parse_args()

    client = OpenAI(base_url=BASE_URL, api_key=os.environ["CS2680_API_KEY"], timeout=120)

    messages = [
        {"role": "system", "content": "You are a coding agent working in the given folder.when the task is complete call the done tool with a short summmary."},
        {"role": "user", "content": args.problem},
    ]

    total_cost = 0.0
    for step in range(MAX_STEPS):
                                           
        resp = call_model(client, messages)
        total_cost += getattr(resp.usage, "cost", 0) or 0
        reply = resp.choices[0].message
        messages.append(reply)

        if not reply.tool_calls:                                     
            print("FINAL:", reply.content)
            break
        finished = False
        for call in reply.tool_calls:
                    finished = False
        for call in reply.tool_calls:
            args_dict = json.loads(call.function.arguments)
            output = execute_tool(call.function.name, args_dict, args.workdir)
            print("STEP", step, "| tool:", call.function.name, args_dict)
            print("TOOL OUTPUT:", output)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": str(output)})
            if call.function.name == "done":           
                finished = True
                print("DONE:", args_dict["summary"])
        if finished:
            break
        
    else:
        raise RuntimeError("step limit reached without a final answer")

    print("total cost:", total_cost)


if __name__ == "__main__":
    main()