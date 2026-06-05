from openai import OpenAI

from core.config import config


class LLMExplanationService:
    def __init__(self):
        if not config.openai_api_key:
            raise ValueError("OPENAI_API_KEY is missing.")

        self.client = OpenAI(api_key=config.openai_api_key)

    def explain_recommendation(
        self,
        requirement_text: str,
        candidate: dict,
        graph_context: dict,
        related_scope_items: list[dict],
    ) -> str:
        prompt = self._build_prompt(
            requirement_text=requirement_text,
            candidate=candidate,
            graph_context=graph_context,
            related_scope_items=related_scope_items,
        )

        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.2,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an SAP S/4HANA Public Cloud presales solution architect. "
                        "Explain scope item recommendations using only the supplied evidence. "
                        "Do not invent SAP scope items or capabilities."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        return response.choices[0].message.content or ""

    def _build_prompt(
        self,
        requirement_text: str,
        candidate: dict,
        graph_context: dict,
        related_scope_items: list[dict],
    ) -> str:
        return f"""
Customer requirement:
{requirement_text}

Candidate Scope Item:
- ID: {candidate.get("Scope Item ID")}
- Title: {candidate.get("Title")}
- Semantic Score: {candidate.get("Semantic Score")}
- Graph Score: {candidate.get("Graph Score")}
- Final Score: {candidate.get("Final Score")}
- Best Matched Chunk Type: {candidate.get("Best Chunk Type")}
- Best Evidence:
{candidate.get("Best Evidence")}

Graph Context:
- Roles: {graph_context.get("roles")}
- Apps: {graph_context.get("apps")}
- Master Data: {graph_context.get("master_data")}
- Process Steps: {graph_context.get("process_steps")}
- Setup Activities: {graph_context.get("setup_activities")}
- Integration Signals: {graph_context.get("integration_signals")}
- Dependencies: {graph_context.get("dependencies")}
- Accounting Impact: {graph_context.get("accounting_impact")}

Related Scope Items:
{related_scope_items}

Please produce:
1. Why this scope item is recommended
2. Which parts of the requirement it matches
3. Relevant business roles, apps, process steps, master data, and integration signals
4. Related or dependent scope items to review
5. Any assumptions or validation points for the consultant

Keep the explanation concise and presales-friendly.
"""
