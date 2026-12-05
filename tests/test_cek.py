#133/133 tests passed successfully
#Full test suite reran on 15.11.26 @10.43, all passed successfully

import math as maths
from src.lexer import Lexer
from src.parser import Parser
from src.evaluator import run_program
from src.machine import run_program_machine, step, Body, sine_velocity, velocity_to_steps, spawn_spec_timelines, advance_timeline, move_focus_forward, move_focus_backward, move_temporal_focus, next_live_branch, fail_focused_branch
from src.machine import BinOpR, BinOpDo, IfKont, CallArg, ApplyKont, LetKont, Discard, CheckpointKont, RewindKont
from src.machine import record_spec_event
from src.ast_nodes import BinOp, Number, Lambda
import pytest

def run(source):
    return run_program(Parser(Lexer(source).tokenize()).parse_program(), {})

def run_machine(source):
    return run_program_machine(Parser(Lexer(source).tokenize()).parse_program(), {})

#oracle tests (runs through both run and run_machine)

#Following tests ran on 2.11.26
#All successfully passed on 2.11.26 @ 00.02 am
def test_machine_precedence():
    source = " 11 + 13 * 14"
    assert run_machine(source)[0] == run(source)[0] == 193

def test_machine_if_true():
    source = "if 14 > 13 then 11 else 12"
    assert run_machine(source)[0] == run(source)[0] == 11

def test_machine_if_false():
    source =  "if 13>14 then 11 else 12"
    assert run_machine(source)[0] == run(source)[0] == 12

def test_machine_if_no_else():
    source = "if 13 > 14 then 11"
    assert run_machine(source)[0] == run(source)[0] == None

def test_machine_chained_lets():
    source= "let x = 14 \n let y = x * 13\n y - x"
    assert run_machine(source)[0] == run(source)[0] == 168

def test_machine_shadowing():
    source = "let x = 14\n let x= x + 11 \n x"
    assert run_machine(source)[0] == run(source)[0] == 25

def test_machine_named_fn_call():
    source = "fn add14(x){x+14} \n add14 -> 13"
    assert run_machine(source)[0] == run(source)[0] == 27

def test_machine_multistmt_body():
    source = "fn f(x){let y = x * 14\ny+11}\n f-> 13"
    assert run_machine(source)[0] == run(source)[0] == 193

def test_machine_closure_capture():
    source = "let a = 13\n fn f(x){x + a} \n f -> 14"
    assert run_machine(source)[0] == run(source)[0] == 27

def test_machine_recursion():
    source = "fn fact(n){if n == 0 then  1 else n * (fact -> (n-1))}\n fact -> 13"
    assert run_machine(source)[0] == run(source)[0] == 13 * 12 * 11 * 10 * 9 * 8 * 7 * 6 * 5 * 4 * 3 * 2 * 1

def test_machine_currying():
    source = "fn adder(x){fn(y){x+y}}\n(adder->14)->11"
    assert run_machine(source)[0] == run(source)[0] == 25

def test_machine_lambda():
    source = "let f = fn(x){x+14}\n f->13"
    assert run_machine(source)[0] == run(source)[0] == 27

def test_machine_let_bound_lambda_recursion():
    source = "let f = fn(n){if n == 0 then 1 else n * (f -> (n-1))} \n f ->11"
    assert run_machine(source)[0] == run(source)[0] == 11 * 10 * 9 * 8 * 7 * 6 * 5 * 4 * 3 * 2 * 1

def test_machine_pipeline():
    source= "13 |> fn(x){x+14}"
    assert run_machine(source)[0] == run(source)[0] == 27

def test_machine_comparisons():
    source = "13 == 13"
    assert run_machine(source)[0] == run(source)[0] == True
    source = "14 != 13"
    assert run_machine(source)[0] == run(source)[0] == True
    source = "14>13"
    assert run_machine(source)[0] == run(source)[0] == True
    source = "13<14"
    assert run_machine(source)[0] == run(source)[0] == True
    source = "14>= 14"
    assert run_machine(source)[0] == run(source)[0] == True
    source = "13<=13"
    assert run_machine(source)[0] == run(source)[0] == True
    source = "14 == 13"
    assert run_machine(source)[0] == run(source)[0] == False
    source = "13 !=13"
    assert run_machine(source)[0] == run(source)[0] == False
    source = "13>14"
    assert run_machine(source)[0] == run(source)[0] == False
    source = "14<13"
    assert run_machine(source)[0] == run(source)[0] == False
    source = "13 >=14"
    assert run_machine(source)[0] == run(source)[0] == False
    source = "14<=13"
    assert run_machine(source)[0] == run(source)[0] == False

def test_machine_undefined_var():
    with pytest.raises(Exception):
        run_machine("x + 14")
    with pytest.raises(Exception):
        run("x + 14")

def test_machine_div_by_0():
    with pytest.raises(Exception):
        run_machine("13/0")
    with pytest.raises(Exception):
        run("13/0")

def test_machine_call_non_function():
    with pytest.raises(Exception):
        run_machine("14->13")
    with pytest.raises(Exception):
        run("14->13")

#Following tests run on 7.11.26
#All tests successfully passed on 7.11.26 @18.45
def test_multiplication():
    source = "14 * -1"
    assert run_machine(source)[0] == run(source)[0]

def test_addition():
    source = "13 --14"
    assert run_machine(source)[0] == run(source)[0]

#Following tests run on 7.11.26
#All tests successfully passed on 7.11.26 @ 13.15
def test_print_value():
    source = "print -> 14"
    assert run_machine(source)[0] == run(source)[0]

def test_print_pipeline_function():
    source = "13 |> print|> fn(x){x + 11}"
    assert run_machine(source)[0] == run(source)[0]

def test_print_return_value_behaviour():
    source = "(print -> 14) + 11"
    assert run_machine(source)[0] == run(source)[0]

#Following test run on 7.11.26
#Test failed on 7.11.26 @13.15
#Error found in test function itself
#Test rerun on 7.11.26
#Test successfully passed on 7.11.26 @13.17
def test_print_inside_functions():
    source = "fn f(x){print ->x}\nf ->14"
    assert run_machine(source)[0] == run(source)[0]




#Oracle testing the fixed float feature
#Following tests run on 15.11.26
#All successfully passed on 15.11.26 @16.52
def test_machine_division_returns_float():
    source = "14/13"
    assert isinstance(run_machine(source)[0], float)
    assert run_machine(source)[0] == run(source)[0]

def test_machine_division_whole_result_is_float():
    source = "13/13"
    assert isinstance(run_machine(source)[0], float)
    assert run_machine(source)[0] == run(source)[0]

def test_machine_float_flows_through_let():
    source = "let x = 13/13\nx*14"
    assert isinstance(run_machine(source)[0], float)
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 14.0



#String tests
#Following tests run on 15.11.26
#All passed successfully on 15.11.26 @20.11
def test_machine_string_literal():
    source = "\"fourteen\""
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "fourteen"

def test_machine_string_string_concat():
    source = "\"fourteen\" + \"thirteen\""
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "fourteenthirteen"

def test_machine_string_number_concat():
    source = "\"fourteen\" + 13"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "fourteen13"

def test_machine_number_string_concat():
    source = "14 +\"thirteen\""
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "14thirteen"

def test_number_number_concat():
    source = "\"14\" + \"13\""
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "1413"

def test_number_number_addition():
    source = "14 + 13"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 27

def test_machine_string_let():
    source = "let s = \"fourteen\"\n s+ \"thirteen\""
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "fourteenthirteen"


#List tests
#Following tests run on 15.11.26 
#All successfully run on 15.11.26 @23.37
def test_machine_list_literal():
    source = "[11, 13]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [11, 13]

def test_machine_list_empty():
    source = "[]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] ==  []

def test_machine_heterogeneous():
    source = "[14, \"thirteen\", true]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [14, "thirteen", True]

def test_machine_nested():
    source = "[[11], [13], [14]]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [[11], [13], [14]]

def test_machine_nested_mixed():
    source = "[11, [13], [14], 12]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [11, [13], [14], 12]

def test_machine_list_env_elements():
    source = "let x = 14\n[x, x*13]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [14, 182]

def test_machine_let():
    source = "let xs = [11, 13]\nxs"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [11,13]



#Appending tests
#Following tests run on 16.11.26 
#All passed successfully on 16.11.26 @01.58
def test_machine_append_list():
    source = "[11] ++ [13]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [11,13]

def test_machine_append_mixed():
    source = "13 ++ \"14\" ++ true ++ [11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [13,"14", True, 11]

def test_machine_precedence():
    source = "[11] ++ 12 + 13"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [11, 25]



#Oracle tests on checkpoints & rewind
#Following tests run on 21.11.26
#All passed successfully on 21.11.26 @00.05
def test_machine_rewind_without_checkpoint():
    with pytest.raises(Exception):
        run_machine("rewind")

    with pytest.raises(Exception):
        run("rewind")

def test_machine_checkkpoint_limit():
    source = ""
    x = 0
    while x != 102:
        source = source + "checkpoint\n"
        x += 1
    with pytest.raises(Exception):
        run_machine(source)
    with pytest.raises(Exception):
        run(source)

#Following tests run on 21.11.26
#All tests failed on 21.11.26 @00.05
#Fixed broken if chain ordering in step in the src/machine
#Following tests rerun on 21.11.26 
#All tests failed on 21.11.26 @00.11
#Fixed trail lookup KeyError by switching to a try except block in the src/machine
#Following tests rerun on 21.11.26
#All passed successfully on 21.11.26 @00.19
def test_machine_checkpoint_preserves_bindings():
    source = "let x = 11\n checkpoint\nlet y = x * 13\n y"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 143

def test_machine_rewind_restores_binding():
    source = "let x = 11\n checkpoint\nlet x  = 13 \n rewind\n x"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 11

def test_machine_rewind_is_persistent():
    source = "let x= 11\ncheckpoint\nlet  x = 14\nlet y = 13\n rewind \nlet x = 16\n rewind\n x"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 11

def test_machine_checkpoint_inside_function():
    source = "fn f(x){checkpoint\nlet y = x * 13\ny}\nf->11"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 143



#Oracle tests on effect vocabulary
#Following tests run on 22.11.26
#All passed successfully on 22.11.26 @15.57
def test_machine_effect_dispatch():
    source = "dispatch!->\"y7\""
    assert run_machine(source)[0].name == run(source)[0].name
    assert run_machine(source)[0].args == run(source)[0].args
    assert run_machine(source)[0].name == "dispatch!"

def test_machine_effect_reroute():
    source = "reroute!->\"u7\""
    assert run_machine(source)[0].name == run(source)[0].name
    assert run_machine(source)[0].args == run(source)[0].args
    assert run_machine(source)[0].name == "reroute!"

def test_machine_effect_page():
    source = "page!->\"u7\""
    assert run_machine(source)[0].name == run(source)[0].name
    assert run_machine(source)[0].args == run(source)[0].args
    assert run_machine(source)[0].name == "page!"

def test_machine_effect_write():
    source = "write!->\"u7\""
    assert run_machine(source)[0].name == run(source)[0].name
    assert run_machine(source)[0].args == run(source)[0].args
    assert run_machine(source)[0].name == "write!"

def test_machine_commit_effect_single():
    source = "commit! -> (page! -> \"team\")"
    assert run_machine(source)[0].name == run(source)[0].name
    assert run_machine(source)[0].args == run(source)[0].args

def test_machine_commit_effect_list():
    source = "commit! -> [page! -> \"a\",dispatch! -> \"u7\"]"
    assert run_machine(source)[0][0].name== run(source)[0][0].name
    assert run_machine(source)[0][1].name == run(source)[0][1].name


#Oracle tests on dot
#Following tests run on 22.11.26
#All passed successfully on 22.11.26 @21.22
def test_machine_dot_list():
    source = "[13,14].print"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] ==[13,14]


def test_machine_dot_rejected_number():
    source = "13.print"
    with pytest.raises(Exception):
        run_machine(source)[0]
    with pytest.raises(Exception):
        run(source)[0]

def test_machine_dot_rejected_string():
    source = "\"13\".print"
    with pytest.raises(Exception):
        run_machine(source)[0]
    with pytest.raises(Exception):
        run(source)[0]

def test_machine_dot_bool_rejected():
    source = "true.print"
    with pytest.raises(Exception):
        run_machine(source)[0]
    with pytest.raises(Exception):
        run(source)[0]

def test_machine_dot_function():
    source = "let f = fn(x){x}\n f.print"
    assert run_machine(source)[0] is not None
    assert run(source)[0] is not None



#Oracle tests on map & filter
#Following tests run on 23.11.26
#All passed successfully on 23.11.26 @00.56
def test_machine_map_basic():
    source = "fn(x){x* 11}.map  -> [14,13]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [154, 143]

def test_machine_filter_basic():
    source = "fn(x){x>13}.filter -> [11,14,13]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [14]

def test_machine_map_partial_trace():
    source = "fn(x){x}.map"
    assert run_machine(source)[0].name == run(source)[0].name
    assert len(run_machine(source)[0].args) == len(run(source)[0].args)

#Oracle tests on simple maths functions
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @20.03
def test_floor_equivalent():
    source = "floor -> 13.11"
    assert run_machine(source)[0] == run(source)[0]

def test_min_equivalent():
    source = "min -> 13 -> 143"
    assert run_machine(source)[0] == run(source)[0]

def test_max_equivalent():
    source = "max -> 14 -> 13"
    assert run_machine(source)[0] == run(source)[0]

def test_mod_equivalent():
    source = "mod -> 14 ->13"
    assert run_machine(source)[0] == run(source)[0]


#oracle tests on **, //. %
#Following tests run on 29.11.26 
#All passed successfully on 29.11.26 @21.39
def test_power_operator():
    source = "14 ** 11 + 13 ** 0.12 * -8**-11"
    assert run_machine(source)[0] == run(source)[0]

def test_floordiv_operator():
    source = "14/11 + -13//12"
    assert run_machine(source)[0] == run(source)[0]

def test_floordiv_failure():
    source = "13//0"
    with pytest.raises(Exception):
        run_machine(source)
    with pytest.raises(Exception):
        run(source)   

def test_remainder():
    source = "14 % 13 + 11 % 12"
    assert run_machine(source)[0] == run(source)[0]

def test_remainder_operator_failure():
    source= "14%0"
    with pytest.raises(Exception):
        run_machine(source)
    with pytest.raises(Exception):
        run(source)


#Oracle tessts on simple string builtins
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @23.29
def test_upper_oracle():
    source = "upper -> \"aB;13c\""
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "AB;13C"

def test_lower_oracle():
    source = "lower ->  \"aB;13c\""
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "ab;13c"

def test_split_oracle():
    source = "split -> \",\" -> \"a,b\""
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == ["a", "b"]

def test_join_oracle():
    source = "join -> \",\" ->[\"a\", \"b\"]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == "a,b"

#oracle tests on simple list builtins
#Following tests run on 30.11.26
#All passed successfully on 30.11.26 @01.28
def test_len_oracle():
    source = "len -> [14,13,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 3

def test_reverse_oracle():
    source = "reverse -> [14, 13,12,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [11,12,13,14]

def test_head_oracle():
    source= "head -> [14,13,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 14

def test_tail_oracle():
    source= "tail -> [14,13,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [13,11]

def test_last_oracle():
    source = "last -> [14,13,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 11

def test_init_oracle():
    source = "init -> [14,13,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [14,13]

def test_get_oracle():
    source = "get -> -1 -> [14,13,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 11

def test_sum_oracle():
    source = "sum -> [14,13,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == 38

def test_set_oracle():
    source = "set -> [14,14,14,13,13,11]"
    assert run_machine(source)[0] == run(source)[0]
    assert run_machine(source)[0] == [14,13,11]









#Step tests (run only through the machine)

#Following tests ran on 2.11.26
#All tests successfully passed on 2.11.26 @ 00.02 am


def test_step_literal_becomes_value():
    (control, env, kont) = step(Number(14,0,0), {}, [])
    assert control == 14
    assert not kont

def test_step_value_empty_kont_halts():
    state = step(14, {}, [])
    assert state[0] == "halt"
    assert state[1] == 14

def test_step_binopdo_applies_op():
    (control, env, kont) = step(13, {}, [BinOpDo("+", 13)])
    assert control == 26
    assert not kont

def test_step_ifkont_picks_them():
    frame = IfKont(Number(11,0,0), Number(12,0,0), {})
    (control, env, kont) = step(True, {}, [frame])
    assert control.value == 11

def test_step_if_kont_picks_else():
    frame = IfKont(Number(11,0,0), Number(12,0,0), {})
    (control, env, kont) = step(False, {}, [frame])
    assert control.value== 12

#Following tests re-run on 8.11.26
#Test failed on 8.11.26 @20.38
#Test updated to reflect new CEK x RPN hybrid architecture, as failure was due it testing a no loger existing feature
#Test reran on 8.11.26
#Test passed successfully @20.45
def test_step_binop_pushes_right_frame():
    node = BinOp("+", Number(1,0,0), Lambda("x", [], 0, 0), 0,0)
    control, env, kont = step(node, {}, [])
    assert control.value == 1
    assert isinstance(kont[0], BinOpR)
    assert kont[0].op == "+"
    assert isinstance(kont[0].rightExpr, Lambda)

#Following tests run on 8.11.26
#All successfully passed on 8.11.26 @20.45
def test_step_arith_uses_rpn():
    node = BinOp("+", Number(1,0,0), Number(2,0,0), 0,0)
    control, env, kont = step(node, {}, [])
    assert control == 3
    assert not kont




#Machine only tests on speculation
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @13.03
def test_spec_literal_tie_prefers_first_branch():
    result, env = run_program_machine(Parser(Lexer("spec{first{14}, second{13}}").tokenize()).parse_program(), {})
    assert result == 14

def test_spec_shorter_second_branch_can_win():
    result, env = run_program_machine(Parser(Lexer("spec {slow{let x = 14 + 13}, fast{11}}").tokenize()).parse_program(), {})
    assert result == 11

def test_spec_failed_branch_is_isolated():
    result, env = run_program_machine(Parser(Lexer("spec {bad{14/0}, good{13/11}}").tokenize()).parse_program(), {})
    assert result == 13/11 #no excpetion, as branch is isolated

def test_spec_all_failed_branches_does_raise_exception():
    with pytest.raises(Exception):
        run_program_machine(Parser(Lexer("spec{bad {14/0}, other_bad {13/0}}").tokenize()).parse_program(), {})

def test_spec_nested_spec_fails():
    with pytest.raises(Exception):
        run_program_machine(Parser(Lexer("spec{outer{spec{inner{13}}}}").tokenize()).parse_program(), {})

def test_spec_plain_let_binds_winner():
    result, env = run_program_machine(Parser(Lexer("let x = spec{first{13}, second{14}}\nx").tokenize()).parse_program(), {})
    assert result == 13

def test_spec_inside_arithmetic_expression():
    result, env = run_program_machine(Parser(Lexer("spec{first{13}, second{14}}+11").tokenize()).parse_program(), {})
    assert result == 24

def test_spec_report_contains_won_failed_prune():
    result, env = run_program_machine(Parser(Lexer("let x.report = spec {bad{14/0}, good{11}, slow{let y = 14\ny}}\nx").tokenize()).parse_program(), {})
    assert result == [["bad", "failed", "division by 0 error"], ["good", "won", 11], ["slow", "pruned", None]]

def test_spec_effects_only_winner_commits(capsys):
    result, env = run_program_machine(Parser(Lexer("spec {loser{commit! -> (page! -> \"loser\")\nlet x = 14 + 14 \nx}, winner{commit! -> (page!-> \"winner\")}}").tokenize()).parse_program(), {})
    out = capsys.readouterr().out
    assert out.count("winner") == 1
    assert "loser" not in out

def test_spec_branch_lets_do_not_escape():
    with pytest.raises(Exception):
        run_program_machine(Parser(Lexer("spec {only{let x = 14\n x }}\nx").tokenize()).parse_program(), {})



#CEK test on sine wave scheduling
#Following tests run on 4.12.26
#All passed successfully on 4.12.26 @00.13
def test_sine_wave_velocity_starts_at_forward_drift():
    assert sine_velocity(0) == pytest.approx(0.14)

def test_sine_velocity_positive_peak():
    assert sine_velocity(4) == pytest.approx(1.14)

def test_sine_velocity_negative_peak():
    assert sine_velocity(12) == pytest.approx(-0.86)

def test_sine_velocity_phase_shifts_wave():
    assert sine_velocity(0, phase = maths.pi/2) == pytest.approx(1.14)

def test_sine_velocity_amplitude_scales_wave_and_drift():
    assert sine_velocity(4,amplitude =13) == pytest.approx(14.82)

def test_velocity_to_steps_positive_fraction():
    assert velocity_to_steps(1.4, 0) == (1, pytest.approx(0.4))

def test_velocity_to_steps_negative_fraction():
    assert velocity_to_steps(-1.3, 0) == (-1, pytest.approx(-0.3))

def test_velocity_to_steps_exact_positive_integer():
    assert velocity_to_steps(13,0) == (13,0)

def test_velocity_to_steps_exact_negative_integer():
    assert velocity_to_steps(-11,0) == (-11,0)

def test_velocity_to_stpes_accumulates_carry():
    assert velocity_to_steps(1.14,1.11) == (2, pytest.approx(0.25))

def test_velocity_to_steps_opposing_signs_cancel():
    assert velocity_to_steps(1.3,-1.1) == (0, pytest.approx(0.2))


#CEK tests (machine only) on speculative timelines
#Following tests run on 4.12.26
#All passed successfully on 4.12.26 @21.54
def test_spawn_spec_timelines_adds_temporal_metadata():
    ast = Parser(Lexer("spec{first{14}, second {13}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    for entry in timelines:
        assert entry["focus"] == 0
        assert entry["frontier"] == 0
        assert entry["parent"] == None
        assert entry["children"] == []
        assert entry["depth"] == 0
        assert entry["status"]=="running"
        
#Following tests run on 4.12.26
#All tests failed on 4.12.26 @21.54
#Tuple error in assertion
#Following tests rerun on 4.12.26
#All passed successfully on 4.12.26 @21.57
def test_spawn_spec_timeline_trace_starts_at_frontier():
    ast = Parser(Lexer("spec{first{14}, second{14}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    for entry in timelines:
        assert entry["trace"] == [entry["state"]]

#CEK only tests on scheduler
#(these only use parser, but are not in the parser file as they use spawn_spec_timeline which is a machine function)
#Following tests run on 5.12.26
#All passed successfully on 5.12.26 @14.37
def test_advance_timeline_extends_trace_and_frontier():
    ast = Parser(Lexer("spec{only{14}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    entry= timelines[0]
    advance_timeline(entry)
    assert entry["focus"] ==1
    assert entry["frontier"] == 1
    assert len(entry["trace"]) == 2
    assert entry["state"] == entry["trace"][len(entry["trace"])-1]

def test_move_focus_backward_preserves_frontier_and_trace():
    ast = Parser(Lexer("spec{only{14}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    entry = timelines[0]
    advance_timeline(entry)
    advance_timeline(entry)
    move_focus_backward(entry, 1)
    assert entry["focus"] == 1
    assert entry["frontier"] ==2
    assert len(entry["trace"]) == 3

def test_move_focus_backward_clamps_at_spec_origin():
    ast = Parser(Lexer("spec{only{14}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0],{})
    entry = timelines[0]
    advance_timeline(entry)
    move_focus_backward(entry, 14)
    assert entry["focus"] == 0
    assert entry["frontier"] == 1
    assert len(entry["trace"]) == 2

def test_move_focus_forward_reuses_retained_trace():
    ast = Parser(Lexer("spec{ony{13}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    entry = timelines[0]
    advance_timeline(entry)
    advance_timeline(entry)
    move_focus_backward(entry, 2)
    move_focus_forward(entry, 1)
    assert entry["focus"] == 1
    assert entry["frontier"] == 2
    assert len(entry["trace"]) == 3

def test_move_focus_forward__extends_at_frontier():
    ast = Parser(Lexer("spec{only{11}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    entry = timelines[0]
    advance_timeline(entry)
    move_focus_forward(entry, 1)
    assert entry["focus"] == 2
    assert entry["frontier"] == 2
    assert len(entry["trace"]) == 3

def test_move_temporal_focus_zero_pauses():
    ast = Parser(Lexer("spec{only{14}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    entry = timelines[0]
    advance_timeline(entry)
    observed = move_temporal_focus(entry, 0)
    assert entry["focus"] == 1
    assert entry["frontier"] == 1
    assert len(entry["trace"]) == 2
    assert observed == entry["trace"][entry["focus"]]

def test_move_temporal_focus_negative_rewinds():
    ast = Parser(Lexer("spec{only{14}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    entry = timelines[0]
    advance_timeline(entry)
    advance_timeline(entry)
    move_temporal_focus(entry, -1)

    assert entry["focus"] == 1
    assert entry["frontier"] ==  2
    assert len(entry["trace"]) == 3

def test_next_live_branch_round_robin_wraps():
    assert next_live_branch([0,1,2], 2) == 0

def test_fail_focused_branch_marks_failure_and_switches():
    ast = Parser(Lexer("spec{first{14}, second{11}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    active = [0,1]
    next_focus = fail_focused_branch(timelines, active, 0, Exception(f"boom"))
    assert timelines[0]["status"] == "failed"
    assert timelines[0]["detail"] == "boom"
    assert active== [1]
    assert next_focus == 1

def test_spec_shorter_second_branch_can_win():
    result, env = run_program_machine(Parser(Lexer("spec{slow{let x = 14 + 13\n let y = x + 11\ny}, fast{11}}").tokenize()).parse_program(), {})
    assert result == 11

def test_next_liove_branch_after_ccurent_removal():
    assert next_live_branch([1,2], 0) == 1



#CEK machine only tests on record spec events
#Following tests run on 5.12.26
#All passed successfully on 5.12.26 @17.43
def test_record_spec_event_uses_plain_data_shape():
    events =[]
    event = record_spec_event(events, "tick", 14, 1.13, 1, 0, "first", 2)
    assert events == [event]
    assert event["kind"] == "tick"
    assert event["tick"] == 14
    assert event["wave"] == 1.13
    assert event["direction"] ==1
    assert event["focus"] == 0
    assert event["label"] == "first"
    assert event["detail"] == 2

def test_spec_events_winner_is_recorded_and_exposed():
    results, env = run_program_machine(Parser(Lexer("spec{first{14}, second{13}}").tokenize()).parse_program(), {})
    events = env["<spec_events>"]
    found_tick = False
    for event in events:
        if event["kind"] == "tick":
            found_tick = True

    final_event = events[len(events) - 1]
    assert results == 14
    assert found_tick == True
    assert final_event["kind"] == "winner"
    assert final_event["label"] == "first"

def test_spec_events_positve_phase_shift_is_recorded():
    results, env = run_program_machine(Parser(Lexer("spec{slow{let x = 14 + 13\n let y = x + 11\n y},fast{11}}").tokenize()).parse_program(), {})
    events = env["<spec_events>"]
    found_switch = False
    for event in events:
        if event["kind"] == "switch" and event["label"] == "fast" and event["detail"] == "slow":
            found_switch = True
    assert results == 11
    assert found_switch == True

def test_spec_events_failure_and_immediate_switch_are_recorded():
    results, env = run_program_machine(Parser(Lexer("spec{bad{14/0}, good{13/11}}").tokenize()).parse_program(), {})
    events = env["<spec_events>"]
    found_immediate_pair = False
    for position in range(0, len(events) - 1):
        failure_event = events[position]
        switch_event = events[position + 1]
        if failure_event["kind"] == "failure" and failure_event["label"] == "bad" and failure_event["detail"] == "division by 0 error" and switch_event["kind"] == "switch" and switch_event["label"] == "good" and switch_event["detail"] == "bad":
            found_immediate_pair = True
    assert found_immediate_pair == True

def test_spec_events_survive_total_failure():
    with pytest.raises(Exception) as e:
        run_program_machine(Parser(Lexer("spec{bad{14/0}, other_bad{13/0}, other_other_bad{11/0}}").tokenize()).parse_program(), {})
    events = e.value.spec_events
    found_bad = False
    found_other_bad = False
    found_other_other_bad = False
    for event in events:
        if event["kind"] =="failure" and event["label"] == "bad":
            found_bad = True
        if event["kind"] == "failure" and event["label"] == "other_bad":
            found_other_bad = True
        if event["kind"] == "failure" and event["label"] == "other_other_bad":
            found_other_other_bad = True
    assert found_bad == True
    assert found_other_bad == True
    assert found_other_other_bad == True

#CEK machine only tests on record spec events (updates)
#Following tests run on 5.12.26
#All passed successfully on 5.12.26 @20.02
def test_record_spec_event_uses_plain_data_shape_updated():
    events =[]
    event = record_spec_event(events, "tick", 14, 1.13, 1, 0, "first", 2,4,14)
    assert events == [event]
    assert event["kind"] == "tick"
    assert event["tick"] == 14
    assert event["wave"] == 1.13
    assert event["direction"] ==1
    assert event["focus"] == 0
    assert event["label"] == "first"
    assert event["detail"] == 2
    assert event["position"] == 4
    assert event["frontier"] == 14

def test_spec_events_include_every_branch_lane():
    result, env = run_program_machine(Parser(Lexer("spec{first{14}, second{13}}").tokenize()).parse_program(), {})
    events = env["<spec_events>"]
    branch_events = []
    labels = []
    for event in events:
        if event["kind"] == "branch":
            branch_events.append(event)
            labels.append(event["label"])
    assert len(branch_events) == 2
    assert labels == ["first", "second"]
    for event in branch_events:
        assert event["position"] ==0
        assert event["frontier"] == 0


#CEK Machine only tests on wave-overide
#Following tests run on 5.12.26
#All passed successfully on 5.12.26 @20.21
def test_custom_wave_parameters_reach_spec_scheduler():
    wave_settings= {
        "amplitude": 0.5,
        "frequency":maths.pi/2,
        "phase": maths.pi/2    
    }
    result, env= run_program_machine(Parser(Lexer("spec{only{14}}").tokenize()).parse_program(), {}, wave_settings)
    events = env["<spec_events>"]
    tick_events = []
    for event in events:
        if event["kind"] == "tick":
            tick_events.append(event)
    assert len(tick_events)>=2
    assert tick_events[0]["wave"] == pytest.approx(0.57)
    assert tick_events[1]["wave"] == pytest.approx(0.07)