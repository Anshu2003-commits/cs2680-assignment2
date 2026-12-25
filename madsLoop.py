import argparse
import json
import os
import subprocess
from openai import OpenAI
from datetime import datetime, timezone
import time
import openai 
import sys
import traceback


MODEL = "qwen/qwen3.6-35b-a3b"
BASE_URL = os.environ.get("CS2680_BASE_URL", "https://openrouter.ai/api/v1")
MAX_STEPS = 80
MAX_OUTPUT_CHARS = 4000
MAX_RETRIES = 4
BASH_TIMEOUT = 120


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
              "description": "Read a text file inside the working folder. Large outputs are truncated in the middle, so for big files use grep -n to find the line, then pass start_line and end_line (about 15 lines above and 30 below). Each line is shown with its line number; the numbers are not part of the file.",
              "parameters": {
                   "type": "object",
                   "properties": {
                        "path": {"type": "string", "description": "File path relative to working folder"},
                        "start_line": {"type": "integer", "description": "First line to read, counting from 1. Optional."},
                        "end_line": {"type": "integer", "description": "Last line to read, inclusive. Optional."},
                   },
                   "required": ["path"]
              }
         }
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace a exact string in a file. old_string must appear exactly once.",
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


def call_model(client, messages, log_path, iteration):
    for attempt in range(MAX_RETRIES):
        try:
            return client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=TOOLS,
                extra_body={"reasoning": {"effort": "low"}})
        except (openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError) as e:
            if attempt == MAX_RETRIES - 1:
                raise
            backoff = 2**attempt 
            log_event(log_path, "api_retry", iteration = iteration, error = str(e), backoff_s = backoff)
            time.sleep(backoff)
     
def run_bash(command, workdir):
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=workdir,                 
            capture_output=True,
            text=True,
            timeout=BASH_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return ("ERROR: command timed out after " + str(BASH_TIMEOUT) + " seconds and was stopped. "
                "Run something smaller, for example one test file or one package, "
                "instead of a full build or the whole test suite.")
    output = result.stdout + result.stderr
    if result.returncode != 0 :
        return "ERROR: exit code " + str(result.returncode) + "\n" + output
    return output

def read_file(path, workdir, start_line = None, end_line = None):
     full_path = os.path.join(workdir, path)
     try:
        with open(full_path, encoding="utf-8", errors = "replace") as f:
            lines = f.read().splitlines()
     except Exception as e:
         return "ERROR:" + str(e)
     start = start_line or 1
     end = end_line or len(lines)
     chunk = lines[start-1:end]
     if not chunk:
         return "(no line in that range; the file has " + str(len(lines)) + " lines)"
     return "\n".join(str(n) + ": " + text for n, text in enumerate(chunk, start=start))
                                                            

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

def log_event(log_path, event, **fields):
    if log_path is None:
        return
    record = {"timestamp": datetime.now(timezone.utc).isoformat(), "event": event}
    record.update(fields)
    with open(log_path, "a") as f:
        f.write(json.dumps(record) + "\n")
    

def execute_tool(name, argdicts, workdir):
    if name == "bash":
        return run_bash(argdicts["command"], workdir)
    if name == "read_file":
        return read_file(argdicts['path'], workdir, argdicts.get("start_line"), argdicts.get("end_line"))
    
    if name == "edit_file":
        return edit_file(argdicts['path'], argdicts['old_string'], argdicts['new_string'], workdir)
    if name == "done":
        return "OK: finished"
    return "ERROR: unknown tool" + name

def truncate(text, limit=MAX_OUTPUT_CHARS):
    if len(text) <= limit:
        return text
    head = text[: limit//2]
    tail = text[-(limit)//2:]
    omitted = len(text) - len(head) - len(tail)
    return head + "\n...[truncated" + str(omitted) + "characters]...\n" + tail

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--problem", required=True)
    parser.add_argument("--log", action="store_true")
    parser.add_argument("workdir")
    args = parser.parse_args()
    log_path = None
    if args.log:
        os.makedirs("madsLoop_logs", exist_ok=True)
        log_path = "madsLoop_logs/run1.jsonl"
        log_event(log_path, "run_start", model_id=MODEL, workdir=args.workdir)


    client = OpenAI(base_url=BASE_URL, api_key=os.environ["CS2680_API_KEY"], max_retries = 0, timeout=120)

    messages = [
        {"role": "system", "content": '''You are a coding agent. You are given a bug report or feature request and a codebase in your working folder. Your job is to change the code so the problem is solved.

            Environment:
            - Every command runs in your working folder, on Linux.
            - Use bash to search (grep, find), to run code, and to run tests. Use read_file to read code before you change it. Use edit_file to change it. Use done to finish.
            - You have a limited number of steps. Do not wander.

            Rules:
            - Make the smallest change that solves the problem. Do not refactor or clean up unrelated code.
            - Do not edit test files. The real tests are separate and will replace yours.
            - Never guess what a function does. Open it and read it.
            - If a command fails, read the error before you try again. Do not repeat the same command.
            - Line numbers shown by read_file are not part of the file. Never include them in old_string.
            - If the task gives examples (inputs and their expected outputs, including odd edge cases), run every single one and compare the real output with the expected output. Do not assume an example works because the code looks right, and do not test only some of them. If any example fails, fix the code and run all of them again.
            - Before calling done, re-read the problem statement and list every behavior it asks for. For each one, run something that shows it works through the program's real code, not only through a helper you wrote. If a behavior has no edit or no check yet, do that before anything else.
            
            Steps:
            1. Explore: find the code related to the problem.
            2. Reproduce: run a test or a small script that shows the problem, before you change anything.
            3. Fix: edit the code.
            4. Verify: run the same test or script again and check that it now passes.

            Finishing:
            - Call done only after you have run something that shows the fix works. If you cannot verify it, say so in the summary.
            - The summary should say what you changed, in which file, and why.'''},

        {"role": "user", "content": args.problem},
    ]

    total_cost = 0.0
    try:
        for step in range(MAX_STEPS):
                                            
            resp = call_model(client, messages, log_path, step+1)
            log_event(log_path, "api_request", iteration=step + 1 , prompt_tokens=resp.usage.prompt_tokens , completion_tokens=resp.usage.completion_tokens , total_tokens=resp.usage.total_tokens )
            total_cost += getattr(resp.usage, "cost", 0) or 0
            reply = resp.choices[0].message
            messages.append(reply)

            if not reply.tool_calls:                                     
                print("FINAL:", reply.content, file=sys.stderr)
                log_event(log_path, "run_end", reason = "no_tool_calls", num_iterations = step + 1)
                break
            finished = False
            for call in reply.tool_calls:
                args_dict = json.loads(call.function.arguments)
                log_event(log_path, "tool_call", iteration = step + 1, tool_name = call.function.name, arguments = args_dict)
                output = execute_tool(call.function.name, args_dict, args.workdir)
                result_text = truncate(str(output))
                log_event(log_path, "tool_result", iteration = step + 1, tool_name = call.function.name, result = result_text, is_error = str(output).startswith("ERROR"))
                print("STEP", step, "| tool:", call.function.name, args_dict, file=sys.stderr)
                print("TOOL OUTPUT:", output, file=sys.stderr)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": result_text})
                if call.function.name == "done":           
                    finished = True
                    print("DONE:", args_dict["summary"], file=sys.stderr)
            if finished:
                log_event(log_path, "run_end", reason = "done", num_iterations = step + 1)
                break
            
        else:
            log_event(log_path, "run_end", reason = "step_limit", num_iterations = step + 1)
            
    except Exception:
        log_event(log_path, "run_end", reason = "error", num_iterations = step + 1)
        traceback.print_exc()
    print("total cost:", total_cost, file=sys.stderr)


if __name__ == "__main__":
    main()