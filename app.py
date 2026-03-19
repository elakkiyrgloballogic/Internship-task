from flask import Flask, render_template, request, jsonify
import ast
import operator as op
import logging

app = Flask(__name__)

calc_logger = logging.getLogger("calculator")
calc_logger.setLevel(logging.ERROR)
_file_handler = logging.FileHandler("error.log")
_file_handler.setFormatter(logging.Formatter(
    "%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
))
calc_logger.addHandler(_file_handler)

history_list = [] 

_BIN_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
}

_UNARY_OPS = {
    ast.UAdd: lambda x: x,
    ast.USub: op.neg,
}

def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)

    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        op_type = type(node.op)
        if op_type in _BIN_OPS:
            return _BIN_OPS[op_type](left, right)
        raise ValueError("Unsupported binary operator")

    if isinstance(node, ast.UnaryOp):
        operand = _eval_node(node.operand)
        op_type = type(node.op)
        if op_type in _UNARY_OPS:
            return _UNARY_OPS[op_type](operand)
        raise ValueError("Unsupported unary operator")

    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Unsupported constant type") 

    raise ValueError("Unsupported expression")

def safe_eval(expr: str):
    parsed = ast.parse(expr, mode="eval")
    return _eval_node(parsed)

@app.route("/")
def home():
    return render_template("calc.html")

@app.route("/calculate", methods=["POST"])
def calculate():
    data = request.get_json()
    expression = data["expression"]

    try:
        value = safe_eval(expression)
        result = str(value)
    except ZeroDivisionError:
        result = "Error: Division by zero"
        calc_logger.error("Expression: %s | Error: Division by zero", expression)
    except SyntaxError:
        result = "Error: Invalid syntax"
        calc_logger.error("Expression: %s | Error: Invalid syntax", expression)
    except ValueError as e:
        result = f"Error: {e}"
        calc_logger.error("Expression: %s | ValueError: %s", expression, e)
    except Exception as e:
        result = "Error: Invalid expression"
        calc_logger.error("Expression: %s | %s: %s", expression, type(e).__name__, e)

    history_list.append({"expression": expression, "result": result})

    return jsonify({"result": result})


@app.route("/history")
def history():
    return jsonify({"history": list(reversed(history_list[-20:]))})

if __name__ == "__main__":
    app.run(debug=True, port=5001)
