from tools.calculator_tool import CalculatorTool

def test_calculator():
    assert CalculatorTool().run('calculate 2+3')['answer']==5
