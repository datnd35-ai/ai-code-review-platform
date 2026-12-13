from agent_engine import AgentRunner, ReviewWorkflow


def test_review_workflow_end_to_end() -> None:
    workflow = ReviewWorkflow()
    result = workflow.run(
        {
            "repository": "datnd35/ai-code-review-platform",
            "pull_request": 42,
            "diff": "+++ b/app.py\n+print('hello')\n+# TODO: remove debug",
        }
    )

    assert result["status"] == "completed"
    assert result["iterations"] == 1
    assert isinstance(result["findings"], list)
    assert any(f["reviewer"] == "quality" for f in result["findings"])


def test_agent_runner_security_finding() -> None:
    runner = AgentRunner()
    result = runner.run_review({"diff": "+++ b/security.py\n+value = eval(user_input)"})

    assert result["status"] == "completed"
    assert any(f["reviewer"] == "security" for f in result["findings"])
