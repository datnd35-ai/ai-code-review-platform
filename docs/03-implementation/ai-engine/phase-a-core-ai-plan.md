# Phase A – Core AI Implementation Plan

> Focus: real LLM-backed review, typed output and validation  
> Source of truth for implementation status: `implementation-status-and-roadmap.md`

## Goal

Move the AI Engine from scaffolding/rule-based placeholders to a working core review flow.

## Main capabilities

- LLM provider interface and concrete provider implementation
- ReviewAgent prompts for logic, security and code quality
- Structured finding output
- ReviewValidator for schema, severity/category and file/line validation
- AgentLoop / AgentRunner and Review Workflow wired to the provider

## Main source modules

| Module | Responsibility |
|---|---|
| `llm/provider.py` | Provider abstraction |
| `llm/openai_provider.py` | OpenAI implementation, timeout/retry and usage metadata |
| `agents/review_agent.py` | Review task and LLM invocation |
| `prompts/` | System and category-specific instructions |
| `validators/review_validator.py` | Structured output and finding validation |
| `harness/agent_loop.py` | Core execution loop |
| `harness/agent_runner.py` | Run lifecycle |
| `workflows/review_workflow.py` | End-to-end review orchestration |

## Acceptance criteria

- [ ] Provider can be injected/mock-tested.
- [ ] LLM returns findings conforming to the agreed schema.
- [ ] Invalid outputs are rejected or handled predictably.
- [ ] File paths, line numbers, severity and category are validated.
- [ ] Retry/timeout and provider error handling are tested.
- [ ] Core review workflow can execute against a fixture PR input.

## Implementation notes

Preserve module boundaries and existing provider contracts. Add tests with a mock provider before using live API calls. Track token usage and model metadata when the provider exposes them.
