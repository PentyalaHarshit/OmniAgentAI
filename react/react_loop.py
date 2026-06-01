from agents.planner_agent import PlannerAgent
from agents.rag_agent import RAGAgent
from agents.github_agent import GitHubAgent
from agents.weather_agent import WeatherAgent
from agents.sports_agent import SportsAgent
from agents.news_agent import NewsAgent
from agents.search_agent import SearchAgent
from agents.calculator_agent import CalculatorAgent
from agents.travel_agent import TravelAgent
from agents.resume_job_agent import ResumeJobAgent
from agents.coding_crew import CodingAgentFacade
from agents.debate_agent import DebateAgent
from agents.testgen_agent import TestGenAgent
from agents.refactor_agent import RefactorAgent
from agents.knowledge_graph_agent import KnowledgeGraphAgent
from crews.project_builder_crew import ProjectBuilderCrew
from agents.code_graph_agent import CodeGraphAgent
from llm import ask_llm, is_llm_unavailable


class ReActLoop:
    def __init__(self):
        self.planner = PlannerAgent()
        self.rag = RAGAgent()
        self.github = GitHubAgent()
        self.weather = WeatherAgent()
        self.sports = SportsAgent()
        self.news = NewsAgent()
        self.search = SearchAgent()
        self.calc = CalculatorAgent()
        self.travel = TravelAgent()
        self.resume_job = ResumeJobAgent()
        self.coding = CodingAgentFacade()
        self.debate = DebateAgent()
        self.testgen = TestGenAgent()
        self.refactor = RefactorAgent()
        self.knowledge_graph = KnowledgeGraphAgent()
        self.project_builder = ProjectBuilderCrew()
        self.code_graph = CodeGraphAgent()

    def run(self, query: str, route: str):
        plan = self.planner.plan(query, route)

        if route == "coding":
            context = self.rag.rag.search(query)
            result = self.coding.run(query, context)

        elif route == "rag":
            result = self.rag.run(query)

        elif route == "github":
            result = self.github.run(query)

        elif route == "weather":
            result = self.weather.run(query)

        elif route == "sports":
            result = self.sports.run(query)

        elif route == "news":
            result = self.news.run(query)

        elif route == "search":
            result = self.search.run(query)

        elif route == "calculator":
            result = self.calc.run(query)

        elif route == "travel":
            result = self.travel.run(query)

        elif route == "resume":
            result = self.resume_job.run(query)

        elif route == "debate":
            result = self.debate.run(query)

        elif route == "testgen":
            result = self.testgen.run(query)

        elif route == "refactor":
            result = self.refactor.run(query)

        elif route == "knowledge_graph":
            result = self.knowledge_graph.run(query)

        elif route == "code_graph":
            result = self.code_graph.run(query)

        elif route == "project_builder":
            result = self.project_builder.run(query)

        else:
            ans = ask_llm(query)
            if isinstance(ans, str) and ans.startswith("[LLM unavailable"):
                # Try to use the browser tool as a fallback for general queries
                try:
                    from tools.browser_tool import BrowserTool
                    browser = BrowserTool()
                    b = browser.search(query)
                    # if browser returned a dict with 'result', use it
                    if isinstance(b, dict) and b.get('result'):
                        result = {"answer": b.get('result'), "source": b.get('source', 'browser')}
                    else:
                        result = {"answer": "[LLM unavailable]"}
                except Exception:
                    result = {"answer": "[LLM unavailable]"}
            else:
                result = {"answer": ans}

        if isinstance(result, dict) and result.get("skip_summarize") and result.get("final"):
            return {
                "route": route,
                "tot_plan": plan,
                "raw_result": result,
                "final": result["final"],
            }

        final_prompt = f"""
Summarize this result clearly for the user.

Query:
{query}

Route:
{route}

Result:
{result}
"""

        final = ask_llm(final_prompt)

        if is_llm_unavailable(final) or (isinstance(final, str) and "LLM unavailable" in final):
            if isinstance(result, dict):
                if result.get('review') and not (isinstance(result.get('review'), str) and "LLM unavailable" in result.get('review')):
                    final_text = str(result.get('review'))
                elif result.get('result') is not None:
                    final_text = str(result.get('result'))
                elif result.get('final') is not None:
                    final_text = str(result.get('final'))
                elif result.get('analysis') is not None:
                    score = result.get('match_percent')
                    header = f"Match (keywords): {score}%\n\n" if score is not None else ""
                    final_text = header + str(result.get('analysis'))
                elif result.get('answer') is not None:
                    final_text = str(result.get('answer'))
                elif result.get('code') is not None and not (isinstance(result.get('code'), str) and "LLM unavailable" in result.get('code')):
                    final_text = f"Generated code:\n{result.get('code')}"
                elif result.get('code') is not None:
                    final_text = "Generated code fallback: code generation failed because the LLM is unavailable."
                elif result.get('algorithm') is not None and not (isinstance(result.get('algorithm'), str) and "LLM unavailable" in result.get('algorithm')):
                    final_text = f"Algorithm plan:\n{result.get('algorithm')}"
                elif result.get('algorithm') is not None:
                    final_text = "Algorithm plan fallback: algorithm generation failed because the LLM is unavailable."
                else:
                    final_text = str(result)
            else:
                final_text = str(result)
        else:
            final_text = final

        return {
            "route": route,
            "tot_plan": plan,
            "raw_result": result,
            "final": final_text
        }