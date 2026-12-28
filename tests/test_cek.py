#70/70 tests passed successfully
#Full test suite reran on 15.11.26 @10.43, all passed successfully

import math as maths
from src.lexer import Lexer
from src.parser import Parser
from src.evaluator import run_program
from src.machine import run_program_machine, step, Body, sine_velocity, velocity_to_steps, spawn_spec_timelines, advance_timeline, move_focus_forward, move_focus_backward, move_temporal_focus, next_live_branch, fail_focused_branch, ADTKont, MatchKont
from src.machine import BinOpR, BinOpDo, IfKont, CallArg, ApplyKont, LetKont, Discard, CheckpointKont, RewindKont
from src.machine import record_spec_event, TupleKont
from src.ast_nodes import BinOp, Number, Lambda
import pytest
from pathlib import Path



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


#CEK machine regression test (suggested by reviwer)
#Following tests run on 12.12.26
#All tests failed on 12.12.26 @22.01
#Reviwer flagged issue, issue confirmed through test
#Fixed discard statement in machine.py, so commit hidden effects are passed forwards
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @10.17
def test_spec_winner_multiple_commits_print_in_order(capsys):
    result, env = run_program_machine(Parser(Lexer("spec{winner{commit! -> (page! -> \"first\")\n commit! -> (dispatch! ->\"second\")}}").tokenize()).parse_program(), {})
    out = capsys.readouterr().out
    first_position = out.find("first")
    second_position = out.find("second")
    assert out.count("first") == 1
    assert out.count("second") == 1
    assert first_position >= 0
    assert second_position >=0
    assert first_position < second_position


#CEK machine stall test (suggested by reviewer)
#Following tests run on 13.12.26
#All passed successfully on 13.12.26@10.53
def test_spec_wave_stall_raises_error():
    with pytest.raises(Exception, match = "no speculative progress") as excinfo:
        wave_settings = {"amplitude":0, "stall_limit": 3}
        run_program_machine(Parser(Lexer("spec{only{let x = 14 + 13\n x}}").tokenize()).parse_program(), {}, wave_settings)
    events = excinfo.value.spec_events
    assert events != []
    assert events[-1]["kind"] == "stall"

#CEK machine tests on effect implementation
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @19.57
def test_machine_path_type():
    result, env = run_program_machine(Parser(Lexer("type -> (@path -> \"out.txt\")").tokenize()).parse_program(), {})
    assert result == "path"

def test_machine_write_description(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result, env = run_program_machine(Parser(Lexer("write! -> (@path -> \"out.txt\") -> \"hello\"").tokenize()).parse_program(), {})
    assert result.name == "write!"
    assert str(result.args[0]) == "out.txt"
    assert result.args[1] == "hello"
    assert not (tmp_path / "out.txt").exists()

def test_spec_winner_only_file_writes_commits(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    result, env = run_program_machine(Parser(Lexer("spec{loser{commit! -> (write! -> (@path -> \"loser.txt\") -> \"loser\")\n14/0}, winner{commit! -> (write!->(@path ->\"winner.txt\") ->\"winner\")}}").tokenize()).parse_program(), {})
    out = capsys.readouterr().out
    assert (tmp_path/"winner.txt").read_text(encoding="utf-8") == "winner"
    assert not (tmp_path/"loser.txt").exists()
    assert "winner.txt" in out
    assert "loser.txt" not in out


#CEK machine tests on playground integration of effect implementation
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @22.42
def test_machine_deferred_commit_does_not_write(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result, env = run_program_machine(Parser(Lexer("commit! -> (write! -> (@path -> \"out.txt\") -> \"hello\")").tokenize()).parse_program(), {}, perform = False)
    assert result.name == "write!"
    assert len(env["<effects>"]) == 1
    assert not (tmp_path / "out.txt").exists()

def test_machine_deferred_spec_preserves_winner_effect(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result, env = run_program_machine(Parser(Lexer("spec{loser{commit! -> (write! -> (@path -> \"loser.txt\")->\"loser\")\n14/0}, winner{commit! -> (write! -> (@path -> \"winner.txt\") -> \"winner\")}}").tokenize()).parse_program(), {}, perform = False)
    assert not (tmp_path/"winner.txt").exists()
    assert not (tmp_path/"loser.txt").exists()
    assert len(env["<effects>"]) == 1
    assert str(env["<effects>"][0].args[0]) == "winner.txt"



#CEK machine tests on bridge closure example
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @23.55
def test_bridge_closure_scenario_end_to_end(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    result, env = run_program_machine(Parser(Lexer((Path(__file__).resolve().parents[1] / "examples" / "bridge_closure_what_if.tau").read_text(encoding ="utf-8")).tokenize()).parse_program(), {})
    assert result == "bridge closure committed"
    assert (tmp_path/"closure-plan.txt").read_text(encoding="utf-8") == "central bridge closed; traffic rerouted to north road"
    assert capsys.readouterr().out.strip().splitlines() == [
        'action close!("central bridge")',
        'action reroute!("traffic to north road")',
        'action write!(@path("closure-plan.txt"), "central bridge closed; traffic rerouted to north road")'
    ]


#CEK Machine only tests on ADT and matching
#Following tests run on 19.12.26
#All passed successfully on 19.12.26
def test_step_constructor_pushes_adt_frame():
    (control, env, kont) = step(Parser(Lexer("#Success(14,13)").tokenize()).parse_program()[0], {}, [])
    assert control.value == 14
    assert isinstance(kont[0], ADTKont)
    assert kont[0].tag == "Success"
    assert len(kont[0].restExprs) == 1

def test_step_match_pushes_match_frame():
    (control, env, kont) = step(Parser(Lexer("match outcome{#Unknown{14}, _{13}}").tokenize()).parse_program()[0], {}, [])
    assert control.name == "outcome"
    assert isinstance(kont[0], MatchKont)
    assert len(kont[0].arms) == 2

def test_machine_spec_outcome_destructured_by_match():
    result, env = run_program_machine(Parser(Lexer("let outcome = spec{bad{14/0}, good{#Success(\"closed\", 14)}}\nmatch outcome{#Success(message, _){message}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    assert result == "closed"

def test_machine_match_arm_commits_scenario_action(capsys):
    result, env = run_program_machine(Parser(Lexer("let outcome = spec{bad{14/0}, good{#Success(\"closed\",14)}}\nmatch outcome{#Success(message, _){commit! -> (page! -> message)}, _{commit! -> (page! -> \"fallback\")}}").tokenize()).parse_program(), {})
    out = capsys.readouterr().out
    assert out.count("closed") == 1
    assert "fallback" not in out


#CEK machine tests on additional ADT tuples
#Following tests run on 21.12.26
#All passed successfully on 21.12.26 @01.35
def test_step_tuple_pushes_tuple_frame():
    (control, env, kont)  = step(Parser(Lexer("(14,13)").tokenize()).parse_program()[0], {}, [])
    assert control.value == 14
    assert isinstance(kont[0], TupleKont)
    assert len(kont[0].restExprs) == 1

def test_machine_spec_tuple_outcome_destructured():
    result, env = run_program_machine(Parser(Lexer("let outcome = spec{bad{14/0}, good{(14,13)}}\nmatch outcome{(x,y){x+y},_{11}}").tokenize()).parse_program(), {})
    assert result == 27


#CEK machine only tests on Let dropping spec metadata error (confirming the fix works properly)
#Following tests run on 21.12.26
#All passed successfully on 21.12.26 @03.21
def test_let_spec_preserves_winner_events():
    result, env = run_program_machine(Parser(Lexer("let outcome= spec{bad{14/0}, good{13}}\noutcome").tokenize()).parse_program(), {})
    assert result == 13
    assert any (event["kind"] == "winner" and event["label"] == "good" for event in env["<spec_events>"])



#CEK machine only tests on advanced string builtins
#Following tests run on 23.12.26
#All passed successfully on 23.12.26 @21.56
def test_machine_advanced_string_builtins_repeat():
    result, env = run_program_machine(Parser(Lexer("replace -> \"north\" -> \"south\" -> \"traffic to north road\"").tokenize()).parse_program(), {})
    assert result == "traffic to south road"

def test_machine_advanced_string_builtins_capitalise():
    result, env = run_program_machine(Parser(Lexer("capitalise -> \"hElLo\"").tokenize()).parse_program(), {})
    assert result == "Hello"


#CEK machine only tests on advanced string builtins
#Following tests run on 27.12.26
#All passed successfully on 27.12.26 @20.08
def test_machine_advanced_Maths_builtins_clamp():
    result, env = run_program_machine(Parser(Lexer("clamp -> 11 -> 14 -> 8").tokenize()).parse_program(), {})
    assert result == 11

def test_machine_adavnced_maths_builtins_acot():
    result, env = run_program_machine(Parser(Lexer("acot -> 0").tokenize()).parse_program(), {})
    assert result == pytest.approx(maths.pi/2)


#CEK machine only tests on the reviewer flagged bug of MatchKont
#Following tests run on 27.12.26
#All tests passed successfully on 27.12.26 @20.48
def test_machine_match_spec_preserves_contest_metadata():
    result, env = run_program_machine(Parser(Lexer("match spec{bad{14/0}, good{#Success(\"closed\", 14)}}{#Success(message, _){message}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    assert result == "closed"
    assert "<contest>" in env
    assert "<spec_events>" in env
    assert env["<contest>"][0][0] == "bad"
    assert env["<contest>"][0][1] == "failed"
    assert env["<contest>"][1][0] == "good"
    assert env["<contest>"][1][1] == "won"
    assert any(event["kind"] == "winner" and event["label"] == "good" for event in env["<spec_events>"])



#CEK machine only tests on advanced list builtins
#Following tests run on 28.12.26 
#All passed successfully on 28.12.26 @01.20
def test_machine_advanced_list_builtins_zip():
    result, env = run_program_machine(Parser(Lexer("zip -> [14,13,11] -> [\"north\", \"central\"]").tokenize()).parse_program(), {})
    assert result == [[14,"north"],[13,"central"]]

def test_machine_advanced_list_builtins_parittion():
    result, env = run_program_machine(Parser(Lexer("partition -> (fn(x){x>13}) -> [14,11,13,16]").tokenize()).parse_program(), {})
    assert result == [[14,16],[11,13]]

