from datetime import datetime
from llm import ask_llm
import requests
import re
from urllib.parse import quote

class BrowserTool:
    def _last_tennis_grand_slam_info(self):
        now = datetime.utcnow()
        year = now.year
        month = now.month
        if month <= 5:
            return year, "Australian Open"
        if month <= 7:
            return year, "French Open"
        if month <= 9:
            return year, "Wimbledon"
        return year, "US Open"

    def _strip_markdown(self, text: str) -> str:
        text = re.sub(r'!\[[^\]]*\]\([^\)]*\)', '', text)
        text = re.sub(r'\[\]\([^\)]*\)', '', text)
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        text = text.replace('\u2013', '-')
        text = text.replace('\ufffd', '-')
        text = text.replace('�', '-')
        return text

    def _simplify_champion_table(self, text: str) -> str:
        text = self._strip_markdown(text)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        champs = {}
        for line in lines:
            if '| Champion |' in line:
                parts = [p.strip() for p in line.split('|')]
                champs['Champion'] = parts[2] if len(parts) > 2 else ''
            elif '| Runner-up |' in line or '| Runner-up |' in line:
                parts = [p.strip() for p in line.split('|')]
                champs['Runner-up'] = parts[2] if len(parts) > 2 else ''
            elif '| Score |' in line:
                parts = [p.strip() for p in line.split('|')]
                champs['Score'] = parts[2] if len(parts) > 2 else ''
        if champs:
            summary = []
            for key in ['Champion', 'Runner-up', 'Score']:
                if champs.get(key):
                    summary.append(f"{key}: {champs[key]}")
            return ' | '.join(summary)
        return text

    def _duckduckgo_search(self, query: str):
        headers = {"User-Agent": "OmniAgentAI/1.0 (https://example.com)"}
        response = requests.get(
            "https://api.duckduckgo.com/",
            params={
                "q": query,
                "format": "json",
                "no_html": 1,
                "skip_disambig": 1,
                "t": "OmniAgentAI",
            },
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        if data.get("AbstractText"):
            return data["AbstractText"].strip()
        if data.get("Answer"):
            return data["Answer"].strip()

        snippets = []
        for topic in data.get("RelatedTopics", []):
            if isinstance(topic, dict):
                text = topic.get("Text")
                if text:
                    snippets.append(text.strip())
                    if len(snippets) >= 3:
                        break
        if snippets:
            return " | ".join(snippets[:3])
        return None

    def web_search(self, query: str):
        try:
            result = self._duckduckgo_search(query)
            if result:
                return {"query": query, "source": "duckduckgo", "result": result}
        except Exception:
            pass

        try:
            fallback = self._wikipedia_search_extract(query)
            if fallback:
                return {"query": query, "source": "wikipedia", "result": fallback}
        except Exception as ex:
            return {"query": query, "result": f"[Search error: {ex}]"}

        return {"query": query, "result": "No live search result available."}

    def _jina_wikipedia_extract(self, title: str):
        headers = {"User-Agent": "OmniAgentAI/1.0 (https://example.com)"}
        url = f"https://r.jina.ai/http://en.wikipedia.org/wiki/{quote(title, safe='')}"
        res = requests.get(url, headers=headers, timeout=10)
        res.raise_for_status()
        text = res.text
        marker = "Markdown Content:\n"
        if marker in text:
            return self._simplify_champion_table(text.split(marker, 1)[1].strip())
        return self._simplify_champion_table(text.strip())

    def _wikipedia_extract_by_title(self, title: str):
        headers = {"User-Agent": "OmniAgentAI/1.0 (https://example.com)"}
        try:
            e = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "prop": "extracts",
                    "exintro": True,
                    "explaintext": True,
                    "titles": title,
                    "redirects": 1,
                    "format": "json",
                },
                headers=headers,
                timeout=8,
            )
            e.raise_for_status()
            pages = e.json().get('query', {}).get('pages', {})
            for p in pages.values():
                extract = p.get('extract')
                if extract:
                    return extract
        except requests.exceptions.HTTPError as err:
            if err.response is not None and err.response.status_code == 429:
                return self._jina_wikipedia_extract(title)
            raise
        except Exception:
            return self._jina_wikipedia_extract(title)
        return None

    def _last_tennis_grand_slam_extract(self):
        year, tournament = self._last_tennis_grand_slam_info()
        titles = [
            f"{year} {tournament} \u2013 Men's singles",
            f"{year} {tournament} \u2013 Women's singles",
        ]
        results = []
        for title in titles:
            clean_title = title.replace('\u2013', '-').replace('\ufffd', '-').replace('�', '-')
            extract = self._wikipedia_extract_by_title(title)
            if extract:
                results.append(f"{clean_title}: {extract}")
        if results:
            return "\n\n".join(results)
        return None

    def _wikipedia_search_extract(self, query: str):
        headers = {"User-Agent": "OmniAgentAI/1.0 (https://example.com)"}
        s = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "utf8": 1,
                "format": "json",
                "srlimit": 1,
            },
            headers=headers,
            timeout=8,
        )
        s.raise_for_status()
        data = s.json()
        if not data.get('query', {}).get('search'):
            return None
        title = data['query']['search'][0]['title']
        return self._wikipedia_extract_by_title(title)

    def search(self, query: str):
        # First try the LLM (existing behavior)
        ans = ask_llm(f"Give a short helpful answer for: {query}")
        if isinstance(ans, str) and ans.startswith("[LLM unavailable"):
            # Fallback: sports-specific Wikipedia query for tennis Grand Slams
            if "tennis" in query.lower() and "grand slam" in query.lower():
                try:
                    extract = self._last_tennis_grand_slam_extract()
                    if extract:
                        return {"query": query, "source": "wikipedia", "result": extract}
                except Exception as ex:
                    return {"query": query, "result": f"[Browser error: {ex}]"}

            # Generic Wikipedia fallback for other cases
            try:
                extract = self._wikipedia_search_extract(query)
                if extract:
                    return {"query": query, "source": "wikipedia", "result": extract}
                return {"query": query, "result": "No Wikipedia summary found."}
            except Exception as ex:
                return {"query": query, "result": f"[Browser error: {ex}]"}
        else:
            return {"query": query, "result": ans}
