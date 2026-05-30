from rag.rag_engine import RAGEngine

def test_rag():
    assert 'Binary Search' in RAGEngine().search('binary search')
