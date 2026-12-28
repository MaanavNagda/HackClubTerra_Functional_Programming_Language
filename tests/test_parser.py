#163/163 tests successfuly
#Full test suite reran on 15.11.26 @10.43, 98 passed successfully, 4 (test_let_sequence, test_line_commit, test_comment_only_line, test_token_positions) failed, tests need updating because of the newline fix.
#Full test suite reran on 15.11.26 @11.02, all passed successfully

from src.lexer import Lexer
from src.parser import Parser
from src.evaluator import run_program
from src.tokens import TokenType
from src.ast_nodes import If, Let, Bool, FnDef, Call, Var, BinOp, Number, Lambda, Str, List, Checkpoint, Rewind, Spec, ADTConstructor, ConstructorPattern, PatternVar, PatternWildcard, Match, Tuple, TuplePattern
import pytest
#Helper function
def run(source):
    return run_program(Parser(Lexer(source).tokenize()).parse_program(), {})
                 



   

#Tests on the Parser

#Following tests run on 23.10.26
#All passed successfully on 23.10.26 @20.10pm
def test_precedence_tree():
    ast = Parser(Lexer("1 + 2 * 3").tokenize()).parse_program()
    root = ast[0]
    assert root.op == "+"
    assert root.left.value == 1
    assert root.right.op == "*"
    assert root.right.left.value == 2
    assert root.right.right.value == 3


##Parser tests on conditions and  double character operators
#Following tests run on 26.10.26 
#All passed successfull on 26.10.26 @01.29am
def test_if_node_shape():
    ast = Parser(Lexer("if 14 > 13 then 11 else 12").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, If)
    assert root.cond.op == ">"
    assert root.then.value == 11
    assert root.else_branch.value == 12

def test_elseif_is_nested_if():
    ast = Parser(Lexer("if a then 13 elseif b then 14 else 11").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, If)
    assert isinstance(root.else_branch, If)
    assert root.else_branch.then.value == 14
    assert root.else_branch.else_branch.value == 11

def test_comparison_binds_looser_than_addition():
    ast = Parser(Lexer("1 + 2 == 3").tokenize()).parse_program()
    root = ast[0]
    assert root.op == "=="
    assert root.left.op == "+"

def test_if_without_else_is_none():
    ast = Parser(Lexer("if a then 13").tokenize()).parse_program()
    assert ast[0].else_branch is None

def test_if_inside_expression():
    ast = Parser(Lexer("let y = if x > 14 then 13 else 11 \ny").tokenize()).parse_program()
    assert isinstance(ast[0], Let)
    assert isinstance(ast[0].value, If)

##Parser tests on Boolean
#Following tests run on 26.10.26
#All passed successfully on 26.10.26 @20.10am
def test_bool_nodes():
    ast = Parser(Lexer("true").tokenize()).parse_program()
    assert isinstance(ast[0], Bool) and ast[0].value is True

#Parser tests on functions
#Following tests run on 1.11.26
#All passed succesfully on 1.11.26 @ 15.59pm
def test_fndef_shape():
    ast = Parser(Lexer("fn add14(x){x+14}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, FnDef)
    assert root.name == "add14"
    assert root.param == "x"
    assert root.body[0].op == "+"

def test_fndef_multistatement():
    ast = Parser(Lexer("fn f(x){let y = x + 13\ny}").tokenize()).parse_program()
    root = ast[0]
    assert len(root.body) == 2
    assert isinstance(root.body[0], Let)
    assert isinstance(root.body[1], Var)

def test_call_node():
    ast = Parser(Lexer("add14 -> 13").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Call)
    assert root.func.name == "add14"
    assert root.arg.value == 13

def test_call_lef_assoc():
    ast = Parser(Lexer("f -> 13 -> 14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Call)
    assert isinstance(root.func, Call)

def test_call_arg_expr():
    ast = Parser(Lexer("add -> 13 + 14").tokenize()).parse_program()
    root = ast[0]
    assert root.arg.op == "+"

#Parser tests on lambda function feature
#Following tests ran on 1.11.26
#All passed sauccessfully on 1.11.26 @17.27pm
def test_statement_level_lambda():
    ast = Parser(Lexer("fn(x){x+1}").tokenize()).parse_program()
    root = ast[0]
    assert root.param == "x"
    assert isinstance(root.body[0], BinOp)
    assert root.body[0].op == "+"

def test_named_def():
    ast = Parser(Lexer("fn f(x){x}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, FnDef)
    assert not isinstance(root, Lambda)

def test_lambda_RHS():
    ast = Parser(Lexer("let f = fn(x){x}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Let)
    assert isinstance(ast[0].value, Lambda)

def test_lambda_call_arg():
    ast = Parser(Lexer("apply -> fn(x){x}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Call)
    assert isinstance(root.arg, Lambda)

def test_immediate_call():
    ast = Parser(Lexer("fn(x){x} -> 14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Call)
    assert isinstance(root.func, Lambda)

def test_nested_in_body():
    ast = Parser(Lexer("fn outer(x){fn(y){y}}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(ast[0].body[0], Lambda)


#Parser tests on pipeline feature
#Following tests ran on 1.11.26
#All passed successfully on 1.11.26 @20.06pm
def test_pipeline_shape():
    ast = Parser(Lexer("x|> f").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Call)
    assert isinstance(root.func, Var)
    assert root.arg.name == "x"
    assert root.func.name == "f"
    assert isinstance(root.arg, Var)

def test_pipeline_left_assoc():
    ast = Parser(Lexer("x|>f|>g").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root.arg, Call)
    assert root.func.name == "g"

def test_rhs_call():
    ast = Parser(Lexer("x |> f ->14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root.func, Call)
    assert root.arg.name == "x"

#Parser tests on unary minus
#Following tests ran on 7.11.26
#All passed successfully on 7.11.26 @18.41
def test_unary_minus_node():
    ast = Parser(Lexer("-14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "-"
    assert isinstance(root.left, Number)
    assert root.left.value == 0
    assert isinstance(root.right, Number)
    assert root.right.value == 14

def test_minus_on_var():
    ast = Parser(Lexer("-x").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root.right, Var)
    assert root.right.name == "x"

def minus_inside_multiplication():
    ast = Parser(Lexer("14 * -1").tokenize()).parse_program()
    root = ast[0]
    assert root.op == "+"
    assert isinstance(root.right, BinOp)
    assert root.right.op == "-"

def binary_minus():
    ast = Parser(Lexer("13 -  -14").tokenize()).parse_program()
    root = ast[0]
    assert root.op == "-"
    assert root.left.value == 13
    assert isinstance(root.right, BinOp)

def double_negation():
    ast = Parser(Lexer("--14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert isinstance(root.right, BinOp)

#Parser tests on strings
#Following tests run on 15.11.26 
#All passed successfully on 15.11.26 @20.14
def test_string_node():
    ast = Parser(Lexer("\"eleven\"").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Str)
    assert root.value == "eleven"


#Parser tests on lists
#Following tests run on 15.11.26
#All passed successfully on 15.11.26 @23.37
def test_list_node():
    ast = Parser(Lexer("[11,14]").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, List)
    assert [e.value for e in root.elements] == [11,14]

def test_list_empty_node():
    ast = Parser(Lexer("[]").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, List)
    assert root.elements == []

def test_list_heterogeneous():
    ast = Parser(Lexer("[13, \"fourteen\", true]").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, List)
    assert [e.value for e in root.elements] == [13, "fourteen", True]

def test_list_missing_comma():
    with pytest.raises(Exception):
        Parser(Lexer("[11 14]").tokenize()).parse_program()

def test_list_trailing_comma(): #At the moment this is treated as an error, later will be tolerated
    with pytest.raises(Exception):
        Parser(Lexer("[13,]").tokenize()).parse_program()


#Parser Tests on append
#Following tests run on 16.11.26
#All passed successfully on 16.11.26 @01.58
def test_append_node():
    ast = Parser(Lexer("[13] ++ [14]").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert isinstance(root.left, List)
    assert isinstance(root.right, List)
    assert root.op == "++"

def test_append_precendence_node():
    ast = Parser(Lexer("[11] ++ 12 + 13").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "++"
    assert isinstance(root.right, BinOp)

def test_append_left_assoc():
    ast = Parser(Lexer("11 ++ 13 ++ 14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert isinstance(root.left, BinOp)


#Parser tests on checkpoints and rewind
#Following tests run on 21.11.26
#All passed successfully on 21.11.26 @00.05
def test_checkpoint_rewind():
    ast = Parser(Lexer("checkpoint\nrewind").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Checkpoint)
    assert isinstance(ast[1], Rewind)

def test_checkpoint_function():
    ast = Parser(Lexer("fn f(x){checkpoint\nrewind\nx}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, FnDef)
    assert isinstance(root.body[1], Rewind)
    assert isinstance(root.body[0], Checkpoint)

def test_checkpoint_let():
    ast = Parser(Lexer("let x =5\ncheckpoint\nlet y = 2\nrewind\nx ").tokenize()).parse_program()
    root = ast[0]
    assert len(ast) == 5
    assert isinstance(ast[1], Checkpoint)
    assert isinstance(ast[3], Rewind)
    

#Parser tests on effect vocabulary
#Following tests run on 22.11.26
#All passed successfully on 22.11.26 @15.57
def test_effect_call_parses():
    ast = Parser(Lexer("page! -> \"team\"").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Call)
    assert root.func.name == "page!"

#Parser tests on dot
#Following tests run on 22.11.26
#All passed successfully on 22.11.26 @21.22
def test_dot_parses():
    ast = Parser(Lexer("x.print").tokenize()).parse_program()
    root= ast[0]
    assert isinstance(root.arg, Call)
    assert root.func.name == "print"
    assert root.arg.func.name == "<dot>"


#Parser tests on map & filter
#Following tests run on 23.11.26
#All passed successfully on 23.11.26 @00.57
def test_map_parses():
    ast = Parser(Lexer("let f = fn(x){x} \n f.map ->[13, 14]").tokenize()).parse_program()
    root= ast[1]
    assert isinstance(root, Call)
    assert root.func.func.name == "<map>"

def test_filter_parses():
    ast = Parser(Lexer("let f = fn(x){x}\n f.filter -> [14,13]").tokenize()).parse_program()
    root= ast[1]
    assert isinstance(root, Call)
    assert root.func.func.name == "<filter>"

def test_map_reserved_parse():
    with pytest.raises(Exception):
        Parser(Lexer("let map = 13").tokenize()).parse_program()

def test_filter_reserved_parse():
    with pytest.raises(Exception):
        Parser(Lexer("let filter = 14").tokenize()).parse_program()



#Parser tests on speculation
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @13.03
def test_parser_spec_branches():
    ast = Parser(Lexer("spec{first{14},second{13}}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Spec)
    assert len(root.branches) == 2
    assert root.branches[0][0] == "first"
    assert root.branches[0][1][0].value == 14
    assert root.branches[1][0] == "second"
    assert root.branches[1][1][0].value == 13

def test_parser_multiline_spec_branches():
    ast = Parser(Lexer("spec {\nfirst{\n14\n},\nsecond{\n13\n}\n}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Spec)
    assert len(root.branches) == 2
    assert root.branches[0][0] == "first"
    assert root.branches[0][1][0].value ==14
    assert root.branches[1][0] == "second"
    assert root.branches[1][1][0].value == 13

def test_parser_empty_spec_rejected():
    with pytest.raises(Exception):
        Parser(Lexer("spec{}").tokenize()).parse_program()

def test_parser_let_report_marks_spec_binding():
    ast = Parser(Lexer("let x.report = spec{first{14}}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Let)
    assert root.name == "x.report"
    assert isinstance(root.value, Spec)
    assert root.value.branches[0][1][0].value == 14

def test_parser_report_rejects_non_spec():
    with pytest.raises(Exception):
        Parser(Lexer("let x.report = 14").tokenize()).parse_program()

def test_parser_report_dot_application_rejected():
    with pytest.raises(Exception):
        Parser(Lexer("print.report").tokenize()).parse_program()


#Parser tests on simple maths builtins
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @20.03
def test_simple_maths_builtin_abs_is_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let abs = 14").tokenize()).parse_program()

def test_simple_maths_builtin_sqrt_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let sqrt = 13").tokenize()).parse_program()

def test_simple_maths_builtin_floor_is_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let floor = 11").tokenize()).parse_program()

def test_simple_maths_builtin_ceiling_is_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let ceil = 14").tokenize()).parse_program()

def test_simple_maths_builtin_min_is_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let min = 13").tokenize()).parse_program()

def test_simple_maths_builtin_max_is_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let max = 11").tokenize()).parse_program()

def test_simple_maths_builtin_mod_is_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let mod = 14").tokenize()).parse_program()



#Parser tests on **,//,% operators
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @21.39
def test_power_binds_tighter_than_multiplication():
    ast = Parser(Lexer("13 * 14 ** 11").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "*"
    assert isinstance(root.left, Number)
    assert root.left.value == 13
    assert isinstance(root.right, BinOp)
    assert root.right.op == "**"
    assert root.right.left.value == 14
    assert root.right.right.value ==11 

def test_power_right_associative():
    ast = Parser(Lexer("11 ** 13 ** 14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "**"
    assert root.left.value == 11
    assert isinstance(root.right, BinOp)
    assert root.right.op == "**"
    assert root.right.left.value == 13
    assert root.right.right.value == 14

def test_power_unary_minus_power_precedence():
    ast = Parser(Lexer("-13 ** 14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "-"
    assert root.left.value == 0
    assert isinstance(root.right, BinOp)
    assert root.right.op == "**"
    assert root.right.left.value == 13
    assert root.right.right.value == 14

def test_brackets_negative_base_power():
    ast = Parser(Lexer("(-13)**14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "**"
    assert isinstance(root.left, BinOp)
    assert root.left.op == "-"
    assert root.left.left.value == 0
    assert root.left.right.value == 13
    assert root.right.value == 14

def test_negative_power_exponent():
    ast = Parser(Lexer("13 ** -14").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "**"
    assert root.left.value ==13
    assert isinstance(root.right, BinOp)
    assert root.right.op == "-"
    assert root.right.left.value == 0
    assert root.right.right.value == 14

def test_fractional_power_exponent():
    ast = Parser(Lexer("13 ** 14.11").tokenize()).parse_program()  
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "**"
    assert root.left.value == 13
    assert isinstance(root.right, Number)
    assert root.right.value == 14.11

def test_floor_div_remainder_multiplicative_precedence():
    ast = Parser(Lexer("13 + 14 // 11 % 12").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)
    assert root.op == "+"
    assert root.left.value == 13
    assert isinstance(root.right, BinOp)
    assert root.right.op == "%"
    assert root.right.right.value == 12
    assert isinstance(root.right.left, BinOp)
    assert root.right.left.op == "//"
    assert root.right.left.left.value == 14
    assert root.right.left.right.value ==11


#Parser tests on simple string builtins
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @23.29
def test_upper_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let upper = 14").tokenize()).parse_program()

def test_lower_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let lower = 13").tokenize()).parse_program()

def test_trim_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let trim = 11").tokenize()).parse_program()

def test_split_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let split = 12").tokenize()).parse_program()

def test_join_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let join = 16").tokenize()).parse_program()



#Parser tests on simple list builtins
#Following tests run on 30.11.26
#All passed successfully on 30.11.26 @01.28
def test_len_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let len = 14").tokenize()).parse_program()

def test_is_empty_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let is_empty =13").tokenize()).parse_program()

def test_head_builtin_reserevd():
    with pytest.raises(Exception):
        Parser(Lexer("let head =11").tokenize()).parse_program()

def test_tail_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let tail = 16").tokenize()).parse_program()

def test_last_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let last = 12").tokenize()).parse_program()

def test_init_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let init = 14").tokenize()).parse_program()

def test_reverse_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let reverse = 13").tokenize()).parse_program()

def test_sum_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let sum = 11").tokenize()).parse_program()

def test_get_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let get = 12").tokenize()).parse_program()

def test_set_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let set = 16").tokenize()).parse_program()


#Parser tests on effects implementation
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @19.57
def test_path_constructor_parses():
    ast = Parser(Lexer("@path -> \"out.txt\"").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Call)
    assert root.func.name == "<path>"
    assert isinstance(root.arg, Str)
    assert root.arg.value == "out.txt"

def test_path_absolute_constructor_parses():
    ast = Parser(Lexer("@path.absolute -> \"/tmp/out.txt\"").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Call)
    assert isinstance(root.func, Call)
    assert root.func.func.name == "<absolute>"
    assert isinstance(root.func.arg, Call)
    assert root.func.arg.func.name == "<dot>"
    assert root.func.arg.arg.name == "<path>"
    assert root.arg.value == "/tmp/out.txt"

def test_at_rejects_unknown_constructor():
    with pytest.raises(Exception):
        Parser(Lexer("@bogus -> \"out.txt\"").tokenize()).parse_program()

def test_close_effect_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let close! = 13").tokenize()).parse_program()

def test_write_effect_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let write! = 14").tokenize()).parse_program()

def test_absolute_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let absolute = 11").tokenize()).parse_program()



#Parser tests on words builtin
#Following tests run on 14.12.26
#All passed successfully on 14.12.26 @00.56
def test_words_builtin_reserved():
    with pytest.raises(Exception):
        Parser(Lexer("let words = 14").tokenize()).parse_program()



#Parser tests on ADT and matching
#Following tests run on 19.12.26
#All passed successfully on 19.12.26 @21.57
def test_zero_field_adt_constructor_node():
    ast = Parser(Lexer("#Unknown").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, ADTConstructor)
    assert root.tag == "Unknown"
    assert root.fields == []

def test_positional_adt_constructor_node():
    ast = Parser(Lexer("#Success(14 + 13, \"closed\")").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, ADTConstructor)
    assert root.tag == "Success"
    assert len(root.fields) == 2
    assert isinstance(root.fields[0], BinOp)
    assert root.fields[0].op == "+"
    assert isinstance(root.fields[1], Str)
    assert root.fields[1].value == "closed"

def test_nested_adt_constructor_fields():
    ast = Parser(Lexer("#Outer(#Inner(14), [13])").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, ADTConstructor)
    assert root.tag == "Outer"
    assert isinstance(root.fields[0], ADTConstructor)
    assert root.fields[0].tag == "Inner"
    assert isinstance(root.fields[1], List)
    assert root.fields[1].elements[0].value == 13

def test_empty_constructor_parentheses_rejected():
    with pytest.raises(Exception, match = f"without parentheses"):
        Parser(Lexer("#Unknown()").tokenize()).parse_program()


def test_constructor_missing_comma_rejected():
    with pytest.raises(Exception):
        Parser(Lexer("#Success(14 13)").tokenize()).parse_program()

def test_match_node_shape():
    ast = Parser(Lexer("match outcome{#Success(message, _){message}, other{14}, _{13}}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Match)
    assert isinstance(root.value, Var)
    assert root.value.name == "outcome"
    assert len(root.arms) == 3
    assert isinstance(root.arms[0].pattern, ConstructorPattern)
    assert root.arms[0].pattern.tag == "Success"
    assert isinstance(root.arms[0].pattern.fields[0], PatternVar)
    assert root.arms[0].pattern.fields[0].name == "message"
    assert isinstance(root.arms[0].pattern.fields[1], PatternWildcard)
    assert isinstance(root.arms[1].pattern, PatternVar)
    assert root.arms[1].pattern.name == "other"
    assert isinstance(root.arms[2].pattern, PatternWildcard)

def test_zero_field_constrcutor_pattern_shape():
    ast = Parser(Lexer("match outcome{#Unknown{14}, _{13}}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Match)
    assert isinstance(root.arms[0].pattern, ConstructorPattern)
    assert root.arms[0].pattern.tag == "Unknown"
    assert root.arms[0].pattern.fields == []

def test_duplicate_constructor_pattern_parentheses_rejected():
    with pytest.raises(Exception, match = "duplicate pattern binding"):
        Parser(Lexer("match outcome{#Success(message, message){14}, _{13}}").tokenize()).parse_program()
        
def test_empty_constructor_pattern():
    with pytest.raises(Exception, match = "without parentheses"):
        Parser(Lexer("match outcome{#Success(){13}, _{14}}").tokenize()).parse_program()

#Following test run on 19.12.26
#All tests failed on 19.12.26 @21.57
#Typo in parser.py leading to mismatched error messages (fixed)
#Following tests rerun on 19.12.26
#All passed successfully on 22.04
def test_empty_match_rejected():
    with pytest.raises(Exception, match = "match requires at least one arm"):
        Parser(Lexer("match outcome{}").tokenize()).parse_program()


#Parser tests on additional ADT tuples
#Following tests run on 21.12.26
#All passed successfully on 21.12.26 @01.36
def test_empty_tuple_node():
    ast = Parser(Lexer("()").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Tuple)

def test_singleton_tuple_node():
    ast = Parser(Lexer("(14, )").tokenize()).parse_program()
    root = ast[0]
    assert root.fields[0].value == (14)

def test_multi_tuple_node():
    ast = Parser(Lexer("(14+ 13, \"closed\")").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Tuple)
    assert isinstance(root.fields[0], BinOp)
    assert root.fields[1].value == "closed"

def test_tuple_trailing_comma():
    ast = Parser(Lexer("(14,13,)").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, Tuple)
    assert root.fields[0].value == 14
    assert root.fields[1].value == 13

def test_parentheses_without_comma_remain_grouping():
    ast = Parser(Lexer("(14 + 13)").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root, BinOp)

def test_tuple_pattern_node_shape():
    ast = Parser(Lexer("match pair{(x, _){x}, _{13}}").tokenize()).parse_program()
    root = ast[0]
    assert isinstance(root.arms[0].pattern, TuplePattern)

def test_empty_and_singletone_tuple_patterns():
    ast = Parser(Lexer("match pair{(){14}, (x,){x}, _{13}}").tokenize()).parse_program()
    root = ast[0]
    assert len(root.arms[0].pattern.fields) == 0
    assert len(root.arms[1].pattern.fields) == 1

def test_singleton_tuple_pattern_requries_comma():
    with pytest.raises(Exception, match = "trailing comma"):
        Parser(Lexer("match pair{(x){x}, _{13}}").tokenize()).parse_program()

def test_duplicate_tuple_pattern_binding_rejected():
    with pytest.raises(Exception, match = "duplicate pattern binding"):
        Parser(Lexer("match pair{(x,x){x}, _{13}}").tokenize()).parse_program()



#Parser tests on advanced string builtins
#Following tests run on 23.12.26
#All passed successfully on 23.12.26 @21.56
def test_advanced_string_builtin_starts_with_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let starts_with = 14").tokenize()).parse_program()

def test_advanced_string_builtin_ends_with_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let ends_with = 13").tokenize()).parse_program()

def test_advanced_string_builtin_contains_str_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let contains_str = 11").tokenize()).parse_program()

def test_advanced_string_builtin_replace_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let replace = 12").tokenize()).parse_program()

def test_advanced_string_builtins_chars_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let chars = 16").tokenize()).parse_program()

def test_advanced_string_builtins_chunks_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let chunks = 8").tokenize()).parse_program()

def test_advanced_string_builtins_repeat_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let repeat = 14").tokenize()).parse_program()

def test_advanced_string_builtins_slice_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let slice = 13").tokenize()).parse_program()

def test_advanced_string_builtins_index_of_str_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let index_of_str = 11").tokenize()).parse_program()

def test_advanced_string_builtins_capitalise_reservedD():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let capitalise = 12").tokenize()).parse_program()

def test_advanced_string_builtins_title_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let title = 16").tokenize()).parse_program()

def test_advanced_string_builtins_is_alpha_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let is_alpha = 8").tokenize()).parse_program()

def test_advanced_string_builtins_is_digit_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let is_digit = 14").tokenize()).parse_program()

def test_advanced_string_builtins_is_space_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let is_space = 13").tokenize()).parse_program()

def test_advanecd_string_builtins_ord_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let ord = 11").tokenize()).parse_program()

def test_advanced_string_builtins_chr_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let chr = 12").tokenize()).parse_program()



#Parser tests on advanced maths builtins
#Following tests run on 27.12.26
#All passed successfully on 27.12.26 @20.08
def test_advanced_maths_builtins_round_is_resreved():
    with pytest.raises(Exception, match="already bound"):
        Parser(Lexer("let round =14").tokenize()).parse_program()

def test_advanced_maths_builtins_trunc_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let trunc = 13").tokenize()).parse_program()

def test_advanced_maths_builtins_sign_is_resreved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let sign = 11").tokenize()).parse_program()

def test_advanced_maths_builtins_exp_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let exp = 12").tokenize()).parse_program()

def test_advanced_maths_builtins_log_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let log = 16").tokenize()).parse_program()

def test_advanced_maths_builtins_log2_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let log2 = 8").tokenize()).parse_program()

def test_advaned_maths_builtins_log10_is_resrved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let log10 = 14").tokenize()).parse_program()

def test_advanced_maths_builtins_ln_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let ln = 13").tokenize()).parse_program()

def test_advanced_maths_builtins_sin_is_resreved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let sin = 11").tokenize()).parse_program()

def test_advanced_maths_builtins_cos_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let cos = 12").tokenize()).parse_program()

def test_advanced_maths_builtins_tan_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let tan = 16").tokenize()).parse_program()

def test_advanced_maths_builtins_sec_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let sec = 8").tokenize()).parse_program()

def test_advanced_maths_builtins_csc_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let csc = 14").tokenize()).parse_program()

def test_advanced_maths_builtins_cot_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let cot = 13").tokenize()).parse_program()

def test_advanced_maths_builtins_asin_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let asin = 11").tokenize()).parse_program()

def test_advanced_maths_builtins_acos_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let acos = 12").tokenize()).parse_program()

def test_advanced_maths_builtins_atan_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let atan = 16").tokenize()).parse_program()

def test_advanced_maths_builtins_asec_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let asec = 8").tokenize()).parse_program()

def test_advanced_maths_builtins_acsc_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let acsc = 14").tokenize()).parse_program()

def test_Advancde_maths_buitlins_acot_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let acot = 13").tokenize()).parse_program()

def test_advanced_Maths_builtins_sinh_is_resreved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let sinh = 11").tokenize()).parse_program()

def test_Advaacned_maths_builtins_cosh_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let cosh = 12").tokenize()).parse_program()

def test_advanced_maths_builtins_tanh_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let tanh = 16").tokenize()).parse_program()

def test_advanced_maths_builtins_gcd_is_resevred():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let gcd = 8").tokenize()).parse_program()

def test_advanced_maths_builtins_lcm_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let lcm = 14").tokenize()).parse_program()

def test_advanced_maths_builtins_clamp_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let clamp = 13").tokenize()).parse_program()

def test_advanced_maths_builtins_factorial_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let factorial  = 11").tokenize()).parse_program()

def test_advacned_maths_builtins_is_nan_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let is_nan = 12").tokenize()).parse_program()

def test_advanced_maths_builtins_is_inf_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let is_inf = 16").tokenize()).parse_program()


#Parser tests on advanced list builtins
#Following tests run on 28.12.26 
#All passed successfully on 28.12.26 @01.20
def test_advanced_list_builtins_take_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let take = 14").tokenize()).parse_program()

def test_advanced_list_builtins_drop_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let drop = 13").tokenize()).parse_program()

def test_advanced_list_builtins_insert_is_reserevd():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let insert = 11").tokenize()).parse_program()

def test_advanced_list_builtins_remove_at_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let remove_at = 12").tokenize()).parse_program()

def test_advanced_list_builtins_contains_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let contains = 16").tokenize()).parse_program()

def test_advanced_lsit_builtins_index_of_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let index_of = 8").tokenize()).parse_program()

def test_advanced_list_builtins_sort_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let sort = 14").tokenize()).parse_program()

def test_advanced_list_builtins_range_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let range = 13").tokenize()).parse_program()

def test_advacned_list_builtings_concat_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let concat = 11").tokenize()).parse_program()

def test_advacned_list_builtins_zip_is_resrevd():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let zip = 12").tokenize()).parse_program()

def test_advacned_list_builtins_any_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let any = 16").tokenize()).parse_program()

def test_advanced_list_buitlins_all_is_resrevd():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let all = 8").tokenize()).parse_program()

def test_advanced_list_buitlins_find_is_resreved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let find = 14").tokenize()).parse_program()

def test_advanced_list_builtins_flat_map_is_resreved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let flat_map = 13").tokenize()).parse_program()

def test_advance_list_builtins_partition_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let partition= 11").tokenize()).parse_program()

def test_adavnaced_list_builtins_enumeratre_is_reserved():
    with pytest.raises(Exception, match = "already bound"):
        Parser(Lexer("let enumerate = 12").tokenize()).parse_program()