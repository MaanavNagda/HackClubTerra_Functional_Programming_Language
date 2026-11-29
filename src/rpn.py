from .ast_nodes import Number, Var, BinOp, Bool
from .evaluator import apply_op

#converts pure arithmetic ASTs into postfix instructions, as evaluating them with a stack is cheaper than ordinary CEK descent
def to_postfix(node):
    if isinstance(node, Number) or isinstance(node, Bool):
        return [("push", node.value)]  #literals become push instructions carrying their values
    if isinstance(node, Var):
        return [("load", node.name)] #variables become load instructions, with lookup delayed until evaluation
    if isinstance(node, BinOp):
        return to_postfix(node.left) + to_postfix(node.right) + [("op", node.op)]  #left and right are emitted before their operator, which is exactly postfix order
    else:
        raise Exception (f"rpn only handles arithmetic and comparisons")


#runs a postfix instruction list using a small stack machine and returns the final value plus the instruction count
def eval_rpn(node,env):
    program = to_postfix(node)
    stack = []  #the stack holds intermediate values while the operators are applied
    steps = 0  #steps counts executed postfix instructions, so the optimisation can be compared with ordinary CEK stepping
    for ins in program:
        if ins[0] == "push":
            stack.append(ins[1])
        if ins[0] == "load":
            if ins[1] not in env:               
                raise Exception(f"undefined variable")
            stack.append(env[ins[1]])
        #operators pop right before left because the right operand is pushed onto the stack last
        if ins[0] == "op":
            right = stack.pop()
            left = stack.pop()
            stack.append(apply_op(ins[1], left,right))
        steps += 1
    #a valid postfix expression finishes with exactly one value left on the stack
    if len(stack) != 1:
        raise Exception(f"postfix stack malformed")
    return (stack[0], steps) #returns both the computed value and how many postfix instructions were executed


def is_arith(node):
    #True only when the whole subtree is pure arithmetic/comparison
    #Only valid for number, bool, var, or binop
    #anything else follows the regular CEK decscent
    if isinstance(node, Number) or isinstance(node, Bool) or isinstance(node, Var):
        return True
    if isinstance(node, BinOp):
        return is_arith(node.left) and is_arith(node.right)
    return False
