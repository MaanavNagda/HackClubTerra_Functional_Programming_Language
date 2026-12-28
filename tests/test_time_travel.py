#40/40 tests passed successfully

import math as maths
from src.lexer import Lexer
from src.parser import Parser
from src.evaluator import run_program
from src.machine import BinOpR, BinOpDo, IfKont, CallArg, ApplyKont, LetKont, Discard, run_stepped, step, format_state, Body, RewindKont, CheckpointKont, velocity_to_steps, spawn_spec_timelines
from src.ast_nodes import BinOp, Number
from src.rpn import eval_rpn
import pytest
from pathlib import Path

#Following tests ran on 15.11.26
#All passed successfully on 15.11.26 @14.51
def test_trace_starts_and_ends():
    ast = Parser(Lexer("let x = 14 + 13\nx*11").tokenize()).parse_program()
    trace = run_stepped(ast, {})
    assert len(trace) >=2
    #Initial state: (control, env, kont), with and empty kont
    assert isinstance(trace[0][0], Body) and trace[0][2] == []
    #final state is the halt tuple ("halt", value, env)
    assert trace[-1][0] == "halt"

def test_every_step_matches():
    ast = Parser(Lexer("let x = 14 + 13\nx* 11").tokenize()).parse_program()
    trace = run_stepped(ast, {})
    for i in range(0, len(trace) -1):
        assert step(trace[i][0], trace[i][1], trace[i][2]) == trace[i+1]

def test_trace_is_deterministic():
    ast = Parser(Lexer("14 + 13 * 11").tokenize()).parse_program()
    t1 = [format_state(s) for s in run_stepped(ast, {})]
    t2 = [format_state(s) for s in run_stepped(ast, {})]
    assert t1 == t2
    #compare FORMATTED strings, not raw tuples because of closure objects
    #drifter by identity across runs even when behaviour is identical

def test_rewind_resume():
    #This is THE main time travel test, that any past state resumes into the indetical future
    ast = Parser(Lexer("let x = 14 + 13\nlet y = x* 11\n x + y").tokenize()).parse_program()
    trace = run_stepped(ast, {})
    k = len(trace) // 2
    s = trace[k]
    suffix = []
    while s[0] != "halt":
        s = step(s[0], s[1], s[2])
        suffix.append(s)
    #resumed feature must equal the recorded future
    #compare formatted, so env/closure identity cannot produce false failures
    assert [format_state(s) for s in suffix] == [format_state(s) for s in trace[k+1:]]

def test_format_state_never_crashes():
    #rich program: let + fn + if + pipeline, so that every frame or node type appears for full testing
    ast = Parser(Lexer(open("examples/numbers.tau").read()).tokenize()).parse_program()
    trace = run_stepped(ast, {})
    for s in trace:
        out = format_state(s)  #this must not raise
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])


#Test on strings
#Following tests run on 15.11.26
#All passed successfully on 15.11.26 @20.12
def test_string_trace_formats():
    ast = Parser(Lexer("\"fourteen\" + \"thirteen\"").tokenize()).parse_program()
    trace = run_stepped(ast, {})
    for s in trace:
        out= format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert "\"fourteenthirteen\"" in format_state(trace[-1])
    assert any("\"fourteen\"" in format_state(x) for x in trace) and any("\"thirteen\"" in format_state(x) for x in trace)


#Tests on lists
#Following tests run on 15.11.26
#All passed successfully on 15.11.26 @23.37
def test_list_trace_formats():
    ast = Parser(Lexer("[11, \"13\"]").tokenize()).parse_program()
    trace = run_stepped(ast, {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out 
    assert "result:" in format_state(trace[-1])
    assert any("ListKont" in format_state(x) for x in trace)
    assert "[11, \"13\"]" in format_state(trace[-1])


#Tests on checkpoints & rewinds
#Following tests run on 21.11.26
#All tests passed successfully on 21.11.26 @00.05    
def test_checkpoint_frame_formats():
    frame = CheckpointKont(restStmts = [Number(11,0,0)])
    state = (None, {}, [frame])
    out = format_state(state)
    assert "CheckpointKont(1 left)" in out

def test_rewind_frame_formats():
    frame = RewindKont(restStmts = [Number(11,0,0)])
    state = (None, {}, [frame])
    out = format_state(state)
    assert "RewindKont(1 left)" in out

#Following tests run on 21.11.26
#All tests failed on 21.11.26 @00.05
#Fixed broken if chain ordering in step in the src/machine
#Following tests rerun on 21.11.26
#All tests failed on 21.11.26 @00.11
#Fioxed trail lookup KeyError by switching to a try excpet block in src/machine
#Following tests rerun on 21.11.26
#All passed successfully on 21.11.26 @00.19
def test_checkpoint_rewind_trace_formats():
    ast = Parser(Lexer("let  x = 11\n checkpoint\n let x = 13 \nrewind\n").tokenize()).parse_program()
    trace = run_stepped(ast, {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert any("CheckpointKont" in format_state(x) for x in trace)
    assert any("RewindKont" in format_state(x) for x in trace)    


#Time travel tests on efect vocabulary
#Following tests run on 22.11.26
#All passed successfully on 22.11.26 @15.57
def test_effect_trace_formats():
    ast = Parser(Lexer("page!->\"team\"").tokenize()).parse_program()
    trace = run_stepped(ast, {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert any("page!(\"team\")" in format_state(x) for x in trace)



#Time travel tests on dot
#Following tests run on 22.11.26
#All tests failed on 22.11.26 @21.22
#Fixed last assertion
#Following tests rerun on 22.11.26
#All tests failed on 22.11.26 @21.27
#Refixed last assertion
#Following tests rerun(3) on 22.11.26
#All passed successfully on 22.11.26 @21.30
def test_dot_trace_formats():
    ast = Parser(Lexer("[13,14].print").tokenize()).parse_program()
    trace = run_stepped(ast, {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert any("print -> <dot> -> [13, 14]" in format_state(x) for x in trace)



#Time travel tests on map and filter
#Following tests run on 23.11.26
#All passed successfully on 23.11.26 @00.56
def test_map_trace_formats():
    trace = run_stepped(Parser(Lexer("fn(x){x + 14}.map -> [11,13]").tokenize()).parse_program(), {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out 
    assert "result:" in format_state(trace[-1])
    assert any("partial:map/1" in format_state(x) for x in trace)




#Time Travel tests on speculation
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @13.03
def test_spec_trace_formats():
    trace = run_stepped(Parser(Lexer("spec{first{14}, second{13}}").tokenize()).parse_program(), {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert any("spec{" in format_state(x) for x in trace)
    assert "result:14" in format_state(trace[-1])

def test_spec_trace_is_deterministic():
    trace1 = run_stepped(Parser(Lexer("spec{first{13}, second{14}}").tokenize()).parse_program(), {})
    for s in trace1:
        out1 = format_state(s)
        assert "control:" in out1 and "env:" in out1 and "kont:" in out1
    assert "result:" in format_state(trace1[-1])
    trace2 = run_stepped(Parser(Lexer("spec{first{13}, second{14}}").tokenize()).parse_program(), {})
    for s in trace2:
        out2 = format_state(s)
        assert "control:" in out2 and "env:" in out2 and "kont:" in out2
    assert "result:" in format_state(trace2[-1])
    formatted1 = []
    formatted2= []
    for s in trace1:
        formatted1.append(format_state(s))
    for s in trace2:
        formatted2.append(format_state(s))
    assert formatted1 == formatted2


#Time travel tests on simple maths builtins
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @20.03
def test_simple_maths_trace_formats():
    trace = run_stepped(Parser(Lexer("floor -> 143.11").tokenize()).parse_program(), {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert "result:143" in format_state(trace[-1])



#Time travel tests on **, //, and %
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @21.39
def test_maths_operators_trace_formats():
    trace = run_stepped(Parser(Lexer("14//13 * 11%13 + 12 **8").tokenize()).parse_program(), {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert "result:429981707" in format_state(trace[-1])



#Time travel tests on simple string builtins
#Following tests run on 29.11.26
#All passed successfully on 29.11.26 @23.29
def test_simple_string_trace_formats():
    trace = run_stepped(Parser(Lexer("upper -> \"abc\"").tokenize()).parse_program(), {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert "result:\"ABC\"" in format_state(trace[-1])


#Time travel tests on simple lists builtin
#Following tests run on 30.11.26
#All tests passed succesfully on 30,11.26 @01.28
def test_simple_list_trace_formats():
    trace = run_stepped(Parser(Lexer("reverse -> [14,13,11]").tokenize()).parse_program(), {})
    for s in trace:
        out = format_state(s)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert "result:[11, 13, 14]" in format_state(trace[-1])


#Time travel tests on sine scheduler
#Following tests run on 4.12.26
#All tests fauled on 4.12.26 @00.11
#Error in that testing against .2, when floatign point number calculations means that it is better to test against pytest.approx(0.2)
#Following tests rerun on 4.12.26
#All passed successfully on 4.12.26 @00.13
def test_time_travel_fractional_movement_accumulates_across_ticks():
    first_steps, first_carry = velocity_to_steps(13/20,0)
    second_steps, second_carry = velocity_to_steps(11/20, first_carry)
    assert first_steps == 0
    assert first_carry == .65
    assert second_steps == 1
    assert second_carry == pytest.approx(.2)
    
    

#Time travel tests on speculative timleines
#Following test run on 4.12.26
#All passed successfully on 4.12.26 @21.54
def test_timeline_trace_retains_spec_origin():
    ast = Parser(Lexer("spec{first{14}, second{13}}").tokenize()).parse_program()
    timelines = spawn_spec_timelines(ast[0], {})
    for entry in timelines:
        assert entry["focus"] == 0
        assert entry["frontier"] == 0
        assert entry["trace"][0] == entry["state"]


#Time travel tests on the scheduler
#Following tests run on 5.12.26
#All passed successfully on 5.12.26 @14.37
def test_wave_scheduler_trace_is_deterministic():
    trace1 = run_stepped(Parser(Lexer("spec{slow{let x = 14 + 13\n let y = x + 11\n y}, fast{11}}").tokenize()).parse_program(), {})
    trace2 = run_stepped(Parser(Lexer("spec{slow{let x = 14 + 13 \n let y = x + 11\n y}, fast{11}}").tokenize()).parse_program(), {})
    formatted1 =[]
    formatted2 = []
    for state in trace1:
        formatted1.append(format_state(state))
    for state in trace2:
        formatted2.append(format_state(state))

    assert formatted1 == formatted2
    assert "result:11" in format_state(trace1[len(trace1) -1])
    for s in trace1:
        out = format_state(s)
        assert "control:" in out and "kont:" in out and "env:" in out


#Time travel tests on recording spec events
#Following tests run on 5.12.26
#All passed successfully on 5.12.26 @17.43
def test_wave_scheduler_events_are_deterministic():
    trace1 = run_stepped(Parser(Lexer("spec{slow{let x  = 14 + 13\n let y = x + 11\n y}, fast{11}}").tokenize()).parse_program(), {})
    trace2 = run_stepped(Parser(Lexer("spec{slow{let x = 14 + 13 \n let y = x + 11\n y}, fast{11}}").tokenize()).parse_program(), {})
    events1 = trace1[len(trace1) - 1][2]["<spec_events>"]
    events2 = trace2[len(trace2) -1][2]["<spec_events>"]
    final_event = events1[len(events1)-1]
    assert events1 == events2
    assert final_event["kind"] == "winner"
    assert final_event["label"] == "fast"


#Time travel tests on wave overide
#Following tests run on 5.12.26
#All passed successfully on 5.12.26 @20.21
def test_custom_wave_parameters_reach_stepped_spec_trace():
    wave_settings ={
        "amplitude": 0.5,
        "frequency":maths.pi/2,
        "phase":maths.pi/2
    }
    trace = run_stepped(Parser(Lexer("spec{only{14}}").tokenize()).parse_program(), {}, wave_settings)
    events = trace[len(trace) - 1][2]["<spec_events>"]
    tick_events = []
    for event in events:
        if event["kind"] == "tick":
            tick_events.append(event)
    assert len(tick_events)>=2
    assert tick_events[0]["wave"] == pytest.approx(0.57)
    assert tick_events[1]["wave"] == pytest.approx(0.07)


#time travel tests on misc builtins
#Following tests run on 6.12.26
#All passed successfully on 6.12.26 @18.28
def test_simple_misc_machine_trace_deterministic():
    first_trace = run_stepped(Parser(Lexer("let x =  int -> \"14\"\nlet y = bool -> [x] \n[type ->x, y, str -> x]").tokenize()).parse_program(), {})
    second_trace = run_stepped(Parser(Lexer("let x =  int -> \"14\"\nlet y = bool -> [x] \n[type ->x, y, str -> x]").tokenize()).parse_program(), {})
    assert first_trace[-1][0] == "halt"
    assert first_trace[-1][1] == ["int", True, "14"]
    assert [format_state(state) for state in first_trace] == [format_state(state) for state in second_trace]



#Time travel tests on effect implementation
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @19.57
def test_path_trace_formats():
    trace = run_stepped(Parser(Lexer("@path -> \"out.txt\"").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert any("@path(\"out.txt\")" in format_state(state) for state in trace)


#Time travel tests on playground integration of effect implementation
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @22.42
def test_deferred_effect_trace_formats_without_writing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    trace = run_stepped(Parser(Lexer("commit! -> (write! -> (@path -> \"out.txt\") -> \"hello\")").tokenize()).parse_program(), {}, perform = False)
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert "result:" in format_state(trace[-1])
    assert not (tmp_path/"out.txt").exists()
    assert len(trace[-1][2]["<effects>"]) == 1



#Time travel tests on bridge closure example
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @23.55
def test_bridge_closure_scenario_playground_payload(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    trace= run_stepped(Parser(Lexer((Path(__file__).resolve().parents[1] / "examples" / "bridge_closure_what_if.tau").read_text(encoding="utf-8")).tokenize()).parse_program(), {}, perform = False)
    assert trace[-1][1] == "bridge closure committed"
    assert not (tmp_path / "closure-plan.txt").exists()
    assert len(trace[-1][2]["<effects>"]) == 3
    assert "result:" in format_state(trace[-1])



#Time travel tests on words builtin
#Following tests run on 14.12.26 
#All passed successfully on 14,12.26 @00.56
def test_words_trace_formats():
    trace = run_stepped(Parser(Lexer("words -> \" central   bridge\"").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "env:" in out and "kont:" in out
    assert trace[-1][1] == ["central", "bridge"]
    assert "result:" in format_state(trace[-1])


#Time travel tests on ADT and matching#
#Following tests run on 19.12.26
#All passed successfully on 19.12.26 @21.57'
def test_adt_constructor_trace_formats():
    trace = run_stepped(Parser(Lexer("#Success(\"closed\", 14)").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert any("ADTKont" in format_state(state) for state in trace)
    assert "result:#Success(\"closed\", 14)" in format_state(trace[-1])
    assert "result:" in format_state(trace[-1])

def test_match_trace_format():
    trace = run_stepped(Parser(Lexer("let outcome = #Success(\"closed\", 14)\n match outcome {#Success(message, _){message}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert "result:" in format_state(trace[-1])
    assert any("MatchKont" in format_state(state) for state in trace)
    assert "result:\"closed\"" in format_state(trace[-1])

def test_adt_match_trace_steps_and_determinism():
    trace = run_stepped(Parser(Lexer("let outcome = #Success(\"closed\", 14)\nmatch outcome{#Success(message, _){message}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    for i in range(0, len(trace) - 1):
        assert step(trace[i][0], trace[i][1], trace[i][2]) == trace[i+1]
    second_trace = run_stepped(Parser(Lexer("let outcome = #Success(\"closed\", 14)\nmatch outcome{#Success(message, _){message}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    assert [format_state(state) for state in trace] == [format_state(state) for state in second_trace]





#Time travel tests on addtional ADT tuples
#Following tests run on 21.12.26
#All passed successfully on 21.12.26 @01.35
def test_tuple_trace_formats():
    trace = run_stepped(Parser(Lexer("(14,13)").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert "result:" in format_state(trace[-1])
    assert any("TupleKont" in format_state(state) for state in trace)
    assert "result:(14, 13)" in format_state(trace[-1])

def test_tuple_match_trace_formats():
    trace = run_stepped(Parser(Lexer("let pair = (14,13)\nmatch pair {(x, _){x}, _{11}}").tokenize()).parse_program(), {})
    for state in trace:
        out= format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert "result:" in format_state(trace[-1])
    assert any("(x, _)" in format_state(state) for state in trace)
    assert any("MatchKont" in format_state(state) for state in trace)
    assert "result:14" in format_state(trace[-1])

def test_tuple_trace_steps_and_determinism():
    trace = run_stepped(Parser(Lexer("(14,13)").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert "result:" in format_state(trace[-1])
    for i in range(0, len(trace) -1):
        assert step(trace[i][0], trace[i][1], trace[i][2]) == trace[i+1]
    second_trace = run_stepped(Parser(Lexer("(14,13)").tokenize()).parse_program(), {})
    assert [format_state(state) for state in trace] == [format_state(state) for state in second_trace]



#Time travel tests on Let dropping spec metadata error (confirmiing the fix works properly)
#Following tests run on 21.12.26
#All passed successfully on 21.12.26 @03.20
def test_let_spec_trace_preserves_winner_events():
    trace = run_stepped(Parser(Lexer("let outcome = spec{bad{14/0}, good{13}}\noutcome").tokenize()).parse_program(), {})
    for state in trace:
        out= format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert "result:" in format_state(trace[-1])
    assert trace[-1][0] == "halt"
    assert trace[-1][1] == 13
    assert any(event["kind"] == "winner" and event["label"] == "good" for event in trace[-1][2]["<spec_events>"])


#Time travel tests on advanced_string_builtins
#Following tests run on 23.12.26
#All passed successfully on 23.12.26 @21.56
def test_advanced_string_trace_determinism():
    trace = run_stepped(Parser(Lexer("replace -> \"north\" -> \"south\" -> \"traffic to north road\"").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert "result:" in format_state(trace[-1])
    assert trace[-1][0] == "halt"
    assert trace[-1][1] == "traffic to south road"
    second_trace= run_stepped(Parser(Lexer("replace -> \"north\" -> \"south\" -> \"traffic to north road\"").tokenize()).parse_program(), {})
    assert [format_state(state) for state in trace] == [format_state(state) for state in second_trace]



#Time travel tests on advanced maths builtins
#Following tests run on 27.12.26
#All passed successfully on 27.12.26 @20.08
def test_advanced_maths_builtins_trace_determinism():
    trace = run_stepped(Parser(Lexer("clamp -> 11 -> 14 -> 8").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert "result:" in format_state(trace[-1])
    assert trace[-1][0] == "halt"
    assert trace[-1][1] == 11
    second_trace = run_stepped(Parser(Lexer("clamp -> 11 -> 14 -> 8").tokenize()).parse_program(), {})
    assert [format_state(state) for state in trace] == [format_state(state) for state in second_trace]


#Time travel tests on the reviewer flagged bug of MatchKont
#Following tests run on 27.12.26
#All tests passed successfully on 27.12.26 @20.48
def test_match_spec_trace_preserved_contest_metadata():
    trace = run_stepped(Parser(Lexer("match spec{bad{14/0}, good{#Success(\"closed\", 14)}}{#Success(message, _){message}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    assert trace[-1][0] == "halt"
    assert trace[-1][1] == "closed"
    assert "<contest>" in  trace[-1][2]
    assert "<spec_events>" in trace[-1][2]
    assert any(event["kind"] == "winner" and event["label"] == "good" for event in trace[-1][2]["<spec_events>"])
    second_trace = run_stepped(Parser(Lexer("match spec{bad{14/0}, good{#Success(\"closed\", 14)}}{#Success(message, _){message}, _{\"fallback\"}}").tokenize()).parse_program(), {})
    assert [format_state(state) for state in trace] == [format_state(state) for state in second_trace]


#Time travel tests on advanced list buitlins
#Following tests run on 28.12.26 
#All passed successfully on 28.12.26 @01.20
def test_advanced_list_builtins_trace_determinism():
    trace = run_stepped(Parser(Lexer("insert -> 1 -> 12 -> [14,13,11]").tokenize()).parse_program(), {})
    for state in trace:
        out = format_state(state)
        assert "control:" in out and "kont:" in out and "env:" in out
    assert "result:" in format_state(trace[-1])
    assert trace[-1][0] == "halt"
    assert trace[-1][1] == [14,12,13,11]
    second_trace = run_stepped(Parser(Lexer("insert -> 1 -> 12 -> [14,13,11]").tokenize()).parse_program(), {})
    assert [format_state(state) for state in trace] == [format_state(state) for state in second_trace]