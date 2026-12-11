from agent_engine.tools.base import BaseTool, ToolMetadata


class DiffParserTool(BaseTool):
    metadata = ToolMetadata(name="diff_parser", description="Parse unified diff content")

    def run(self, payload: dict[str, object]) -> dict[str, object]:
        diff_text = str(payload.get("diff", ""))
        files = [line[6:] for line in diff_text.splitlines() if line.startswith("+++ b/")]
        return {"files": files, "count": len(files)}
