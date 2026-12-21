#This file is to make index.py cleaner, by removing the python embedded in the html/js into its own file, also making it easier to fix/find/solve errors, as well as making it overall clearner, by working in the same way as all the other imported files

import json
import io
from contextlib import redirect_stdout
from src.lexer import Lexer
from src.parser import Parser
from src.machine import run_stepped, format_state, run_program_machine
from src.evaluator import perform_effect, tau_str

#formatted traces cannot carry Python Effect objects through JSON, so the backend keeps the deffered objects until the user reaches the final step
pending_step_effects = []


#turns Tau source into formatted machine states for the step viewer
def steps(src, amplitude = None, frequency = None, phase = None):
    global pending_step_effects
    pending_step_effects = []
    try:
        wave = {}
        if amplitude != None:
            wave["amplitude"] = amplitude
        if frequency != None:
            wave["frequency"] = frequency
        if phase != None:
            wave["phase"] = phase
        ast = Parser(Lexer(src).tokenize()).parse_program()
        trace = run_stepped(ast, {}, wave, perform = False)
        #The halt state stores its environment at index 2; deferred commits wre collected there wiithout being executed
        if trace[-1][0] == "halt":
            pending_step_effects = trace[-1][2].get("<effects>", [])
        return json.dumps([format_state(s) for s in trace])            
    #a language error becomes JSON too, so the page can show it instead of breaking the step viewer
    except Exception as e:
        return json.dumps([str(e)])


#returns JSON rather than python objects so Pyodide can hand scheduler data safely to JavaScript
def spec_events(src, amplitude = None, frequency = None, phase= None):
    captured_output = io.StringIO()
    try:
        wave = {}
        if amplitude  != None:
            wave["amplitude"] = amplitude
        if frequency != None:
            wave["frequency"] = frequency
        if phase != None:
            wave["phase"] = phase
        with redirect_stdout(captured_output):
            result, env = run_program_machine(Parser(Lexer(src).tokenize()).parse_program(), {}, wave)
        payload = {
            "ok": True,
            "result": tau_str(result),
            "events": env.get("<spec_events>", []),
            "output":captured_output.getvalue()
        }
        return json.dumps(payload)
    except Exception as e:
        payload = {
            "ok": False,
            "error": str(e),
            "events": e.spec_events if getattr(e, "spec_events", []) else [],
            "output": captured_output.getvalue()
        }
        #total contest failure can still carry spec_events on the exception
        return json.dumps(payload)

#reads one file back from the playground file system
#This is needed becaue write! effects are concrete, but otherwise invisible in pyodide
#The browser version only sees Pyodide's virtual filesystem, never the user's real host files
def read_effect_file(path):
    try:
        #an empty path would acidently mean the current directory rather than a file
        if path == "":
            raise Exception(f"file path is empty")

        #UTF-8 encoding matches the encodign used when write! creates the file
        with open(path, "r", encoding="utf-8") as file:
            content = file.read()
        #JSON keeps the result plain and sage to pass through Pyoddide to JavaScript
        return json.dumps({
            "ok": True,
            "path": path,
            "content": content
        })
    except Exception as error:
        #A missing or unreadable file is shown in the playgrouind rather than breaking the page
        return json.dumps({
            "ok":False,
            "error": str(error)
        })

#comits effects that were deffered while a Step trace was generated
#They run only when the user actually reaches the final displayed state, nto while the trace is being precomputed
def commit_step_effects():
    global pending_step_effects
    effects = pending_step_effects

    #clear before executed so Back/Step redo cannot perform the same real world action twice
    #If one effect failes, the error is shown instead of silently retrying and duplicating earlier successful effects
    pending_step_effects = []
    captured_output = io.StringIO()
    try:
        with redirect_stdout(captured_output):
            for effect in effects:
                perform_effect(effect)
        return json.dumps({
            "ok":True,
            "output":captured_output.getvalue(),
            "count":len(effects)
        })
    except Exception as e:
        return json.dumps({
            "ok": False,
            "error": str(e),
            "output":captured_output.getvalue()
        })


#runs the program once and returns only the final result as text
def run(src):
    try:
        ast = Parser(Lexer(src).tokenize()).parse_program()
        return tau_str(run_program_machine(ast, {})[0]) #run_program_machine returns (result, env) but the playground only needs the result
    #run errors are plain text because this path only displays one final string
    except Exception as e:
        return str(e)