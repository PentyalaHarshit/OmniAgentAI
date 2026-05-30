from agents.router_agent import RouterAgent
from rag.rag_engine import RAGEngine

def test_router_calc():
    assert RouterAgent().route('calculate 2+2') in ['calculator','general']


def test_router_search_categories():
    router = RouterAgent()
    assert router.route('What is the latest weather forecast?') == 'search'
    assert router.route('Latest sports scores') == 'search'
    assert router.route('Current events update') == 'search'
    assert router.route('Politics news today') == 'search'
    assert router.route('Stock market update') == 'search'
    assert router.route('Best flight deals') == 'search'


def test_router_rag_question_keywords():
    router = RouterAgent()
    assert router.route('Answer questions about the uploaded PDF') == 'rag'
    assert router.route('Ask questions from the document') == 'rag'
    assert router.route('Search the PDF contents') == 'rag'


def test_rag_add_document():
    engine = RAGEngine()
    initial_count = len(engine.docs)
    engine.add_document('test.txt', 'sample text content')
    assert len(engine.docs) == initial_count + 1
    assert any(name == 'test.txt' for name, _ in engine.docs)
