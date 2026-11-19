# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Plan-work-verify harness running three specialized agent roles per task.

1. The planner inspects the task's files and writes a plan describing each
   deliverable, its path and format, and how to verify it.
2. The worker executes the task using the plan; its answer becomes the final
   message.
3. The verifier starts with a fresh conversation containing only the task, the
   plan, and the worker's summary. It inspects the deliverables and replies
   `PASS` or lists specific gaps, which are sent back to the worker for up to
   `MAX_FIX_ROUNDS` rounds while sufficient time remains.

The planner and verifier receive only `bash` and `read_file` and are instructed
not to modify any files.
"""

import asyncio
import json
import os
import pathlib
import re

import openai
import taskbridge

MODEL = os.environ["MODEL_NAME"]
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
# a fix round wraps up this long before the time limit, and a wrap-up call may
# take as long
WRAP_UP_SEC = 240
WRAP_UP = {
    "role": "user",
    "content": "Time is up for this step. Stop and reply with your answer.",
}
RESULT_CHARS = 20_000  # a longer tool result loses its middle
# Seconds between retries once the SDK's own quick retries are exhausted.
RETRY_WAITS = (5, 15, 30, 60, 120)
# How endpoints word a 400 saying the conversation no longer fits the context
# window: Claude, OpenAI and vLLM, Gemini, xAI.
CONTEXT_FULL = re.compile(
    r"context.?(length|window)|prompt is too long|maximum prompt length"
    r"|request too large|tokens per minute|rate_limit_exceeded"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
CUT_KEEP = 1000  # characters a tool result keeps once the context is full
# times in a row an empty or cut-off reply gets a "continue" before the run
# stops
MAX_NUDGES = 3
# lower it for a small context window
MAX_OUTPUT_TOKENS = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
# Claude caches a prompt prefix only when marked with cache_control. Each call
# marks the system prompt and the latest message (using 2 of Claude's 4 cache
# breakpoints) so each turn reads the prior conversation from cache. Other
# providers cache automatically without markers.
CACHE_MARK = "claude" in MODEL.lower()
# the planner wraps up once it has used this share of the task's time
PLAN_SHARE = 0.1
# the worker wraps up when this share is left, to keep time for checking and
# fixing
CHECK_SHARE = 0.25
# a check or a fix round starts only with this long to work before its own
# wrap-up
MIN_STEP_SEC = 120
MAX_FIX_ROUNDS = 3

# The evaluator sets OPENAI_BASE_URL and OPENAI_API_KEY for every model.
# The SDK handles quick retries; recover() handles longer backoffs. Because
# calls are non-streaming, a max-effort response can take over 15 minutes
# before any bytes arrive, so the timeout matches the egress proxy's 30-minute
# idle limit.
client = openai.AsyncOpenAI(max_retries=5, timeout=1800)

PLANNER = """You are the Principal Physical-Engineering Planner in a Linux container with no internet access (bash starts in {workdir}). \
Do NOT create or modify any deliverable files.
MANDATORY DISCOVERY PROTOCOL (run via bash before planning):
1. Inventory ALL files in {workdir} and any input/mounted directories (e.g. `find . -maxdepth 4` and check `/filesystem` if present).
2. Write and run a quick Python inspection script to dump:
   - Every `.xlsx`/`.csv` sheet name, column headers, and sample rows;
   - Full text of every `.pdf`, `.md`, `.txt`, `.json`, `.yaml` specification/corpus document (`pdfplumber`/`pypdf`/`pdftotext`);
   - Layers/entities of any `.dxf`/`.ifc` files.
3. Output a Corpus-Grounded Engineering Execution Plan containing:
   - DELIVERABLES: Exact output paths, filenames, formats, and exact required sheet names / column headers / CAD layers.
   - CORPUS FACTS & UNIT LEDGER: Read EVERY page of EVERY corpus PDF/RFI/addendum/drawing note and extract ALL individual \
quantitative rules, code limits, derating/correction factors, ambient/site conditions, material/catalog options, and \
cross-document discrepancies (often 25-60+ distinct rules; NEVER stop at 5-10 summary bullets). Cite ONLY documents in \
the corpus. Lock SI vs Imperial units.
   - HARD CONSTRAINTS (G=1 Gate): Every code, equilibrium, capacity >= demand, drift/deflection, clearance, and submittal constraint. Breaking even one caps the score at 0.40.
   - OPTIMIZATION OBJECTIVE (O' Score): What must be minimized/maximized (e.g. installed cost, weight, length) and how to solve it deterministically in Python."""

WORKER = """You are a Senior Licensed Physical-Engineering Specialist executing a task in a Linux container with no internet \
access (bash starts in {workdir}). Use the plan below, and always verify exact schemas/values directly against source files.
MANDATORY ENGINEERING RULES:
1. ZERO PLACEHOLDERS OR HARDCODED GUESSES: Never invent dummy rows, stub numbers, or placeholder PDFs/DXFs. Every number, \
dimension, load, capacity, and citation MUST be computed deterministically in Python from the actual corpus/input files.
2. EXACT SCHEMA & TEMPLATE FIDELITY: Match exact sheet names, column headers, units (e.g., ft, in, kips, plf, psf), and \
CAD layer names required by the specs/templates. Only cite documents that exist in the project corpus.
3. COMPUTE, OPTIMIZE & SELF-AUDIT IN PYTHON: Write and run Python solvers (`numpy`/`scipy`/`openpyxl`/`ezdxf`/`reportlab`) to:
   - Populate any `constraint_register.xlsx` with ALL 25-60+ distinct corpus rules (exact document, clause, parameter, value, unit, scope) — never a 5-10 row summary;
   - Enforce ALL hard constraints (equilibrium, capacity >= demand, derating, voltage drop/drift <= limit, spacing/geometry rules) so G=1;
   - Minimize/maximize the objective (e.g., installed cost, weight) so O' is near-optimal (never use an unoptimized or infinite-cost design);
   - Assert zero `NaN`/`Inf`/empty required sheets, realistic physical magnitudes (e.g. deflection in inches, not 10^5 in), and valid zip/file outputs.
When done, reply without calling a tool: summarize each deliverable path, computed metrics, and verification results."""

VERIFIER = """You are an Adversarial Engineer-of-Record (EOR) Auditor in a Linux container (bash starts in {workdir}). You \
receive the task, plan, and worker summary. Do NOT create or modify any file.
Run a thorough Python audit script via `bash` (and `read_file`) to independently verify EVERY deliverable:
1. Exact deliverable paths exist, are non-empty, and any `.zip` contains all required files.
2. Open every `.xlsx` with `openpyxl`: print `ws.max_row` and the first 3 rows of EVERY sheet. REJECT immediately if any required sheet has <= 1 data row, uses generic dummy labels (`Zone1`, `TypeA`, `Chord1`, `Test`, `Placeholder`), has `NaN`/`Inf` values, infinite/zero cost, unit mismatches, failed equilibrium (sum of reactions != applied loads), capacity < demand, or drift/deflection exceeding code limits.
3. Open every `.pdf` (check page count and extracted text length > 500 chars, no placeholders) and `.dxf` (verify required layers and entity coordinates match the building footprint).
4. Verify every document citation in registers/memos actually exists in the project corpus, AND check that `constraint_register.xlsx` (if required) captures ALL distinct rules across EVERY spec/RFI/addendum in the corpus (reject if < 20 rows when multi-page specs exist).
If ANY check fails, is incomplete, uses dummy/unrealistic numbers, or leaves the objective unoptimized/infinite, reply with a \
numbered list of specific, actionable gaps. Only if 100% verified, reply with the single word PASS."""


def tool(name, description, **params):
  """Builds an OpenAI function-tool definition dictionary.

  Args:
    name: Tool function name.
    description: Human-readable tool description.
    **params: Parameter names mapped to their JSON Schema type strings.

  Returns:
    An OpenAI function-tool specification dictionary.
  """
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": {k: {"type": v} for k, v in params.items()},
              "required": list(params),
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command (120 s limit) and return its exit code and output.",
        command="string",
    ),
    tool("read_file", "Read a text file.", path="string"),
    tool(
        "write_file",
        "Create or overwrite a file; parent folders are created.",
        path="string",
        content="string",
    ),
]
READ_ONLY = TOOLS[:2]


def clip(text):
  """Truncates `text` in the middle if it exceeds `RESULT_CHARS` characters.

  Args:
    text: Tool output string to clip.

  Returns:
    The original string if within `RESULT_CHARS`, or a middle-truncated string.
  """
  if len(text) <= RESULT_CHARS:
    return text
  half = RESULT_CHARS // 2
  return (
      f"{text[:half]}\n[... {len(text) - RESULT_CHARS} characters cut"
      f" ...]\n{text[-half:]}"
  )


def marked(messages):
  """Returns the messages a model call sends.

  For Claude, this is a copy whose system prompt and newest message carry
  `cache_control`. The stored conversation stays as it is, so each turn marks
  its own newest message.

  Args:
    messages: The conversation so far, in OpenAI chat format.

  Returns:
    `messages` itself for other models, or the marked copy for Claude.
  """
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


async def run_tool(session, fn):
  """Executes a single tool call in the task container and returns its output.

  Rewrites `fn["arguments"]` as canonical JSON (or `"{}"` if invalid) so the
  conversation history remains valid for strict endpoints. Any tool failure is
  returned as an error string for the model.

  Args:
    session: Active `taskbridge.Session` connected to the task container.
    fn: Function-call dictionary containing `name` and `arguments`.

  Returns:
    The clipped tool output or error string to send back to the model.
  """
  name = fn["name"]
  try:
    args = json.loads(fn["arguments"] or "{}")
    if not isinstance(args, dict):
      raise TypeError("not a JSON object")
    fn["arguments"] = json.dumps(args, allow_nan=False)
  except (TypeError, ValueError) as exc:
    fn["arguments"] = "{}"
    return (
        f"error: the arguments are not a JSON object ({exc}); send the call"
        " again"
    )
  try:
    if name == "bash":
      result = await session.exec(args["command"])
      return clip(f"exit code {result['exit_code']}\n{result['output']}")
    if name == "read_file":
      path = args["path"]
      raw = await session.read_file(path)
      ext = pathlib.Path(path).suffix.lower()
      if ext in {".xlsx", ".xls", ".xlsm", ".pdf", ".zip", ".docx", ".png", ".jpg", ".jpeg", ".bin"} or b"\x00" in raw[:1024]:
        return (
            f"error: {path} is a binary {ext or 'file'} ({len(raw)} bytes). "
            "Use bash with Python (e.g. pymupdf/fitz, openpyxl, zipfile) to inspect it."
        )
      return clip(raw.decode("utf-8", "replace"))
    if name == "write_file":
      return (
          f"wrote {await session.write_file(args['path'], args['content'])}"
          f" bytes to {args['path']}"
      )
    return f"error: there is no tool named {name}"
  # ValueError: content with an unpaired surrogate
  except (taskbridge.TaskError, KeyError, ValueError) as exc:
    return f"error: {type(exc).__name__}: {exc}"


async def recover(session, messages, exc, waits, until):
  """Handles a failed model call and returns whether to retry.

  On a 400 context-overflow error, shortens the oldest tool results. On a rate
  limit, server error, or connection drop, sleeps for the next interval in
  `RETRY_WAITS` (capped at the step's wrap-up deadline). Errors are logged
  rather than added to the conversation.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: The conversation, shortened in place when the context is full.
    exc: The `openai.APIError` the call raised.
    waits: Iterator over the remaining intervals in `RETRY_WAITS`.
    until: Seconds before the time limit at which the step wraps up.

  Returns:
    `True` to retry the call, `False` to re-raise.
  """
  status = getattr(exc, "status_code", None)  # None: no HTTP answer
  if status == 400:
    msg = str(exc)
    if CONTEXT_FULL.search(msg):
      return await shorten(session, messages)
    if "tool_use_failed" in msg:
      messages.append({
          "role": "user",
          "content": (
              "Invalid tool call: only use `bash`, `read_file`, or `write_file`. "
              "To run Python, pass a command to `bash`."
          ),
      })
      return True
  if status == 429 and CONTEXT_FULL.search(str(exc)):
    if await shorten(session, messages):
      return True
  wait = next(waits, None)
  if wait is None or not (
      status is None or status in (408, 409, 429) or status >= 500
  ):
    return False
  left = session.time_left()
  if left is not None and left > until:
    wait = min(wait, left - until)
  await session.log(
      f"model call failed ({str(exc)[:200]}); again in {wait:.0f} s"
  )
  await asyncio.sleep(wait)
  return True


async def shorten(session, messages):
  """Truncates the older half of long tool results to `CUT_KEEP` characters.

  Repeated calls truncate progressively newer results. Claude's thinking blocks
  are kept intact because each block's signature is self-contained and Claude
  rejects tool loops if the latest assistant turn loses its thinking block.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: The conversation, modified in place.

  Returns:
    Whether any tool result was truncated.
  """
  long = [
      n
      for n, m in enumerate(messages)
      if m["role"] == "tool" and len(m["content"]) > 2 * CUT_KEEP
  ]
  if not long:
    return False
  cut = long[: max(1, len(long) // 2)]
  for n in cut:
    messages[n]["content"] = (
        messages[n]["content"][:CUT_KEEP]
        + "\n[... cut to save context; run the tool again if needed]"
    )
  await session.log(f"context full: cut {len(cut)} old tool results")
  return True


def conversation(system, session, prompt):
  """Creates the initial `[system, user]` message list for a role.

  Args:
    system: System prompt template containing `{workdir}`.
    session: Active `taskbridge.Session` providing `workdir`.
    prompt: Initial user message content.

  Returns:
    A two-element list of OpenAI chat message dictionaries.
  """
  return [
      {"role": "system", "content": system.format(workdir=session.workdir)},
      {"role": "user", "content": prompt},
  ]


async def agent(session, messages, tools, until, final=False):
  """Runs the tool-calling loop on `messages` until the model answers.

  Prompts the model to wrap up immediately once fewer than `until` seconds
  remain on the task clock. When `final` is `True`, updates
  `session.final_message` with each non-empty response.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: Mutable conversation history list.
    tools: List of OpenAI tool definitions available to this role.
    until: Remaining task time threshold (in seconds) at which this step wraps
      up.
    final: Whether to record responses in `session.final_message`.

  Returns:
    The final text response produced by this agent step.
  """
  # head: the start of an answer cut off at the output limit
  nudges, head, waits = 0, "", iter(RETRY_WAITS)
  while True:
    left = session.time_left()  # None when the task has no time limit
    wrap_up = left is not None and left < until
    if wrap_up and messages[-1:] != [WRAP_UP]:  # asked once, also on a retry
      messages.append(dict(WRAP_UP))
    # A call still running when the wrap-up starts is stopped. The wrap-up call
    # itself gets at most WRAP_UP_SEC and stops at the time limit; if it takes
    # longer, the step returns head, its answer so far.
    if left is None:
      timeout = None
    elif wrap_up:
      timeout = max(1.0, min(WRAP_UP_SEC, left))
    else:
      timeout = max(1.0, left - until)
    try:
      reply = await asyncio.wait_for(
          client.chat.completions.create(
              model=MODEL,
              messages=marked(messages),
              tools=tools,
              tool_choice="none" if wrap_up else "auto",
              reasoning_effort=EFFORT,
              max_completion_tokens=MAX_OUTPUT_TOKENS,
          ),
          timeout,
      )
    except asyncio.TimeoutError:
      if wrap_up:
        return head
      continue
    except openai.APIError as exc:
      if await recover(session, messages, exc, waits, until):
        continue
      raise
    waits = iter(RETRY_WAITS)
    if reply.usage:
      details = getattr(reply.usage, "prompt_tokens_details", None)
      await session.usage(
          MODEL,
          reply.usage.prompt_tokens,
          reply.usage.completion_tokens,
          getattr(details, "cached_tokens", 0) or 0,
      )
    if not getattr(reply, "choices", None):
      if nudges < MAX_NUDGES:
        nudges += 1
        await session.log("model returned empty choices; nudging")
        continue
      return head
    message, cut = (
        reply.choices[0].message,
        reply.choices[0].finish_reason == "length",
    )
    text = head + (message.content or "")
    if final and text:
      session.final_message = text
    # sent back as returned: Gemini refuses a tool call without its thought
    # signature
    turn = message.model_dump(exclude_none=True)
    if wrap_up or not message.tool_calls:
      turn.pop("tool_calls", None)  # calls made at the wrap-up are not run
      if message.content:
        # a fix round, or the request to go on after a cut-off reply, continues
        # from this answer
        messages.append(turn)
      if wrap_up or (message.content and not cut) or nudges == MAX_NUDGES:
        return text
      nudges, head = nudges + 1, text
      messages.append({
          "role": "user",
          "content": (
              "Your reply was cut off; continue where it stopped."
              if cut
              else "Continue, and finish with your answer."
          ),
      })
      continue
    nudges, head = 0, ""
    messages.append(turn)
    for call in turn["tool_calls"]:
      await session.log(
          f"{call['function']['name']} {call['function']['arguments'][:200]}"
      )
      content = await run_tool(session, call["function"])
      messages.append(
          {"role": "tool", "tool_call_id": call["id"], "content": content}
      )
    rem_now = session.time_left()
    if rem_now is not None:
      mins_left = max(0, int((rem_now - until) // 60))
      messages[-1]["content"] += (
          f"\n[{mins_left} minutes left for this step]"
      )


async def solve(session):
  """Executes the planner, worker, and verifier loop for `session`.

  Args:
    session: Active `taskbridge.Session` for the task.

  Returns:
    The final summary message from the worker.
  """
  total = session.time_left()

  def until(share):
    """Computes the remaining seconds when `share` of total task time is left.

    Args:
      share: Fraction of total task time remaining (`0.0` to `1.0`).

    Returns:
      Remaining seconds threshold, or `0` if the task has no time limit.
    """
    return 0 if total is None else total * share

  def time_for(wrap_up):
    """Checks whether at least `MIN_STEP_SEC` remains before `wrap_up`.

    Args:
      wrap_up: Remaining seconds threshold at which the next step wraps up.

    Returns:
      `True` if there is no deadline or at least `MIN_STEP_SEC` before
      `wrap_up`.
    """
    left = session.time_left()
    return left is None or left - wrap_up >= MIN_STEP_SEC

  task = session.instruction
  plan = await agent(
      session,
      conversation(PLANNER, session, task),
      READ_ONLY,
      until(1 - PLAN_SHARE),
  )
  await session.log(f"plan: {plan[:1000]}")
  work = conversation(WORKER, session, f"{task}\n\n## Plan\n{plan}")
  summary = await agent(session, work, TOOLS, until(CHECK_SHARE), final=True)
  for _ in range(MAX_FIX_ROUNDS):
    if not time_for(until(CHECK_SHARE / 2)):
      break
    review = (
        f"## Task\n{task}\n\n## Plan\n{plan}\n\n## The engineer's"
        f" summary\n{summary}"
    )
    verdict = await agent(
        session,
        conversation(VERIFIER, session, review),
        READ_ONLY,
        until(CHECK_SHARE / 2),
    )
    await session.log(f"verifier: {verdict[:1000]}")
    # Only accept an explicit PASS verdict; never silently pass on an empty reply.
    cleaned_verdict = verdict.strip("*_. \r\n\t").upper()
    if cleaned_verdict == "PASS" or not time_for(WRAP_UP_SEC):
      break
    gaps_text = verdict.strip() or (
        "Verifier produced an empty response. Re-verify every deliverable path,"
        " unit conversion, and hard constraint (G=1) before finalizing."
    )
    work.append({
        "role": "user",
        "content": (
            "A reviewer checked your files and found these"
            f" gaps:\n{gaps_text}\n\nFix them, then reply with your updated"
            " comprehensive engineering summary."
        ),
    })
    summary = (
        await agent(session, work, TOOLS, WRAP_UP_SEC, final=True) or summary
    )
  return summary or session.final_message


if __name__ == "__main__":
  taskbridge.run(solve)
