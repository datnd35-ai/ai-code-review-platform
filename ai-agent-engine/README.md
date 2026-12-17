# AI Agent Engine

Engine độc lập phục vụ AI workflows cho AI Code Review Platform.

## Architecture (updated)

```text
src/agent_engine/
├── harness/
│   ├── agent_runner.py
│   ├── agent_loop.py
│   └── agent_state.py
├── agents/
│   └── review_agent.py
├── reviewers/
│   ├── logic_reviewer.py
│   ├── security_reviewer.py
│   └── quality_reviewer.py
├── context/
│   └── context_builder.py
├── tools/
│   ├── registry.py
│   └── executor.py
├── validators/
│   └── review_validator.py
└── workflows/
	└── review_workflow.py
```

## Execution flow

1. `ReviewWorkflow` gọi `AgentRunner`.
2. `AgentRunner` khởi tạo `AgentState` và chạy `AgentLoop`.
3. `ReviewAgent` build context, gọi các reviewer (`logic`, `security`, `quality`).
4. `ReviewValidator` lọc findings hợp lệ và trả kết quả cuối.

## Backward compatibility

- Module cũ `agent_engine.agent_loop.*` và `agent_engine.workflow.*` vẫn hoạt động qua compatibility wrappers.

## Phase A (Core AI) configuration

`ReviewAgent` có thể gọi LLM thật qua `OpenAIProvider` nếu set các biến môi trường sau:

- `OPENAI_API_KEY` (required để bật LLM mode)
- `AI_LLM_MODEL` (default: `gpt-4o-mini`)
- `AI_LLM_TIMEOUT_SECONDS` (default: `45`)
- `AI_LLM_MAX_RETRIES` (default: `1`)
- `AI_LLM_RETRY_ON_TIMEOUT` (default: `false`)

Nếu không có `OPENAI_API_KEY`, engine sẽ dùng fallback heuristic reviewers để vẫn chạy được local/dev.

## Langfuse tracing (optional)

Project đã tích hợp sẵn auto-instrumentation cho OpenAI calls qua `langfuse.openai`.

Chỉ cần set thêm:

- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_HOST` (ví dụ: `https://jp.cloud.langfuse.com`)

`LANGFUSE_BASE_URL` vẫn được hỗ trợ để tương thích cũ (engine sẽ tự map sang `LANGFUSE_HOST` nếu chưa set).

Khi có đủ `LANGFUSE_PUBLIC_KEY` + `LANGFUSE_SECRET_KEY`, `OpenAIProvider` sẽ tự chuyển sang Langfuse wrapper để mọi lần gọi LLM xuất hiện trong mục Tracing của Langfuse.
