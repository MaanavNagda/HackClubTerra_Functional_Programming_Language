#This file is to make index.py cleaner, by removing the python embedded in the html/js into its own file, also making it easier to fix/find/solve errors, as well as making it overall clearner, by working in the same way as all the other imported files

import json
from src.lexer import Lexer
from src.parser import Parser
from src.machine import run_stepped, format_state, run_program_machine

#turns Tau source into formatted machine states for the step viewer
def steps(src, amplitude = None, frequency = None, phase = None):
    try:
        wave = {}
        if amplitude != None:
            wave["amplitude"] = amplitude
        if frequency != None:
            wave["frequency"] = frequency
        if phase != None:
            wave["phase"] = phase
        ast = Parser(Lexer(src).tokenize()).parse_program()
        return json.dumps([format_state(s) for s in run_stepped(ast, {}, wave)]) #JSON is used because Pyodide can hand plain strings back to JavaScript safely
    #a language error becomes JSON too, so the page can show it instead of breaking the step viewer
    except Exception as e:
        return json.dumps([str(e)])


#returns JSON rather than python objects so Pyodide can hand scheduler data safely to JavaScript
def spec_events(src, amplitude = None, frequency = None, phase= None):
    try:
        wave = {}
        if amplitude  != None:
            wave["amplitude"] = amplitude
        if frequency != None:
            wave["frequency"] = frequency
        if phase != None:
            wave["phase"] = phase
        result, env = run_program_machine(Parser(Lexer(src).tokenize()).parse_program(), {}, wave)
        payload = {
            "ok": True,
            "result": str(result),
            "events": env.get("<spec_events>", [])
        }
        return json.dumps(payload)
    except Exception as e:
        payload = {
            "ok": False,
            "error": str(e),
            "events": e.spec_events if getattr(e, "spec_events", []) else []
        }
        #total contest failure can still carry spec_events on the exception
        return json.dumps(payload)

#runs the program once and returns only the final result as text
def run(src):
    try:
        ast = Parser(Lexer(src).tokenize()).parse_program()
        return str(run_program_machine(ast, {})[0]) #run_program_machine returns (result, env) but the playground only needs the result
    #run errors are plain text because this path only displays one final string
    except Exception as e:
        return str(e)