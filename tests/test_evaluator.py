#397/397 tests successfuly
#Full test suite reran on 15.11.26 @10.43, 98 passed successfully, 4 (test_let_sequence, test_line_commit, test_comment_only_line, test_token_positions) failed, tests need updating because of the newline fix.
#Full test suite reran on 15.11.26 @11.02, all passed successfully

from src.lexer import Lexer
from src.parser import Parser
from src.evaluator import run_program
from src.tokens import TokenType
from src.ast_nodes import If, Let, Bool, FnDef, Call, Var, BinOp, Number, Lambda, Str, List, Checkpoint, Rewind
import pytest
import math as maths
#Helper function
def run(source):
    return run_program(Parser(Lexer(source).tokenize()).parse_program(), {})


                 
#Tests on evalutor

#Following tests run on 23.10.26
#All passed successfully on 23.10.26 @20.10pm
def test_let_binding():
    result, env = run("let x = 5\nx+3")
    assert result == 8 and env["x"] == 5

def test_precedence_value():
    result, env = run("1 + 2 * 3")
    assert result == 7

def test_chained_lets():
    result, env = run("let x = 5\n let y = x * 2\ny-x")
    assert result == 5

def test_undefined_variable():
    with pytest.raises(Exception):
        run("x+1")

def test_division_by_zero():
    with pytest.raises(Exception):
        run("4/0")


##Evaluator tests for conditionals and comparisons
#Following Tests run on 26.10.26
#All passsed successfully on 26.10.26 @01.50am
def test_if_true_branch():
    result, env = run("if 14 > 13 then 11 else 12")
    assert result == 11

def test_if_false_branch():
    result, env = run("if 13 > 14 then 11 else 12")
    assert result == 12

def test_else_if_chain():
    result, env = run("if 13>14 then 11 elseif 16>12 then 8 else 21")
    assert result == 8

def test_if_no_else():
    result, env = run("if 13>14 then 11")
    assert result is None

def test_each_comparison():
    result, env = run("3==3")
    assert result is True
    result, env = run("3!=4")
    assert result is True
    result, env = run("13<14")
    assert result is True
    result, env = run("14>13")
    assert result is True
    result, env = run("14 <=14")
    assert result is True
    result, env = run("13>=13")
    assert result is True


##Evaluator tests on Booleans
#Following tests run on 26.10.26
#All passed succesfully on 26.10.26 @02.10am
def test_bool_evaluates_to_self():
    result, env = run("true")
    assert result is True
    result, env = run("false")
    assert result is False


def test_if_with_bool_literal():
    result, env = run("if true then 13 else 14")
    assert result == 13
    result, env = run("if false then 13 else 14")
    assert result == 14

def test_bool_variable_as_condition():
    result, env = run("let b = 13 == 13\nif b then 11 else 14")
    assert result == 11



#Evaluator tests on functions
#Following tests run on 1.11.26
#All passed succesfully on 1.11.26 @ 15.59
def test_simple_call():
    result, env, = run("fn add13(x){x+13}\nadd13 ->14")
    assert result == 27

def test_body_last_expr():
    result, env = run("fn f(x){let y = x * 13\n y + 14}\n f ->11")
    assert result == 157

def test_closure_capture():
    result, env = run("let a = 13\n fn f(x){x + a}\nf -> 14")
    assert result == 27

def test_param_is_local():
    result, env = run("let y = 13\nfn f(x){let y = x\n y} \nf -> 14\ny")
    assert result == 13

def test_recursion():
    result, env = run("fn fact(n){if n == 0 then 1 else n * (fact -> (n-1))}\nfact->11")
    assert result == 11*10* 9*8*7*6*5*4*3*2*1

def test_call_non_function():
    with pytest.raises(Exception):
        run("14 -> 13")

#Evaluator tests on Lambda function feature
#Following tests ran on 1.11.26
#All successfully passed on 1.11.26 @ 17.27pm
def test_basic_input():
    result, env = run("let f = fn(x){x+13}\nf -> 14")
    assert result == 27

def test_capture():
    result, env = run("let a = 14\n let f = fn(x){x*a}\n f->13")
    assert result == 182

def test_immediate_call():
    result, env = run("fn(x){x*11} -> 13")
    assert result == 143

def test_first_class_arg():
    result, env = run("fn apply(f){f->11}\n apply -> fn(x){x*14}")
    assert result == 154

def test_currying():
    result, env = run("fn adder(x){fn(y){x+y}}\n (adder -> 14) ->11")
    assert result == 25

def test_the_letBound_recursion():
    result, env = run("let fact = fn(n){if n == 0 then 1 else n * (fact -> (n-1))}\n fact -> 13")
    assert result == 13 * 12 * 11 * 10 * 9 * 8 * 7 * 6 * 5 * 4 * 3 * 2 * 1

def test_param_shadows_outlier():
    result, env = run("let x = 13\n let f = fn(x){x+14}\nf->11\nx")
    assert result == 13

def test_multi_statement_body():
    result, env = run("let f = fn(x){let y = x * 11\n y + 13}\n f -> 14")
    assert result == 167


#Evaluator tests on pipeline feature
#Following tests ran on 1.11.26
#All passed successfully on 1.11.26 @20.06pm
def test_pipeline_simple():
    result, env = run("13 |> fn(x){x+14}")
    assert result == 27

def test_pipeline_chain():
    result, env = run("13 |> fn(x){x*14} |> fn(x){x-11}")
    assert result == 171

def test_named_fun():
    result, env = run("fn double(x){x*2}\n 13 |> double")
    assert result == 26

def test_pipe_into_let():
    result, env = run("let out = 13 |> fn(x){x*11}\n out")
    assert result == 143


#Evaluator tests on unary minus
#Tests ran on 7.11.26
#All tests passed successfully on 7.11.26 @ 18.41
def test_negative_number():
    result, env = run("-14")
    assert result == -14

def test_negative_multiplication():
    result, env = run("14 * -1")
    assert result == -14

def test_negative_number_multiplication():
    result, env = run("-13 * 2")
    assert result == -26

def test_both_negative_multiplication():
    result, env = run("-13 * -3")
    assert result == 39

def test_assignment():
    result, env = run("let x = -14\n x")
    assert result == -14

def test_addition():
    result, env = run("13 -- 14")
    assert result == 27

#Test ran on 7.11.26
#Test failed on 7.11.26 @18.41
#Test re-ran on 7.11.26
#Test passed successfully on 7.11.26 @18.44 --> error in test function fixed
def test_function():
    result, env = run("fn id(x){x}\nid -> -14")
    assert result == -14


#Evaluator tests on print function
#Following tests ran on 7.11.26
#All passed successfully on 7.11.26 @13.13
def test_print_value():
    result, env = run("print -> 14")
    assert result == 14

def test_print_pipeline():
    result, env = run_program(Parser(Lexer("13|> print").tokenize()).parse_program(),{})
    assert result == 13

def test_print_let():
    result, env = run_program(Parser(Lexer("let p = print\n p -> 14").tokenize()).parse_program(), {})
    assert result == 14

def test_print_function():
    result, env = run_program(Parser(Lexer("fn apply(f){f->11}\napply->print").tokenize()).parse_program(), {})
    assert result == 11

def test_print_return_value_behaviour_pipeline():
    result, env = run_program(Parser(Lexer("13|> print |> fn(z){z+11}").tokenize()).parse_program(), {})
    assert result == 24

def test_print_return_value_behaviour_precedence():
    result, env = run_program(Parser(Lexer("(print -> 14) + 11").tokenize()).parse_program(), {})
    assert result == 25 #14 outputted, returns 25

def test_print_return_value_behaviour_let():
    result, env = run_program(Parser(Lexer("let x = print ->14\n x * 11").tokenize()).parse_program(), {})
    assert result == 154 #outputs 14, returns 154

def test_print_argument_evaluation_addition():
    result, env = run_program(Parser(Lexer("print -> 14 + 13").tokenize()).parse_program(), {})
    assert result == 27 #both output and returned value is 27

def test_print_argument_evaluation_conditionals():
    result, env = run_program(Parser(Lexer("print -> 14 > 11").tokenize()).parse_program(), {})
    assert result == True

def test_print_argument_evaluation_unary_minus():
    result, env = run_program(Parser(Lexer("print -> -14").tokenize()).parse_program(), {})
    assert result == -14

def test_print_inside_function():
    result, env = run_program(Parser(Lexer("fn f(x){print->x}\n f->14").tokenize()).parse_program(), {})
    assert result == 14

def test_print_inside_conditional_branch():
    result, env = run_program(Parser(Lexer("if 14>11 then print -> 13 else print ->11").tokenize()).parse_program(), {})
    assert result == 13

def test_print_inside_concitional_branch_false():
    result, env = run_program(Parser(Lexer("if 11>14 then print -> 13 else print ->11").tokenize()).parse_program(), {})
    assert result == 11

def test_print_multiple_times(): #test number 100!!
    result, env = run_program(Parser(Lexer("print ->14\n print->11").tokenize()).parse_program(), {})
    assert result == 11 #outputs both, returns just 11

#Following test rerun on 8.11.26
#Test failed on 8.11.26 @ 21.14
#This is because this is no longer a feature, as let print = is no longer valid. This was to test that user binding would win when reserved hadnt been implemented, but now it has been implemented, it is failing as it should
#Therefore, test will simply be commented out, as it has served its purpose, and is no longer valid.
#def test_print_shadowing():
 #   result, env = run_program(Parser(Lexer("let print = fn(x){x * 11}\n print -> 13").tokenize()).parse_program(), {})
  #  assert result == 143 #user binding should win

#Evaluator test on reserving builtin keywords
#Following tests run on 8.11.26
#Tests passed successfully on 8.11.26 @21.16
def test_cannot_redefine_builtin_let():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("let print = 5").tokenize()).parse_program(), {})

def test_cannot_redefine_builtin_function():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("fn print(x){x}").tokenize()).parse_program(), {})

def test_builtin_still_capable():
    result, env = run_program(Parser(Lexer("print ->14").tokenize()).parse_program(), {})
    assert result == 14


 
#Tests on main (general stuff)
#Test failed on 23.10.26 @21.30pm
#Error fixed, test rerun, and test passed successfully on 23.10.26 @21.35pm
def test_nested_parens():
    result, env = run("(1+2) * 3")
    assert result == 9

#Test passed successfully on 23.10.26 @21.30pm
def test_shadowing():
    result, env = run("let x = 4\n let x = x + 1 \nx")
    assert result == 5



#Evaluator tests on strings
#Following tests run on 15.11.26
#All passed successfully on 15.11.26 @20.14
def test_string_eval():
    result, env = run_program(Parser(Lexer("\"fourteen\"").tokenize()).parse_program(), {})
    assert result == "fourteen"

def test_string_string_concat():
    result, env = run_program(Parser(Lexer("\"fourteen\" + \"thirteen\"").tokenize()).parse_program(), {})
    assert result == "fourteenthirteen"

def test_string_number_concat():
    result, env = run_program(Parser(Lexer("\"fourteen\" + 13").tokenize()).parse_program(), {})
    assert result == "fourteen13"

def test_number_string_concat():
    result, env = run_program(Parser(Lexer("14 + \"thirteen\"").tokenize()).parse_program(), {})
    assert result == "14thirteen"

def test_number_number_addition_still_works():
    result, env = run_program(Parser(Lexer("14 + 14").tokenize()).parse_program(), {})
    assert result == 28

def test_number_number_string_concat():
    result, env = run_program(Parser(Lexer("\"14\" + \"13\"").tokenize()).parse_program(), {})
    assert result == "1413"

def test_string_let():
    result, env = run_program(Parser(Lexer("let s= \"fourteen\"\n s + \"thirteen\"").tokenize()).parse_program(), {})
    assert result == "fourteenthirteen"

def test_string_as_call_arg():
    result, env = run_program(Parser(Lexer("fn shout(s){s + \"fourteen\"}\n shout -> \"thirteen\"").tokenize()).parse_program(), {})
    assert result == "thirteenfourteen"


#Evaluator tests on lists
#Following tests run on 15.11.26
#All passed successfully on 15.11.26 @23.37
def test_list_eval():
    result, env = run_program(Parser(Lexer("[13,14]").tokenize()).parse_program(), {})
    assert result == [13,14]

def test_list_heterogenous_eval():
    result, env= run_program(Parser(Lexer("[14, \"thirteen\", true]").tokenize()).parse_program(), {})
    assert result == [14, "thirteen", True]

def test_list_nested_eval():
    result, env = run_program(Parser(Lexer("[[11], [13], [14]]").tokenize()).parse_program(), {})
    assert result == [[11], [13], [14]]

def test_list_computed_elements():
    result, env = run_program(Parser(Lexer("[12 + 16, 13 * 11]").tokenize()).parse_program(), {})
    assert result == [28, 143]

def test_list_env():
    result, env = run_program(Parser(Lexer("let x = 14\n[x,x+13]").tokenize()).parse_program(), {})
    assert result == [14,27]

def test_list_list_concat():
    result, env = run_program(Parser(Lexer("[11] + [14]").tokenize()).parse_program(), {})
    assert result == [11,14]

def test_list_eq_true():
    result, env = run_program(Parser(Lexer("[11, 14] == [11, 14]").tokenize()).parse_program(), {})
    assert result == True

def test_list_eq_false():
    result, env = run_program(Parser(Lexer("[11, 13] == [11, 14]").tokenize()).parse_program(), {})
    assert result == False


#Evaluator tests on appending to lists
#Following tests run on 16.11.26
#All passed successfully on 16.11.26 @01.58
def test_append_lists():
    result, env= run_program(Parser(Lexer("[11,13] ++ [14]").tokenize()).parse_program(), {})
    assert result == [11,13,14]

def test_append_number_right():
    result, env = run_program(Parser(Lexer("[11] ++ 13").tokenize()).parse_program(), {})
    assert result == [11, 13]

def test_apend_number_left():
    result, env = run_program(Parser(Lexer("13 ++ [14]").tokenize()).parse_program(), {})
    assert result == [13,14]

def test_append_numbers():
    result, env= run_program(Parser(Lexer("13++14").tokenize()).parse_program(), {})
    assert result ==[13,14]

def test_append_new_list():
    result, env = run_program(Parser(Lexer("13++[]").tokenize()).parse_program(), {})
    assert result == [13]

def test_append_mixed_list_to_list():
    result, env = run_program(Parser(Lexer("13 ++[11] ++ \"14\" ++ true").tokenize()).parse_program(), {})
    assert result == [13, 11, "14", True]

def test_append_mixed_list():
    result, env= run_program(Parser(Lexer("13++11++\"14\" ++ true").tokenize()).parse_program(), {})
    assert result ==[13, 11, "14", True]

def test_append_precedence():
    result, env = run_program(Parser(Lexer("13 ++ 11 + 14").tokenize()).parse_program(), {})
    assert result == [13,25]

def test_apend_strings():
    result, env = run_program(Parser(Lexer("\"13\"++\"14\"").tokenize()).parse_program(), {})
    assert result == ["13", "14"]

def test_append_let():
    result, env  = run_program(Parser(Lexer("let xs = [11] \n xs ++ [13]").tokenize()).parse_program(), {})
    assert result == [11, 13]


#Evalutator tests on checkpoints and rewinds
#Following tests run on 21.11.26
#All passed successfully on 21.11.26 @00.05
def test_checkpoint_multiline():
    result, env = run_program(Parser(Lexer("let x=11\ncheckpoint\nlet y = x * 13\ny").tokenize()).parse_program(), {})
    assert result == 143

def test_checkpoint_rewind():
    result, env = run_program(Parser(Lexer("let x = 11\ncheckpoint\nlet x = 13\nrewind\nx").tokenize()).parse_program(), {})
    assert result == 11

def test_checkpoint_persistance():
    result, env = run_program(Parser(Lexer("let x = 11 \ncheckpoint \nlet y = 13\nrewind \n let x = 14\n rewind\n x").tokenize()).parse_program(), {})
    assert result == 11

def test_standalone_rewind():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("rewind").tokenize()).parse_program(), {})

def test_checkpoint_overflow():
    with pytest.raises(Exception):
        source = "checkpoint\n"
        x = 0
        while x!=101:
            source = source + "checkpoint\n"
            x +=1 
        run_program(Parser(Lexer(source).tokenize()).parse_program(), {})

def test_checkpoint_functions():
    result, env = run_program(Parser(Lexer("fn f(x){checkpoint\nlet y = x * 13\ny}\nf -> 11").tokenize()).parse_program(), {})
    assert result == 143


#Evaluator tests on effect vocabulary
#Following tests run on 22.11.26
#All passed successfully on 22.11.26 @15.57
def test_page_effect_returns_description():
    result, env = run_program(Parser(Lexer("page! -> \"team-oncall\"").tokenize()).parse_program(), {})
    assert result.name == "page!"
    assert result.args == ("team-oncall",)

def test_dispatch_builtin():
    result, env = run_program(Parser(Lexer("dispatch! -> \"u7\"").tokenize()).parse_program(), {})
    assert result.name == "dispatch!"

def test_reroute_builtin():
    result, env = run_program(Parser(Lexer("reroute!->\"u7\"").tokenize()).parse_program(), {})
    assert result.name == "reroute!"

def test_page_builtin():
    result, env = run_program(Parser(Lexer("page!->\"u7\"").tokenize()).parse_program(), {})
    assert result.name == "page!"

def test_write_builtin():
    result, env = run_program(Parser(Lexer("write!->\"u7\"").tokenize()).parse_program(), {})
    assert result.name == "write!"

def test_commit_single_effect():
    result, env =  run_program(Parser(Lexer("commit! -> (page! -> \"team\")").tokenize()).parse_program(), {})
    assert result.name == "page!"

def test_effect_builtin_reserved():
    with pytest.raises(Exception):
        results, env= run_program(Parser(Lexer("let page! = 13").tokenize()).parse_program(), {})

def test_effect_is_value():
    result, env = run_program(Parser(Lexer("let fx = page! -> \"x\"").tokenize()).parse_program(), {})
    assert result.name == "page!"



#Following tests run on 22.11.26
#All tests failed on 22.11.26 @15.57
#Fixed issue with the test suite formatting
#Following tests rerun on 22.11.26
#All passed successfully on 22.11.26 @16.06
def test_commit_effect_list():
    result, env = run_program(Parser(Lexer("commit! -> [page! ->\"a\", dispatch! -> \"u7\"]").tokenize()).parse_program(), {})
    assert result[0].name == "page!"
    assert result[1].name == "dispatch!"



#Evaluator tests on dot
#Following tests run on 22.11.26
#All passed successfully on 22.11.26 @21.22
def test_dot_list_print_eval():
    result, env = run_program(Parser(Lexer("[13,14].print").tokenize()).parse_program(), {})
    assert result == [13,14]

def test_dot_function_print_eval():
    result, env = run_program(Parser(Lexer("fn(x){x+13}.print").tokenize()).parse_program(), {})
    assert result is not None

def test_dot_number_name_rejection():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("13.print").tokenize()).parse_program(), {})

def test_dot_bool_name_rejected():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("true.print").tokenize()).parse_program(), {})

def test_dot_string_name_rejection():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("\"13\".print").tokenize()).parse_program(), {})


#Following tests run on 22.11.26
#All tests failed on 22.11.26 @21.22
#Fixed error with test, as floats are rounded, so assert failed due to python rounding
#Following tests rerun on 22.11.26
#All passed successfully on 22.11.26 @21.27
def test_dot_float_eval():
    result, env = run_program(Parser(Lexer("13.5 + 14.25").tokenize()).parse_program(), {})
    assert result == 27.75



#Evaluator tests on map & filter
#Following tests run on 23.11.26
#All passed successfully on 23.11.26 @00.57
def test_map_basic():
    result, env = run_program(Parser(Lexer("fn(x){x * 11}.map -> [13,14]").tokenize()).parse_program(), {})
    assert result == [143,154]

def test_map_with_named_function():
    result, env = run_program(Parser(Lexer("let undecouple = fn(x){x * 11} \n undecouple.map -> [11,14] ").tokenize()).parse_program(), {})
    assert result == [121,154]

def test_partial_alone():
    result, env = run_program(Parser(Lexer("fn(x){x}.map").tokenize()).parse_program(), {})
    assert result.name == "<map>"
    assert len(result.args) == 1

def test_map_rejects_non_list():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("fn(x){x}.map ->14").tokenize()).parse_program(), {})

def test_map_rejects_non_function():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("13.map").tokenize()).parse_program(), {})

def test_filter_basic():
    result, env = run_program(Parser(Lexer("fn(x){x>13}.filter ->[11,14,13]").tokenize()).parse_program(), {})
    assert result == [14]

def test_filter_all():
    result, env = run_program(Parser(Lexer("fn(x){x>13}.filter -> [14,143,1432]").tokenize()).parse_program(), {})
    assert result == [14,143,1432]

def test_filter_none():
    result, env = run_program(Parser(Lexer("fn(x){x>13}.filter -> [8,11,12]").tokenize()).parse_program(), {})
    assert result == []

def test_filter_rejects_non_list():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("fn(x){x}.filter -> \"12\"").tokenize()).parse_program(), {})

def test_map_arrow_banned():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("map -> fn(x){x} -> [11,13]").tokenize()).parse_program(), {})

def test_map_pipeline_banned():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("[11,12] |> map -> fn(x){x}").tokenize()).parse_program(), {})

def test_filter_arrow_banned():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("filter -> fn(x){x}->[11]").tokenize()).parse_program(), {})

def test_filter_pipeline_banned():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("[11] |> filter -> fn(x){x}").tokenize()).parse_program(), {})



#Evaluator tests on speculation
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @13.03
def test_evaluator_spec_rejected():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("spec{first{11}, second{13}}").tokenize()). parse_program(), {})



#Evaluator tests on simple maths builtins
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @20.03
def test_builtin_abs():
    result, env= run_program(Parser(Lexer("abs ->-14").tokenize()).parse_program(), {})
    assert result == 14

def test_builtin_sqrt():
    result, env = run_program(Parser(Lexer("sqrt -> 169").tokenize()).parse_program(), {})
    assert result == 13.0

def test_built_sqrt_non_square():
    result, env = run_program(Parser(Lexer("sqrt -> 143").tokenize()).parse_program(), {})
    assert result == maths.sqrt(143)

def test_builtin_floor():
    result, env = run_program(Parser(Lexer("floor -> 13.11").tokenize()).parse_program(), {})
    assert result == 13

def test_builtin_floor_integer():
    result, env = run_program(Parser(Lexer("floor ->14").tokenize()).parse_program(), {})
    assert result == 14

def test_builtin_ceil():
    result, env = run_program(Parser(Lexer("ceil -> 13.11").tokenize()).parse_program(), {})
    assert result == 14

def test_builtin_ceil_integer():
    result, env = run_program(Parser(Lexer("ceil -> 14").tokenize()).parse_program(), {})
    assert result == 14

def test_builtin_min():
    result, env = run_program(Parser(Lexer("min -> 14 -> 13").tokenize()).parse_program(), {})
    assert result == 13

def test_buitin_max():
    result, env = run_program(Parser(Lexer("max -> 14 -> 13").tokenize()).parse_program(), {})
    assert result == 14

def test_builtin_mod():
    result, env = run_program(Parser(Lexer("mod ->14->11").tokenize()).parse_program(), {})
    assert result == 3

def test_builtin_mod_smaller_first():
    result, env = run_program(Parser(Lexer("mod -> 11 -> 13").tokenize()).parse_program(), {})
    assert result == 11

def test_builtin_maths_partial_can_be_stored():
    result, env = run_program(Parser(Lexer("let smaller =  min -> 14\n smaller -> 13").tokenize()).parse_program(), {})
    assert result ==13

def test_builtin_maths_pipeline():
    result, env = run_program(Parser(Lexer("14 |> max -> 13").tokenize()).parse_program(), {})
    assert result == 14

def test_builtin_maths_rejects_bool():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("abs -> true").tokenize()).parse_program(), {})

def test_sqrt_negative_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("sqrt -> -13").tokenize()).parse_program(), {})

def test_builtin_mod_zero_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("mod -> 14 ->0").tokenize()).parse_program(), {})


#Evaluator tests on **,//,%
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @21.39
def test_power_operator_positve():
    result, env = run_program(Parser(Lexer("14 ** 13").tokenize()).parse_program(), {})
    assert result == 14 ** 13

def test_power_operator_fractional_exponent():
    result, env = run_program(Parser(Lexer("13**14.11").tokenize()).parse_program(), {})
    assert result == 13 ** 14.11

def test_power_operator_negative_exponent():
    result, env = run_program(Parser(Lexer("13 ** -14").tokenize()).parse_program(), {})
    assert result == 13 ** -14

def test_power_operator_rejects_complex():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("(-14)**(1/13)").tokenize()).parse_program(), {})

def test_floordiv_operator():
    result, env = run_program(Parser(Lexer("14//13").tokenize()).parse_program(), {})
    assert result == 1

def test_floordiv_operator_negative():
    result, nev = run_program(Parser(Lexer("-14//13").tokenize()).parse_program(), {})
    assert result ==  -2

def test_remainder_operator():
    result, env = run_program(Parser(Lexer("14 % 13").tokenize()).parse_program(), {})
    assert result == 1

def test_remainder_operator_smaller_first():
    result, env = run_program(Parser(Lexer("11 % 14").tokenize()).parse_program(), {})
    assert result == 11

def test_maths_operator_precedence_evaluates():
    result, env = run_program(Parser(Lexer("13 + 14 % 11").tokenize()).parse_program(), {})
    assert result == 16

def test_floordiv_zero_error():
    with pytest.raises(Exception):
        result, env = run_program(Parser(Lexer("14//0").tokenize()).parse_program(), {})

def test_remainder_zero_error():
    with pytest.raises(Exception):
        result, env = run_program(Parser(Lexer("14%0").tokenize()).parse_program(), {})


#Evaluator tests on simple string builtins
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @23.29
def test_builtin_upper():
    result, env = run_program(Parser(Lexer("upper -> \"abc\"").tokenize()).parse_program(), {})
    assert result == "ABC"

def test_builtin_lower():
    result, env = run_program(Parser(Lexer("lower -> \"ABC\"").tokenize()).parse_program(), {})
    assert result == "abc"

def test_builtin_upper_mixed():
    result, env = run_program(Parser(Lexer("upper -> \"Abx;14\"").tokenize()).parse_program(), {})
    assert result == "ABX;14"

def test_builtin_lower_mixed():
    result, env = run_program(Parser(Lexer("lower -> \"Abx;13\"").tokenize()).parse_program(), {})
    assert result == "abx;13"

def test_builtin_trim():
    result, env = run_program(Parser(Lexer("trim -> \" abc \"").tokenize()).parse_program(), {})
    assert result == "abc"

def test_builtin_split():
    result, env = run_program(Parser(Lexer("split -> \",\" -> \"a,b,c\"").tokenize()).parse_program(), {})
    assert result == ["a", "b", "c"]

def test_builtin_split_space():
    result, env = run_program(Parser(Lexer("split -> \" \" -> \"a b c\"").tokenize()).parse_program(), {})
    assert result == ["a", "b", "c"]

def test_builtin_split_multichar_separator():
    result, env = run_program(Parser(Lexer("split -> \"zz\" -> \"azzbzzxxxbzzc\"").tokenize()).parse_program(), {})
    assert result == ["a", "b", "xxxb", "c"]

def test_builtin_join():
    result, env = run_program(Parser(Lexer("join -> \",\" -> [\"a\",\"b\",\"c\"]").tokenize()).parse_program(), {})
    assert result == "a,b,c"

def test_builtin_join_empty_separator():
    result, env = run_program(Parser(Lexer("join -> \"\" -> [\"a\",\"b\",\"c\"]").tokenize()).parse_program(), {})
    assert result == "abc"

def test_builtin_string_partial_can_be_stored():
    result, env = run_program(Parser(Lexer("let comma_split = split -> \",\"\ncomma_split->\"a,b\"").tokenize()).parse_program(), {})
    assert result == ["a","b"]

def test_builtin_string_pipeline():
    result, env = run_program(Parser(Lexer("\"a,b\"|> split -> \",\"").tokenize()).parse_program(), {})
    assert result == ["a", "b"]

def test_builtin_split_empty_separator_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("split -> \"\" -> \"abc\"").tokenize()).parse_program(), {})

def test_builtin_split_rejects_nonstring():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("split -> \",\" -> 14").tokenize()).parse_program(), {})

def test_builtin_join_rejects_nonlist():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("join -> \",\" -> \"ab\"").tokenize()).parse_program(), {})

def test_builtin_join_rejects_mixed_list():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("join -> \",\" -> [\"a\", 14]").tokenize()).parse_program(), {})

def test_builtin_string_rejects_bool():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("upper -> true").tokenize()).parse_program(), {})


#Evaluator tests on simple list builtins
#Following tests ran on 30.11.26
#All passed successfully on 30.11.26@01.28
def test_builtin_len_list():
    result, env = run_program(Parser(Lexer("len -> [14,11,13]").tokenize()).parse_program(), {})
    assert result == 3

def test_builtin_len_string():
    result, env = run_program(Parser(Lexer("len -> \"14\"").tokenize()).parse_program(), {})
    assert result == 2

def test_builtin_len_number():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("len -> 143").tokenize()).parse_program(), {})

def test_builtin_is_empty_true():
    result, env = run_program(Parser(Lexer("is_empty -> []").tokenize()).parse_program(), {})
    assert result == True

def test_builtin_is_empty_false():
    result, env = run_program(Parser(Lexer("is_empty -> [14]").tokenize()).parse_program(), {})
    assert result == False

def test_builtin_head():
    result, env = run_program(Parser(Lexer("head -> [14,13,11]").tokenize()).parse_program(), {})
    assert result  == 14

def test_builtin_tail():
    result, env = run_program(Parser(Lexer("tail -> [14,13,11]").tokenize()).parse_program(), {})
    assert result== [13,11]

def test_builtin_last():
    result, env = run_program(Parser(Lexer("last -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == 11

def test_builtin_init():
    result, env = run_program(Parser(Lexer("init -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == [14,13]

def test_builtin_empty_list_head_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("head -> []").tokenize()).parse_program(), {})

def test_builtin_empty_list_tail_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("tail -> []").tokenize()).parse_program(), {})

def test_builtin_empty_list_last_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("last -> []").tokenize()).parse_program(), {})

def test_builtin_empty_list_init_errors():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("init-> []").tokenize()).parse_program(), {})

def test_builtin_reverse():
    result, env = run_program(Parser(Lexer("reverse -> [143,14,13,11]").tokenize()).parse_program(), {})
    assert result == [11,13,14,143]

def test_builtin_reverse_does_not_mutate():
    result, env = run_program(Parser(Lexer("let xs =  [14,13]\nlet ys = reverse -> xs\nxs").tokenize()).parse_program(), {})
    assert result == [14,13]

def test_builtin_sum_input():
    result, env = run_program(Parser(Lexer("sum -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == 38

def test_builtin_sum_empty():
    result, env = run_program(Parser(Lexer("sum -> []").tokenize()).parse_program(), {})
    assert result == 0

def test_builtin_sum_rejects_builtin():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("sum -> [14, true]").tokenize()).parse_program(), {})

def test_builtin_get():
    result, env = run_program(Parser(Lexer("get -> 0 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == 14

def test_builtin_get_bigger_index():
    result, env = run_program(Parser(Lexer("get -> 2 -> [143,14,13,12,11]").tokenize()).parse_program(), {})
    assert result == 13

def test_builtin_get_negative_index():
    result, env = run_program(Parser(Lexer("get -> -1 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == 11

def test_builtin_get_negative_index_large():
    result, env = run_program(Parser(Lexer("get -> -3->[143,16,14,13,12,11]").tokenize()).parse_program(), {})
    assert result == 13

def test_builtin_get_partial_can_be_stored():
    result, env = run_program(Parser(Lexer("let first = get -> 0\n first -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == 14

def test_builtin_get_pipeline():
    result, env = run_program(Parser(Lexer("[14,13] |> get -> -1").tokenize()).parse_program(), {})
    assert result == 13

def test_builtin_get_rejects_bool_index():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("get -> true -> [14]").tokenize()).parse_program(), {})

def test_builtin_set_ordered_deduplication():
    result, env = run_program(Parser(Lexer("set -> [14,14,14,13,13,11]").tokenize()).parse_program(), {})
    assert result == [14,13,11]

def test_builtin_set_nested_lists():
    result, env = run_program(Parser(Lexer("set -> [[14],[13],[14]]").tokenize()).parse_program(), {})
    assert result == [[14],[13]]

def test_builtin_set_does_not_mutate():
    result, env =  run_program(Parser(Lexer("let xs = [14,14,14,13,13,11]\nlet ys = set -> xs\nxs").tokenize()).parse_program(), {})
    assert result == [14,14,14,13,13,11]

def test_builtin_head_rejects_string():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("head -> \"abc\"").tokenize()).parse_program(), {})

def test_builtin_get_out_of_range():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("get -> 13 -> [14]").tokenize()).parse_program(), {})


#Evaluator tests on misc builtins
#Following tests run on 6.12.26
#All passed on successfully on 6.12.26 @18.28
def test_misc_builtin_type_integer():
    result, env = run_program(Parser(Lexer("type -> 14").tokenize()).parse_program(), {})
    assert result == "int"

def test_misc_builtin_type_float():
    result, env = run_program(Parser(Lexer("type -> 13.11").tokenize()).parse_program(), {})
    assert result == "float"

def test_misc_builtin_type_bool_true():
    result, env = run_program(Parser(Lexer("type -> true").tokenize()).parse_program(), {})
    assert result == "bool"

def test_misc_builtin_type_bool_false():
    result, env = run_program(Parser(Lexer("type -> false").tokenize()).parse_program(), {})
    assert result == "bool"

def test_misc_builtin_type_string():
    result, env = run_program(Parser(Lexer("type -> \"143\"").tokenize()).parse_program(), {})
    assert result == "string"

def test_misc_builtin_type_function():
    result, env = run_program(Parser(Lexer("type -> len").tokenize()).parse_program(), {})
    assert result == "function"

def test_misc_builtin_predicates_positve_int():
    result, env = run_program(Parser(Lexer("is_number -> 14").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_predicates_positive_float():
    result, env = run_program(Parser(Lexer("is_number -> 13.11").tokenize()).parse_program(),{})
    assert result == True

def test_misc_builtin_predicates_positive_string():
    result, env = run_program(Parser(Lexer("is_string -> \"143\"").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_predicates_positive_boolean_TRUE():
    result, env = run_program(Parser(Lexer("is_bool ->true").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_predicates_positive_boolean_FALSE():
    result, env = run_program(Parser(Lexer("is_bool -> false").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_predicates_negative_number():
    result, env = run_program(Parser(Lexer("is_number -> true").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_predicates_negative_string():
    result, env = run_program(Parser(Lexer("is_string -> true").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_predicates_negative_bool():
    result, env  = run_program(Parser(Lexer("is_bool -> 13").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_predicates_negative_list():
    result, env = run_program(Parser(Lexer("is_list -> 13").tokenize()).parse_program(),{})
    assert result == False

def test_misc_builtin_predicates_positive_list():
    result, env = run_program(Parser(Lexer("is_list -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_str_assignment_integer():
    result, env = run_program(Parser(Lexer("str -> 14").tokenize()).parse_program(), {})
    assert result == "14"

def test_misc_builtin_str_assignment_float():
    result, env = run_program(Parser(Lexer("str -> 13.11").tokenize()).parse_program(), {})
    assert result == "13.11"

def test_misc_builtin_str_assignment_true():
    result, env  = run_program(Parser(Lexer("str-> true").tokenize()).parse_program(), {})
    assert result == "true"

def test_misc_builtin_str_assignment_false():
    result, env = run_program(Parser(Lexer("str -> false").tokenize()).parse_program(),{})
    assert result == "false"

def test_misc_builtin_str_identity():
    result, env = run_program(Parser(Lexer("str -> \"143\"").tokenize()).parse_program(), {})
    assert result == "143"

def test_misc_builtin_str_list_nested_values():
    result, env = run_program(Parser(Lexer("str -> [14, \"13\",false]").tokenize()).parse_program(), {})
    assert result == '[14, "13", false]'

def test_misc_builtin_str_builtin_is_deterministic():
    result, env = run_program(Parser(Lexer("str -> len").tokenize()).parse_program(), {})
    assert result == "builtin:len"

def test_misc_builtin_int_valid_input_str():
    result, env = run_program(Parser(Lexer("int -> \"14\"").tokenize()).parse_program(), {})
    assert result == 14

def test_misc_builtin_int_valid_input_float():
    result, env = run_program(Parser(Lexer("int -> 13.11").tokenize()).parse_program(), {})
    assert result == 13

def test_misc_builtin_int_invalid_input():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("int -> \"absd\"").tokenize()).parse_program(), {})

def test_misc_builtin_float_valid_string():
    result, env = run_program(Parser(Lexer("float -> \"143\"").tokenize()).parse_program(), {})
    assert result == 143.0

def test_misc_builtin_float_valid_int():
    result, env = run_program(Parser(Lexer("float -> 14").tokenize()).parse_program(), {})
    assert result == 14.0

def test_misc_builtin_float_invalid():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("float-> \"abc\"").tokenize()).parse_program(), {})

def test_misc_builtin_bool_truthiness_non_zero_number():
    result, env = run_program(Parser(Lexer("bool -> 14").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_bool_truthiness_zero():
    result, nev = run_program(Parser(Lexer("bool -> 0").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_bool_truthiness_empty_string():
    result, env = run_program(Parser(Lexer("bool -> \"\"").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_bool_truthiness_populated_string():
    result, env = run_program(Parser(Lexer("bool -> \"1413\"").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_bool_truthiness_populated_list():
    result, env= run_program(Parser(Lexer("bool -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_bool_truthiness_empty_list():
    result, env = run_program(Parser(Lexer("bool -> []").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_type_list():
    result, env = run_program(Parser(Lexer("type -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == "list"

def test_misc_builtin_type_is_function_positive_builtin():
    result, env = run_program(Parser(Lexer("is_function -> len").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_is_function_negative():
    result, env = run_program(Parser(Lexer("is_function -> 14").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_function_positive_lambda():
    result, env = run_program(Parser(Lexer("fn id(x){x}\nis_function -> id").tokenize()).parse_program(), {})
    assert result == True


#Evaluator tests on simple misc builtins (2) specifically is_int and is_float
#Following tests run on 6.12.26
#All passed successfully on 6.12.26 @19.22
def test_misc_builtin_is_int_positive():
    result, env = run_program(Parser(Lexer("is_int ->14").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_is_int_rejects_float():
    result, env = run_program(Parser(Lexer("is_int -> 13.11").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_is_int_rejects_bool():
    result, nev = run_program(Parser(Lexer("is_int -> true").tokenize()).parse_program(), {})
    assert result == False

def test_misc_builtin_is_float_positve():
    result, evn = run_program(Parser(Lexer("is_float -> 14.11").tokenize()).parse_program(), {})
    assert result == True

def test_misc_builtin_is_float_rejects_int():
    result, env = run_program(Parser(Lexer("is_float -> 13").tokenize()).parse_program(), {})
    assert result == False


#evaluator tests on effect implementation
#following tests run on 13.12.26
#All passed successfully on 13.12.26 @19.57
def test_writes_builtin():
    result, env = run_program(Parser(Lexer("write! -> (@path -> \"out.txt\") -> \"u7\"").tokenize()).parse_program(), {})
    assert result.name == "write!"
    assert str(result.args[0]) == "out.txt"
    assert result.args[1] == "u7"

def test_path_cosntructor_type():
    result, env = run_program(Parser(Lexer("type -> (@path -> \"out.txt\")").tokenize()).parse_program(), {})
    assert result == "path"

def test_path_absolute_marks_permission():
    result, env = run_program(Parser(Lexer("@path.absolute -> \"/tmp/out.txt\"").tokenize()).parse_program(), {})
    assert result == "/tmp/out.txt"
    assert result.allow_absolute == True

def test_close_effect_returns_description():
    result, env = run_program(Parser(Lexer("close! -> \"bridge\"").tokenize()).parse_program(), {})
    assert result.name == "close!"
    assert result.args == ("bridge",)

def test_path_constructor_rejects_non_string():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("@path -> 14").tokenize()).parse_program(), {})

def test_write_first_argument_must_be_path():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("write! -> \"out.txt\" -> \"u7\"").tokenize()).parse_program(), {})

def test_write_description_does_not_create_file(tmp_path, monkeypatch):
     monkeypatch.chdir(tmp_path)
     result, env = run_program(Parser(Lexer("write! -> (@path -> \"out.txt\") -> \"hello\"").tokenize()).parse_program(), {})
     assert result.name == "write!"
     assert not (tmp_path / "out.txt").exists()

def test_commit_write_creates_relative_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    result, env = run_program(Parser(Lexer("commit! -> (write!-> (@path -> \"out.txt\") -> \"hello\")").tokenize()).parse_program(), {})
    assert result.name == "write!"
    assert (tmp_path / "out.txt").read_text(encoding = "utf-8") == "hello"
    assert 'action write!(@path("out.txt"), "hello")' in capsys.readouterr().out

def test_comit_write_rejects_traversal(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(Exception, match = "relative paths must stay inside the project directory"):
        run_program(Parser(Lexer("commit! ->  (write! -> (@path -> \"../outside.txt\")->\"hello\")").tokenize()).parse_program(), {})

def test_commit_write_rejects_unmarked_absolute(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(Exception, match = "absolute paths need"):
        run_program(Parser(Lexer("commit!-> (write! -> (@path -> \"/tmp/outside.txt\")->\"hello\")").tokenize()).parse_program(), {})

def test_commit_write_absolute_permission(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result, env = run_program(Parser(Lexer('commit! -> (write! -> (@path.absolute ->"'+ str(tmp_path/"out.txt") + '") -> "hello")').tokenize()).parse_program(), {})
    assert result.name == "write!"
    assert (tmp_path / "out.txt").read_text(encoding ="utf-8") == "hello"


#Evaluator tests on words builtin
#Following tests run on 14.11.26 
#All passed successfully on 14.11.26 @00.56
def test_builtin_words():
    result, env = run_program(Parser(Lexer("words -> \" central bridge closed \"").tokenize()).parse_program(), {})
    assert result == ["central", "bridge", "closed"]

def test_builtin_words_empty_string():
    result, env = run_program(Parser(Lexer("words -> \"\"").tokenize()).parse_program(), {})
    assert result == []

def test_builtin_words_rejects_non_string():
    with pytest.raises(Exception, match = "words needs a string"):
        run_program(Parser(Lexer("words -> 14").tokenize()).parse_program(), {})



#Evaluator tests on ADT and matching
#Following tests run on 19.12.26
#All passed successfully on 19.12.26 @21.57
def test_zero_field_adt_value():
    result, env = run_program(Parser(Lexer("#Unknown").tokenize()).parse_program(), {})
    assert result.tag == "Unknown"
    assert result.fields == ()

def test_positional_adt_fields_evaluate():
    result, env = run_program(Parser(Lexer("#Success(14 + 13, \"closed\")").tokenize()).parse_program(), {})
    assert result.tag == "Success"
    assert result.fields == (27, "closed")

def test_nested_adt_value():
    result, env = run_program(Parser(Lexer("#Outer(#Inner(14), [13])").tokenize()).parse_program(), {})
    assert result.tag == "Outer"
    assert result.fields[0].tag == "Inner"
    assert result.fields[0].fields == (14,)
    assert result.fields[1] == [13]

def test_adt_structural_equality_one():
    result, env = run_program(Parser(Lexer("#Ok(14) == #Ok(14)").tokenize()).parse_program(), {})
    assert result is True

def test_adt_structural_equality_two():
    result, env = run_program(Parser(Lexer("#Ok(14) == #Ok(13)").tokenize()).parse_program(), {})
    assert result is False

def test_adt_structural_equality_three():
    result, env = run_program(Parser(Lexer("#Ok(14) == #Bad(14)").tokenize()).parse_program(), {})
    assert result is False

def test_adt_structural_equality_four():
    result, env = run_program(Parser(Lexer("#Ok(14) == #Ok(14,13)").tokenize()).parse_program(), {})
    assert result is False

def test_adt_type():
    result, env = run_program(Parser(Lexer("type -> #Successs(14)").tokenize()).parse_program(), {})
    assert result == "adt"

def test_adt_str():
    result, env = run_program(Parser(Lexer("str -> #Success(\"closed\", 14)").tokenize()).parse_program(), {})
    assert result == "#Success(\"closed\", 14)"

def test_match_constructor_destructures_fields():
    result, env = run_program(Parser(Lexer("let outcome = #Success(\"closed\", 14)\nmatch outcome{#Success(message, attempts){message}, #Failure(reason, code){reason}, _{\"unknown\"}}").tokenize()).parse_program(), {})
    assert result == "closed"

def test_match_requires_exact_arity():
    result, env = run_program(Parser(Lexer("match #Success(14){#Success(message, extra){message}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    assert result == "fallback"

def test_match_zero_field_constructor():
    result, env = run_program(Parser(Lexer("match #Unknown{#Unknown{13}, _{13}}").tokenize()).parse_program(), {})
    assert result == 13

def test_match_variable_pattern_binds_whole_value():
    result, env = run_program(Parser(Lexer("match #Unknwon{other{type -> other}, _{\"bad\"}}").tokenize()).parse_program(), {})
    assert result == "adt"

def test_constructor_pattern_rejectes_non_adt():
    result, env = run_program(Parser(Lexer("match 14{#Success(x){x}, _{13}}").tokenize()).parse_program(), {})
    assert result == 13

def test_match_multistatement_arm():
    result, env = run_program(Parser(Lexer("match #Success(14){#Success(x){let y = x + 13\ny}, _{11}}").tokenize()).parse_program(), {})
    assert result == 27

def test_match_uses_first_matching_arm():
    result, env = run_program(Parser(Lexer("match #Success(14){other{\"variable\"}, #Success(x){\"constrcutor\"}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    assert result == "variable"

def test_match_bindings_do_not_escape():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("let outcome = #Success(\"hidden\", 14)\nmatch outcome{#Success(message, _){message}, _{\"bad\"}}\nmessage").tokenize()).parse_program(), {})

def test_match_matching_pattern():
    with pytest.raises(Exception, match = "no matching pattern"):
        run_program(Parser(Lexer("match #Unknown{#Success(x){x}}").tokenize()).parse_program(), {})

#Evaluator tests on additional ADT tuples
#Following tests run on 21.12.26
#All passed successfully on 21.12.26 @01.35
def test_empty_tuple_value():
    result, env = run_program(Parser(Lexer("()").tokenize()).parse_program(), {})
    assert result == ()

def test_singleton_tuple_value():
    result, nev = run_program(Parser(Lexer("(13,)").tokenize()).parse_program(), {})
    assert result == (13,)

def test_multi_tuple_fields_evaluate():
    result, env = run_program(Parser(Lexer("(14 + 13, \"closed\")").tokenize()).parse_program(), {})
    assert result == (27, "closed")

def test_grouped_expression_is_not_tuple():
    result, env = run_program(Parser(Lexer("(14 + 13)").tokenize()).parse_program(), {})
    assert result == 27

def test_tuple_structuralequality_true():
    result, env = run_program(Parser(Lexer("(14,13) == (14,13)").tokenize()).parse_program(), {})
    assert result == True

def test_tuple_structural_equality_false():
    result, env = run_program(Parser(Lexer("(14,13) == (13,14)").tokenize()).parse_program(), {})
    assert result == False

def test_tuple_type():
    result, env = run_program(Parser(Lexer("type -> (14,13)").tokenize()).parse_program(), {})
    assert result == "tuple"

def test_singleton_tuple_str():
    result, env = run_program(Parser(Lexer("str -> (14,)").tokenize()).parse_program(), {})
    assert result == "(14,)"

def test_multi_tuple_str():
    result, env = run_program(Parser(Lexer("str -> (14, \"closed\")").tokenize()).parse_program(), {})
    assert result == "(14, \"closed\")"

def test_match_tuple_destructures_fields():
    result, env = run_program(Parser(Lexer("let pair = (14,13)\nmatch pair{(x,y){x+y}, _{11}}").tokenize()).parse_program(), {})
    assert result == 27

def test_match_tuple_requires_exact_arity():
    result, env = run_program(Parser(Lexer("match (14,134){(x,y,z){x}, _{11}}").tokenize()).parse_program(), {})
    assert result == 11

def test_Match_singleton_tuple():
    result, env = run_program(Parser(Lexer("match (14,){(x,){x}, _{13}}").tokenize()).parse_program(), {})
    assert result == 14

def test_Match_empty_tuple():
    result, env = run_program(Parser(Lexer("match (){(){14}, _{13}}").tokenize()).parse_program(), {})
    assert result ==14

def test_tuple_pattern_rejects_non_tuple():
    result, env = run_program(Parser(Lexer("match 14{(x,y){x},_{13}}").tokenize()).parse_program(), {})
    assert result == 13


#Evaluator tests on advanced string builtins
#Following tests run on 23.12.26
#All passed successfully on 23.12.26 @21.56
def test_advanced_string_unary_transformations_chars():
    result, env = run_program(Parser(Lexer("chars -> \"abc\"").tokenize()).parse_program(), {})
    assert result == ["a", "b", "c"]

def test_advanced_string_unary_transformations_capitalise():
    result, env = run_program(Parser(Lexer("capitalise -> \"hElLo\"").tokenize()).parse_program(), {})  
    assert result == "Hello"

def test_advanced_string_unary_transformations_title():
    result, env = run_program(Parser(Lexer("title -> \"cEnTrAl bRiDgE\"").tokenize()).parse_program(), {})
    assert result == "Central Bridge"

def test_advanced_string_unary_transformations_ord():
    result, env = run_program(Parser(Lexer("ord -> \"A\"").tokenize()).parse_program(), {})
    assert result==65

def test_advanced_string_unary_transformations_chr():
    result, env = run_program(Parser(Lexer("chr -> 65").tokenize()).parse_program(), {})
    assert result == "A"


def test_advanced_string_predicates_is_alpha_true():
    result,env = run_program(Parser(Lexer("is_alpha -> \"abc\"").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_string_predicates_is_alpha_false():
    result, env = run_program(Parser(Lexer("is_alpha -> \"aabc14\"").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_string_predicates_is_digit_true():
    result, env = run_program(Parser(Lexer("is_digit -> \"141311\"").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_string_predicates_is_digit_false():
    result, env = run_program(Parser(Lexer("is_digit -> \"abc141311\"").tokenize()).parse_program(),{})
    assert result == False

def test_advanced_string_predictates_is_space_true():
    result, env = run_program(Parser(Lexer("is_space -> \"   \"").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_string_predicates_is_space_false():
    result, env = run_program(Parser(Lexer("is_space -> \"1     \"").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_string_searching_starts_with_true():
    result, env = run_program(Parser(Lexer("starts_with -> \"bridge\" -> \"bridge closed \"").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_string_serarching_starts_with_false():
    result, env = run_program(Parser(Lexer("starts_with -> \"bridge\" -> \"brudge closed\"").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_string_searching_ends_with_true():
    result, env = run_program(Parser(Lexer("ends_with -> \"closed\" -> \"bridge closed\"").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_string_searching_ends_with_false():
    result, env = run_program(Parser(Lexer("ends_with -> \"closed\" -> \"bridge colesd\"").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_string_searching_contains_string_true():
    result, env = run_program(Parser(Lexer("contains_str -> \"closed\" -> \"the bridge is closed, yes\"").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_string_searching_contains_string_false():
    result, env = run_program(Parser(Lexer("contains_str -> \"closed\" -> \"the bridge is colsed, yes\"").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_string_seaarching_index_of_string_exists():
    result,env = run_program(Parser(Lexer("index_of_str -> \"bridge\" -> \"central bridge\"").tokenize()).parse_program(), {})
    assert result == 8

def test_advanced_string_seaarching_index_of_string_does_not_exist():
    result, env = run_program(Parser(Lexer("index_of_str -> \"missing\" -> \"central bridge\"").tokenize()).parse_program(), {})
    assert result == None

def test_advanced_string_transformations_replace():
    result, env = run_program(Parser(Lexer("replace -> \"north\" -> \"south\" -> \"traffic to north road\"").tokenize()).parse_program(), {})
    assert result == "traffic to south road"

def test_advanced_string_transformations_repeat():
    result, env = run_program(Parser(Lexer("repeat -> 13 -> \"ab\"").tokenize()).parse_program(), {})
    assert result == "ababababababababababababab"

def test_advanced_string_transformation_chunks():
    result, env = run_program(Parser(Lexer("chunks -> 3 -> \"abcdefghij\"").tokenize()).parse_program(), {})
    assert result == ["abc", "def", "ghi","j"]

def test_advanced_string_transformation_slice():
    result, env = run_program(Parser(Lexer("slice -> 2 -> 5 -> \"central bridge\"").tokenize()).parse_program(), {})
    assert result == "ntr"

def test_advanced_string_errors_repeat():
    with pytest.raises(Exception, match = "repeat needs a non-negative count"):
        run_program(Parser(Lexer("repeat -> -14 -> \"thirteen\"").tokenize()).parse_program(), {})

def test_advanced_string_errors_chunks():
    with pytest.raises(Exception, match = "chunks needs a positive size"):
        run_program(Parser(Lexer("chunks -> 0 -> \"thirteen\"").tokenize()).parse_program(), {})

def test_advanced_string_errors_replace():
    with pytest.raises(Exception, match = "replace needs a non-empty string being replaced"):
        run_program(Parser(Lexer("replace -> \"\" -> \"x\" -> \"abc\"").tokenize()).parse_program(), {})

def test_advanced_string_errors_ord():
    with pytest.raises(Exception, match = "ord needs exactly one character"):
        run_program(Parser(Lexer("ord -> \"fourteen\"").tokenize()).parse_program(), {})

def test_advance_string_errors_chr():
    with pytest.raises(Exception, match = "chr cannot convert that value"):
        run_program(Parser(Lexer("chr -> (0 -1)").tokenize()).parse_program(), {})
    
def test_advance_string_partial_application():
    result, env = run_program(Parser(Lexer("type -> (starts_with -> \"bridge\")").tokenize()).parse_program(), {})
    assert result == "function"


#Evaluator tests on advanced maths builtins
#Following tests run on 27.12.26 
#All passed successfully on 27.12.26 @20.08
def test_advanced_maths_numeric_unary_builtins_round_1():
    result, env = run_program(Parser(Lexer("round -> 13.73").tokenize()).parse_program(), {})
    assert result == 14

def test_advanced_maths_numeric_unary_builtin_round_hald():
    result, env = run_program(Parser(Lexer("round -> 11.5").tokenize()).parse_program(), {})
    assert result == 12

def test_advanced_maths_numeric_unary_builtins_round_down():
    result, nev = run_program(Parser(Lexer("round -> 14.143").tokenize()).parse_program(), {})
    assert result == 14

def test_advanced_maths_numeric_unary_builtins_trunc():
    result, env = run_program(Parser(Lexer("trunc -> 13.73").tokenize()).parse_program(), {})
    assert result == 13

def test_advanced_maths_numeric_unary_builtins_sign_positve():
    result, env = run_program(Parser(Lexer("sign -> 11").tokenize()).parse_program(), {})
    assert result == 1

def test_advanced_maths_Numeric_unary_builtins_sign_negative():
    result, env =run_program(Parser(Lexer("sign -> -11").tokenize()).parse_program(), {})
    assert result == -1

def test_advanced_maths_numeric_unary_builtins_sign_zero():
    result, env = run_program(Parser(Lexer("sign -> 0").tokenize()).parse_program(), {})
    assert result == 0

def test_advanecd_maths_mumeric_unary_builtins_exp():
    result, env = run_program(Parser(Lexer("exp -> 0").tokenize()).parse_program(), {})
    assert result == 1.0

def test_advanced_maths_numeric_unary_builtisn_factorial():
    result, env = run_program(Parser(Lexer("factorial -> 11").tokenize()).parse_program(), {})
    assert result == 39916800

def test_advance_maths_builtins_log2():
    result, nev = run_program(Parser(Lexer("log2 -> 16").tokenize()).parse_program(), {})
    assert result == 4.0

def test_advanced_maths_builtins_log10():
    result, nev = run_program(Parser(Lexer("log10 -> 100000000").tokenize()).parse_program(), {})
    assert result ==8.0

def test_advanced_maths_builtins_ln():
    result, nev = run_program(Parser(Lexer("ln -> 1").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advance_maths_builtins_is_nan_true():
    result, nev = run_program(Parser(Lexer("is_nan -> (float -> \"nan\")").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_maths_builtins_is_nan_false():
    result, env = run_program(Parser(Lexer("is_nan -> (float -> 14)").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_maths_buitlins_is_inf_true():
    result, nev = run_program(Parser(Lexer("is_inf -> (float -> \"inf\")").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_maths_builtins_is_inf_false():
    result, env = run_program(Parser(Lexer("is_inf -> 14").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_maths_builtins_trig_sin():
    result, env = run_program(Parser(Lexer("sin -> 0").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advanced_maths_builtins_trig_cos():
    result, env = run_program(Parser(Lexer("cos -> 0").tokenize()).parse_program(), {})
    assert result == 1.0

def test_advanced_maths_builtins_trig_tan():
    result, env = run_program(Parser(Lexer("tan -> 0").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advanced_maths_builtins_trig_sec():
    result, env = run_program(Parser(Lexer("sec -> 0").tokenize()).parse_program(), {})
    assert result == 1.0

def test_advanced_maths_builtins_trig_csc():
    result, env = run_program(Parser(Lexer("csc -> 1").tokenize()).parse_program(), {})
    assert result == pytest.approx(1.1883951058)

def test_advanced_maths_builts_trig_cot():
    result, env = run_program(Parser(Lexer("cot -> 1").tokenize()).parse_program(), {})
    assert result == pytest.approx(0.6420926159)

def test_advanced_maths_builtins_trig_sinh():
    result, env = run_program(Parser(Lexer("sinh -> 0").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advanced_maths_builtins_trig_cosh():
    result, env = run_program(Parser(Lexer("cosh -> 0").tokenize()).parse_program(), {})
    assert result == 1.0

def test_advanced_maths_builtins_trig_tanh():
    result, evn = run_program(Parser(Lexer("tanh -> 0").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advanced_maths_builtins_arctrig_asin():
    result, env = run_program(Parser(Lexer("asin -> 0").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advanced_maths_builtins_arctrig_acos():
    result, env = run_program(Parser(Lexer("acos -> 1").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advanced_maths_builtins_arctrig_atan():
    result, env = run_program(Parser(Lexer("atan -> 0").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advanced_maths_builtins_arctrig_asec():
    result, env = run_program(Parser(Lexer("asec -> 1").tokenize()).parse_program(), {})
    assert result == 0.0

def test_advanced_Maths_builtins_arctrig_acsc():
    result, env = run_program(Parser(Lexer("acsc -> 1").tokenize()).parse_program(), {})
    assert result == pytest.approx(maths.pi/2)

def test_advanced_maths_builtins_arctrig_acot():
    result, env = run_program(Parser(Lexer("acot -> 0").tokenize()).parse_program(), {})
    assert result == pytest.approx(maths.pi/2)

def test_advancedd_maths_builtins_curried_log():
    result, env = run_program(Parser(Lexer("log -> 2 -> 16").tokenize()).parse_program(), {})
    assert result == 4.0

def test_advanced_maths_builting_curreid_gcd():
    result, env = run_program(Parser(Lexer("gcd -> 14 -> 12").tokenize()).parse_program(), {})
    assert result == 2

def test_advancde_maths_builtins_curreied_lcm():
    result, env = run_program(Parser(Lexer("lcm -> 12 -> 14").tokenize()).parse_program(), {})
    assert result == 84

def test_asdvacnce_maths_builtins_curried_clamp1():
    result, env = run_program(Parser(Lexer("clamp -> 11 -> 14 -> 12").tokenize()).parse_program(), {})
    assert result == 12

def test_advancde_maths_builtins_curreid_clamp2():
    result, env = run_program(Parser(Lexer("clamp -> 11 -> 14 -> 8").tokenize()).parse_program(), {})
    assert result == 11

def test_advanced_maths_builtins_curried_clamp3():
    result, env = run_program(Parser(Lexer("clamp -> 11 -> 14 -> 16").tokenize()).parse_program(), {})
    assert result == 14

def test_advanced_maths_builtins_curried_clamp_type():
    result, env = run_program(Parser(Lexer("type -> (clamp -> 11 -> 14)").tokenize()).parse_program(), {})
    assert result == "function"

def test_advanced_maths_builtins_sign_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("sign -> (float -> \"nan\")").tokenize()).parse_program(), {})

def test_advanced_maths_builtin_log2_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("log2 -> 0").tokenize()).parse_program(), {})

def test_advanced_Maths_builtins_factorial_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("factorial -> -14").tokenize()).parse_program(), {})

def test_advanced_maths_builtins_csc_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("csc -> 0").tokenize()).parse_program(), {})

def test_advanced_maths_builtins_cot_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("cot -> 0").tokenize()).parse_program(), {})

def test_advanced_maths_builtins_asin_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("asin -> 14").tokenize()).parse_program(), {})

def test_advanced_maths_builtins_asec_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("asec -> 0").tokenize()).parse_program(), {})

def test_advanced_maths_builtis_log_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("log -> 2 -> 0").tokenize()).parse_program(), {})

def test_advanced_maths_builtins_gcd_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("gcd -> 14.13 -> 11").tokenize()).parse_program(), {})

def test_advanced_maths_builtins_clamp_error():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("clamp -> 14 -> 11 -> 12").tokenize()).parse_program(), {})


#Evaluator tests on advanced list builtins
#Following tests run on 28.12.26 
#All passed successfully on 28.12.26 @01.20
def test_advanced_list_positional_builtins_take():
    result, env = run_program(Parser(Lexer("take -> 2 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == [14,13]

def test_advanced_list_positional_builtins_drop():
    result, nev = run_program(Parser(Lexer("drop -> 2 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == [11]

def test_advanced_list_position_builtins_insert():
    result, env = run_program(Parser(Lexer("insert -> 1 -> 12 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == [14,12,13,11]

def test_advacned_list_posittional_builtins_insert_end():
    result, env = run_program(Parser(Lexer("insert -> 3 -> 12 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == [14,13,11,12]

def test_advanved_list_positional_builtins_remove_at():
    result, env = run_program(Parser(Lexer("remove_at -> 1 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == [14,11]

def test_advanced_list_positional_builtins_remove_at_end():
    result, env = run_program(Parser(Lexer("remove_at -> -1 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == [14,13]

def test_advanced_list_membership_builtins_contains_true():
    result, env = run_program(Parser(Lexer("contains -> 13 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == True

def test_Advnaced_list_membership_builtins_contains_false():
    result, env = run_program(Parser(Lexer("contains -> 12 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_list_membership_builtins_index_of_exists():
    result, env = run_program(Parser(Lexer("index_of -> 11 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == 2

def test_advanced_list_membership_builtins_index_of_non_existing():
    result, env= run_program(Parser(Lexer("index_of -> 12 -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == None

def test_advanced_list_membership_builtins_sort_niumbers():
    result, env = run_program(Parser(Lexer("sort -> [14,11,13]").tokenize()).parse_program(), {})
    assert result == [11,13,14]

def test_advanced_list_membership_builtins_sort_strign():
    result, env = run_program(Parser(Lexer("sort -> [\"north\", \"bridge\", \"central\"]").tokenize()).parse_program(), {})
    assert result == ["bridge", "central", "north"]

def test_advanced_list_membership_builtins_range_low_high():
    result, env = run_program(Parser(Lexer("range -> 11 -> 14").tokenize()).parse_program(), {})
    assert result == [11,12,13]

def test_advanced_list_Membership_builtins_range_high_low():
    result, env = run_program(Parser(Lexer("range -> 14 -> 11").tokenize()).parse_program(), {})
    assert result == []

def test_advanced_list_Membership_builtins_range_fractional():
    result, env = run_program(Parser(Lexer("range -> 11.5 -> 14").tokenize()).parse_program(), {})
    assert result == [11.5,12.5,13.5]

def test_advanced_list_membership_builtins_concat():
    result, env = run_program(Parser(Lexer("concat -> [[14], [13, [11]]]").tokenize()).parse_program(), {})
    assert result == [14,13,[11]]

def test_advanced_list_membership_builtins_zip():
    result, env = run_program(Parser(Lexer("zip -> [14,13] -> [\"North\", \"central\"]").tokenize()).parse_program(), {})
    assert result == [[14, "North"], [13, "central"]]

def test_advance_list_membership_builtins_enumeratre():
    result, env = run_program(Parser(Lexer("enumerate -> [\"north\",\"bridge\"]").tokenize()).parse_program(), {})
    assert result == [[0,"north"], [1, "bridge"]]

def test_advanced_list_higher_order_builtins_any_true():
    result, env = run_program(Parser(Lexer("any -> (fn(x){x>13}) -> [11,14]").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_list_hiher_order_builtins_any_false():
    result, env = run_program(Parser(Lexer("any -> (fn(x){x>13}) -> [11,13]").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_lsit_higher_order_builtins_all_true():
    result, env = run_program(Parser(Lexer("all -> (fn(x){x>11}) -> [14,13]").tokenize()).parse_program(), {})
    assert result == True

def test_advance_list_higher_order_builtins_all_false():
    result, env = run_program(Parser(Lexer("all -> (fn(x){x>11}) -> [14,13,11]").tokenize()).parse_program(), {})
    assert result == False

def test_advanced_list_higher_order_builtins_all_empty_list():
    result, env = run_program(Parser(Lexer("all -> fn(x){x>11} -> []").tokenize()).parse_program(), {})
    assert result == True

def test_advanced_list_higher_order_buitlins_find_exists():
    result, env = run_program(Parser(Lexer("find -> (fn(x){x>13}) -> [13,14,16]").tokenize()).parse_program(), {})
    assert result == 14

def test_advanced_list_higher_order_builtins_find_not_exists():
    result, env = run_program(Parser(Lexer("find -> (fn(x){x<11}) -> [11,12,13,14]").tokenize()).parse_program(), {})
    assert result == None

def test_addvanced_list_hihger_order_builtins_flat_map():
    result, nev = run_program(Parser(Lexer("flat_map -> (fn(x){[x,x]}) -> [14,13]").tokenize()).parse_program(), {})
    assert result == [14,14,13,13]

def test_Advanced_list_higher_order_buitlins_partiion():
    result, env = run_program(Parser(Lexer("partition -> (fn(x){x>13}) -> [14,11,13,16]").tokenize()).parse_program(), {})
    assert result == [[14,16], [11,13]]

def test_advance_list_inputs_are_not_mutated():
    result, env = run_program(Parser(Lexer("let xs = [14,13,11]\nlet inserted = insert -> 1 -> 16 -> xs\nlet removed = remove_at -> 0 -> xs\n let taken = take -> 2 -> xs\n xs").tokenize()).parse_program(), {})
    assert result == [14,13,11]

def test_advance_list_partial_application_take():
    result, env = run_program(Parser(Lexer("type -> (take -> 2)").tokenize()).parse_program(), {})
    assert result == "function"

def test_advanced_list_partal_application_inser():
    result, env = run_program(Parser(Lexer("type -> (insert -> 1 -> 12)").tokenize()).parse_program(), {})
    assert result == "function"

def test_advanced_list_builtins_errors_sort():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("sort -> [14,\"North\", \"central\"]").tokenize()).parse_program(), {})

def test_advanced_list_builtins_errors_concat():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("concat -> [14,13]").tokenize()).parse_program(), {})

def test_advanced_list_builtins_errors_take():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("take -> -1 -> [14]").tokenize()).parse_program(), {})

def test_advanced_list_builtins_errors_insert():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("insert -> 14 -> 16 -> [11,13]").tokenize()).parse_program(), {})

def test_advancedd_list_builtins_errors_remove_at():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("remove_at -> 14 ->[11,13]").tokenize()).parse_program(), {})#

def test_advanced_llis_builtins_errors_range():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("range -> true -> 14").tokenize()).parse_program(), {})

def test_advanced_list_builtins_errors_zip():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("zip -> 14 -> [13]").tokenize()).parse_program(), {})

def test_advanacde_list_builtins_errors_flat_map():
    with pytest.raises(Exception):
        run_program(Parser(Lexer("flat_map -> (fn(x){x}) -> [14]").tokenize()).parse_program(), {})

