#1/1 tests passed successfully

import math as maths
from src.lexer import Lexer
from src.parser import Parser
from src.evaluator import run_program
from src.machine import run_program_machine, step, Body, sine_velocity, velocity_to_steps, spawn_spec_timelines, advance_timeline
from src.machine import move_focus_forward, move_focus_backward, move_temporal_focus, next_live_branch, record_spec_event
from src.machine import BinOpR, BinOpDo, IfKont, CallArg, ApplyKont, LetKont, Discard, CheckpointKont, RewindKont
from src.ast_nodes import BinOp, Number, Lambda
from playground import spec_events
import json
import pytest


#Playground test on stall
#Following test run on 13.12.26
#All passed sucessfully on 13.12.26 @11.07
def test_spec_events_returns_stall_error_payload():
    payload = json.loads(spec_events("spec{onlu{let x = 14 + 13\n x}}",0))
    assert payload["ok"] == False
    assert "no speculative progress" in payload["error"]
    assert payload["events"] != []
    assert payload["events"][-1]["kind"] == "stall"