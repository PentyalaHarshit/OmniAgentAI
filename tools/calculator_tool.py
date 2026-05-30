import ast, operator as op, re

class CalculatorTool:
    OPS={ast.Add:op.add, ast.Sub:op.sub, ast.Mult:op.mul, ast.Div:op.truediv, ast.Pow:op.pow, ast.USub:op.neg, ast.Mod:op.mod}
    def _eval(self,node):
        if isinstance(node,ast.Constant): return node.value
        if isinstance(node,ast.BinOp): return self.OPS[type(node.op)](self._eval(node.left), self._eval(node.right))
        if isinstance(node,ast.UnaryOp): return self.OPS[type(node.op)](self._eval(node.operand))
        raise ValueError("Unsupported expression")
    def run(self,query:str):
        expr=query.lower().replace('calculate','')
        expr=re.sub(r'[^0-9+\-*/().% ]','',expr).strip()
        try: return {"answer": self._eval(ast.parse(expr,mode='eval').body)}
        except Exception as e: return {"error": str(e), "expression": expr}
