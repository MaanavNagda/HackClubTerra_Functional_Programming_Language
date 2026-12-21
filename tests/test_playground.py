#11/11 tests passed successfully

import math as maths
from src.lexer import Lexer
from src.parser import Parser
from src.evaluator import run_program
from src.machine import run_program_machine, step, Body, sine_velocity, velocity_to_steps, spawn_spec_timelines, advance_timeline
from src.machine import move_focus_forward, move_focus_backward, move_temporal_focus, next_live_branch, record_spec_event
from src.machine import BinOpR, BinOpDo, IfKont, CallArg, ApplyKont, LetKont, Discard, CheckpointKont, RewindKont
from src.ast_nodes import BinOp, Number, Lambda
from playground import spec_events, steps, read_effect_file, commit_step_effects, run
import json
import pytest
from pathlib import Path


#Playground test on stall
#Following test run on 13.12.26
#All passed sucessfully on 13.12.26 @11.07
def test_spec_events_returns_stall_error_payload():
    payload = json.loads(spec_events("spec{onlu{let x = 14 + 13\n x}}",0))
    assert payload["ok"] == False
    assert "no speculative progress" in payload["error"]
    assert payload["events"] != []
    assert payload["events"][-1]["kind"] == "stall"


#Playgroubnd test on playground integration of effect implementation
#Following tests run on 13.12.26
#All passed successfully on 13.12.26 @22.24
def test_spec_events_captures_action_output():
    payload = json.loads(spec_events("commit! -> (page! -> \"team\")"))
    assert payload["ok"] == True
    assert 'action page!("team")' in payload["output"]

def test_read_effect_file_returns_content(tmp_path):
    (tmp_path /"out.txt").write_text("hello", encoding ="utf-8")
    payload = json.loads(read_effect_file(str(tmp_path/"out.txt")))
    assert payload["ok"] == True
    assert payload["content"] =="hello"

def test_read_effect_file_missing_is_error_payload(tmp_path):
    payload = json.loads(read_effect_file(str(tmp_path/"missing.txt")))
    assert payload["ok"] == False
    assert payload["error"] != ""

def test_steps_defer_write_untril_final_commit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    states = json.loads(steps("commit! -> (write! -> (@path -> \"out.txt\") -> \"hello\")"))
    assert states != []
    assert not (tmp_path /"out.txt").exists()
    payload = json.loads(commit_step_effects())
    second_payload = json.loads(commit_step_effects())
    assert payload["ok"] == True
    assert payload["count"] == 1
    assert '@path("out.txt")' in payload["output"]
    assert (tmp_path / "out.txt").read_text(encoding = "utf-8") == "hello"
    assert second_payload["count"] == 0

def test_steps_defer_spec_winner_file_write(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    states = json.loads(steps("spec{loser{commit! -> (write! -> (@path -> \"loser.txt\") -> \"loser\")\n13/0},winner{commit! -> (write! -> (@path -> \"winner.txt\") -> \"winner\")}}"))
    assert states != []
    assert not (tmp_path/"winner.txt").exists()
    assert not (tmp_path/"loser.txt").exists()
    payload = json.loads(commit_step_effects())
    assert payload["ok"] == True
    assert payload["count"] == 1
    assert (tmp_path/"winner.txt").read_text(encoding = "utf-8") == "winner"
    assert not (tmp_path/"loser.txt").exists()



#Playground tests on bridge closure examples
#Following tests run on 13.12.26
#All passed succesfully on 13.12.26 @23.55
#Following test rerun on 21.12.26 (ran as the example was updated)
#All tests failed on 21.12.26 @02.51
#Regression test for hidden spec metadata being lost across let bindings. LetKont used to restore only the pre-let environment, discarding <spec_events>a fter the contest. Before, this wasn't tested, and so went unnoticed. However, the updated bridge example DID test this, and this is what led to the error being found. The fix copies hidden machien metadata forward BEFORE biding the user variable
#Following tests rerun(3) on 21.12.26 
#All passed successfully on 21.12.26 @03.01
def test_briddge_closure_scenario_playgroudn_payload(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    payload = json.loads(spec_events((Path(__file__).resolve().parents[1] / "examples" / "bridge_closure_what_if.tau").read_text(encoding="utf-8")))
    assert payload["ok"] == True
    assert payload["result"] == "bridge closure committed"
    assert payload["output"].strip().splitlines() == [
        'action close!("central bridge")',
        'action reroute!("traffic to north road")',
        'action write!(@path("closure-plan.txt"), "central bridge closed; traffic rerouted to north road")'
    ]
    assert (tmp_path / "closure-plan.txt").read_text(encoding = "utf-8") == "central bridge closed; traffic rerouted to north road"
    assert any(event["kind"] == "winner" and event["label"] == "close_bridge" for event in payload["events"])


#Playground tests on ADT and tuple result formatting
#Following tests run on 21.12.26
#All passed successfully on 21.12.26 @02.12
def test_run_formats_adt_result():
    result =  run("#Success(\"closed\", 14)")
    assert result == "#Success(\"closed\", 14)"

def test_run_formats_tuple_results():
    result = run("(14,\"closed\")")
    assert result == "(14, \"closed\")"

def test_spec_events_formats_adt_winner():
    payload = json.loads(spec_events("spec{bad{14/0}, good{#Success(\"closed\", 14)}}"))
    assert payload["ok"] == True
    assert payload["result"] == "#Success(\"closed\", 14)"

def test_spec_events_formats_tuple_winner():
    payload = json.loads(spec_events("spec{bad{14/0}, goodf{(13, \"closed\")}}"))
    assert payload["ok"] == True
    assert payload["result"] == "(13, \"closed\")"