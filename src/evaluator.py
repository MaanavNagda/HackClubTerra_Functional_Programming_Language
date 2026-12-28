from .ast_nodes import Number, Var, BinOp, Let, If, Bool, FnDef, Call, Lambda, Str, List, Checkpoint, Rewind, Spec, ADTConstructor, ConstructorPattern, PatternVar,PatternWildcard, Match, Tuple, TuplePattern
#Walks the AST that the parser produced, and then computes the values

#Python's maths module gives us reliable numeric primitives, so Tau does not need to reimplement these by hand
import math as maths
from dataclasses import dataclass
import os

#This is a runtime function value, and it captures the parameter, body, and environment when it is created
class closure():
    def __init__(self, param, body, env):
        self.param = param
        self.body = body
        self.env = env

#a builtin is a named primitive that is provided by the language itself. it is stored as a value in the starting env, not as a keyword, so it can be passed, stored, and shadowed like everything else.
#however like a keyword, its name is also reserved exclusively for it.

class Builtin():
    def __init__(self, name):
        self.name = name

#An effect is a description of an action, not the action itself. Scenario builtins prodcue these, and commit! is what performs them. This allows the actions to be stored when using parallelisation, so only the best line's commands get executed, rather than having to execute everyon branches' cmmands, which is important for real-world applications
class Effect():
    def __init__(self, name, args):
        self.name = name
        self.args = args

#TauPath is a string subclass so paths keep normal string behaviour
#Allow_absolute records whether the explicit .absolute builtuin was applied 
class TauPath(str):
    def __new__(cls, value, allow_absolute=False):
        obj = str.__new__(cls, value)
        obj.allow_absolute = allow_absolute
        return obj

#Runtie value representation of a positional tagged-union value
#Frozen dataclass equality gives Tau structural ADT equality
#Same tag plus structurally equal positional fields
@dataclass(frozen = True)
class TauADT:
    tag:str
    fields:tuple


#the simple maths builtins only make sense on real numeric values
#Booleans are rejected even though python treats them as numbers, because Tau treats True and False as separate values
def require_maths_number(value, builtin_name):
    if not isinstance(value, float) and not isinstance(value, int) or isinstance(value, bool):
        raise Exception(f"{builtin_name} needs a number")
    return value


#The string builtins should fail clearly when they receive the wrong kind of value
#A shared checker keeps the error behaviour consistent instead of letting Python leak confusing type errors
def require_string(value, builtin_name):
    if not isinstance(value, str):
        raise Exception(f"{builtin_name} needs a string")
    return value

#Integer only builtins reject floats and booleans even though Python often accepts both as numbers
def require_integer(value, builtin_name):
    if not isinstance(value, int) or isinstance(value, bool):
        raise Exception(f"{builtin_name} needs an integer")
    return value

#Most list builtins only make sense on actual lists (even though a couple, like length work on other data types as well)
#a shared checker keeps their errors consistent instead of allowing Python type errors to leak through
def require_list(value,builtin_name):
    if not isinstance(value, list):
        raise Exception(f"{builtin_name} needs a list")
    return value

#Head, tail, last, and init have no sensible answer for an empty list
#Rejecting empty input here keeps all four operations consistent and makes mistakes easier to find
def require_non_empty_list(value, builtin_name):
    items = require_list(value, builtin_name)
    if len(items) == 0:
        raise Exception(f"{builtin_name} needs a non-empty list")
    return items

#A partial application - a builtin that has collected some, but not all of its arguments (map and filter are examples of thsi)
class Partial():
    #a builtin that has collected some but not all of its arguments
    #Map produces a partial of map and the function, as the function still waits for the lsit
    def __init__(self, name, args):
        self.name = name
        self.args = args

    #collects one more argument, if arity is met, runs the builtin's real implementation (<map> applies fn to every element, and <filter> keeps truthy results)
    def step(self, arg):
        newArgs = self.args + (arg, )
        if len(newArgs) < BUILTIN_ARITY[self.name]:
            return Partial(self.name, newArgs)
        if self.name == "write!":
            path = newArgs[0]
            content = newArgs[1]
            if not isinstance(path, TauPath):
                raise Exception(f"write! needs a path first")
            return Effect("write!", (path, content))
        if self.name == "<map>":
            fn = newArgs[0]
            lst = newArgs[1]
            if not isinstance(lst, list):
                raise Exception(f"{self.name.strip("<>")} needs a list")
            result = []
            for x in lst:
                result.append(call_value(fn, x))
            return result
        elif self.name == "<filter>":
            fn = newArgs[0]
            lst = newArgs[1]
            if not isinstance(lst, list):
                raise Exception(f"{self.name.strip("<>")} needs a list")
            result = []
            for x in lst:
                if call_value(fn, x):
                    result.append(x)
            return result
        #min, max, and mod collect their first argument before their second
        #For mod, the first collected value is the number being divided and the second is the divisor
        elif self.name == "min" or self.name == "max" or self.name == "mod":
            left = require_maths_number(newArgs[0], self.name)
            right = require_maths_number(newArgs[1], self.name)
            if self.name == "min":
                return min(left, right)
            if self.name == "max":
                return max(left, right)
            if self.name == "mod":
                if right == 0:
                    raise Exception(f"division by 0 error")
                return left % right

        #log collects the base first, and the measured value second, keeping the measured value data-last
        elif self.name == "log":
            base = require_maths_number(newArgs[0], self.name)
            value= require_maths_number(newArgs[1], self.name)
            if base <= 0 or base == 1:
                raise Exception(f"log needs a positve number that isn't one as its base")
            if value <= 0:
                raise Exception(f"log needs a positive number")
            return maths.log(newArgs[1], newArgs[0])

        #gcd and lcm are integer-only operaations
        elif self.name == "gcd":
            left = require_integer(newArgs[0], self.name)
            right = require_integer(newArgs[1], self.name)
            return maths.gcd(left, right)
        elif self.name == "lcm":
            left = require_integer(newArgs[0], self.name)
            right = require_integer(newArgs[1], self.name)
            return maths.lcm(left, right)

        #clamp collects its bounds before the number so the number remains data last
        elif self.name == "clamp":
            low = require_maths_number(newArgs[0], self.name)
            high = require_maths_number(newArgs[1], self.name)
            value = require_maths_number(newArgs[2], self.name)
            if low > high:
                #You cannot just swap bounds round as that can signal bad data upstream (for example if health drops below a min rating, then a swap would be bad)
                raise Exception(f"clamp needds low <= high")
            if value > high:
                return high
            elif value <low:
                return low
            else:
                return value
        #split and join both collect their separator first and their data second
        #This keeps the data-last style used by map and filter, so pipelines read naturally
        elif self.name == "split" or self.name == "join":
            separator = require_string(newArgs[0], self.name)
            if self.name == "split":
                text = require_string(newArgs[1], self.name)
                if separator == "":
                    raise Exception(f"split needs a non-empty separator")
                return text.split(separator)
            if self.name == "join":
                strings = newArgs[1]
                if not isinstance(strings,list):
                    raise Exception(f"join needs a list of strings. List has not been provided")
                for each in strings:
                    if not isinstance(each, str):
                        raise Exception(f"join needs a list of strings. List contains other datatypes")
                return separator.join(strings)
        #get collects the index first and the list second, keeping the data-last style used by the other multi-argument builtins
        elif self.name == "get":
            index = newArgs[0]
            items = require_list(newArgs[1], self.name)
            if not isinstance(index, int) or isinstance(index, bool):
                raise Exception(f"{self.name} needs an integer index")
            if index >= len(items) or index < 0 -len(items):
                raise Exception(f"get index out of range")
            return items[index]

        #take and drop collect theior coutn first so the list remains data-last
        #Negative counts are rejected becasue "first negative n elemetns" has no useful meaning
        elif self.name == "take" or self.name == "drop":
            count = require_integer(newArgs[0], self.name)
            items = require_list(newArgs[1], self.name)
            if count < 0:
                raise Exception(f"{self.name} needs a non-negative count")
            if self.name == "take":
                newList = items[:count]
                return newList
            else:
                newList = items[count:]
                return newList

        #Insert recieves the position and value before the list so the list remains data last
        #Negative positions count from the end, and len(itmes) is allowed for appending
        elif self.name == "insert":
            index = require_integer(newArgs[0], self.name)
            value= newArgs[1]
            items= require_list(newArgs[2], self.name)
            position = index
            if position < 0:
                position += len(items)
            if position < 0  or position > len(items):
                raise Exception(f"insert index out of range")
            return items[:position] + [value] + items[position:]

        #remove at matches get by allowing negative indexes to count from the end
        elif self.name == "remove_at":
            index = require_integer(newArgs[0], self.name)
            items = require_list(newArgs[1], self.name)
            position = index
            if position <0:
                position += len(items)
            if position < 0 or position >= len(items):
                raise Exception(f"remove_at index out of range")
            return items[:position] + items[position+1:]

        #contains and index_of collect the searched value first so the list rmains data-last
        elif self.name == "contains":
            value= newArgs[0]
            items = require_list(newArgs[1], self.name)
            if value in items:
                return True
            else:
                return False
        elif self.name == "index_of":
            value = newArgs[0]
            items = require_list(newArgs[1], self.name)
            index = 0
            for item in items:
                if item == value:
                    return index
                index += 1
            return None

        #range ascends in steps of one and excludes the end value
        #it is numeric rather than integer-only, so fractional parts may be used
        elif self.name == "range":
            start = require_maths_number(newArgs[0], self.name)
            end = require_maths_number(newArgs[1], self.name)
            result = []
            current = start
            while current < end:
                result.append(current)
                current += 1
            return result

        #zip stops at the shorter list becasue otherwise some pairs would contain an undefined value
        elif self.name == "zip":
            left = require_list(newArgs[0],self.name)
            right= require_list(newArgs[1], self.name)
            result = []
            index = 0
            while index < len(left) and index < len(right):
                result.append([left[index], right[index]])
                index += 1
            return result

        #any and all short-circuit as soon as their final answer is nkown
        #The function is collected first and the list second, mathcing map and filter.
        elif self.name == "any":
            fn = newArgs[0]
            items = require_list(newArgs[1], self.name)
            for item in items:
                if call_value(fn, item):
                    return True
            return False
        elif self.name == "all":
            fn = newArgs[0]
            items = require_list(newArgs[1], self.name)
            for item in items:
                if not call_value(fn, item):
                    return False
            return True
        elif self.name == "find":
            fn = newArgs[0]
            items = require_list(newArgs[1], self.name)
            for item in items:
                if call_value(fn, item):
                    return item
            return None

        #flat map flatted exactly one leve, so every mapped result must iteself be a list
        elif self.name == "flat_map":
            fn = newArgs[0]
            items = require_list(newArgs[1], self.name)
            result = []
            for item in items:
                mapped = call_value(fn, item)
                if not isinstance(mapped, list):
                    raise Exception(f"flat_map function must return lists")
                result.extend(mapped)
            return result

        #partition preserved the original order independently in both output lists
        elif self.name == "partition":
            fn = newArgs[0]
            items = require_list(newArgs[1], self.name)
            matching = []
            non_matching = []
            for item in items:
                if call_value(fn, item):
                    matching.append(item)
                else:
                    non_matching.append(item)
            return [matching, non_matching]

        #Search style string builtins collect the prefix, suffix, or substring first and text second
        elif self.name in ["starts_with", "ends_with", "contains_str", "index_of_str"]:
            part = require_string(newArgs[0], self.name)
            text = require_string(newArgs[1], self.name)
            if self.name == "starts_with":
                return text.startswith(part)
            if self.name == "ends_with":
                return text.endswith(part)
            if self.name == "contains_str":
                return part in text
            position = text.find(part)
            if position == -1:
                return None
            return position
        
        #repeat and chunks collect their integer setting first and the text second
        elif self.name == "repeat":
            count = require_integer(newArgs[0], self.name)
            text = require_string(newArgs[1], self.name)
            if count <0:
                raise Exception(f"repeat needs a non-negative count")
            return text * count
        elif self.name == "chunks":
            size = require_integer(newArgs[0], self.name)
            text = require_string(newArgs[1], self.name)
            if size <= 0:
                raise Exception(f"chunks needs a positive size")
            pieces = []
            position = 0
            while position < len(text):
                pieces.append(text[position : position + size])
                position += size
            return pieces
        
        #replace collects old text, then new text, and finally the string being transformed
        elif self.name == "replace":
            old = require_string(newArgs[0], self.name)
            new = require_string(newArgs[1], self.name)
            text = require_string(newArgs[2], self.name)
            if old == "":
                raise Exception(f"replace needs a non-empty string being replaced")
            return text.replace(old, new, -1)

        #slice collects start and end first so the string being sliced remains ddata last
        elif self.name == "slice":
            start= require_integer(newArgs[0], self.name)
            end = require_integer(newArgs[1], self.name)
            text= require_string(newArgs[2], self.name)
            return text[start:end]

#Boolean is checked before integer because Python treats booleans as integers
#Builtins and partials count as functions becasue Tau users can call them like closures
def tau_type(value):
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, float):
        return "float"
    if isinstance(value, int):
        return "int"
    if isinstance(value, TauPath):
        return "path"
    if isinstance(value, TauADT):
        return "adt"
    if isinstance(value, tuple):
        return "tuple"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, closure) or isinstance(value, Builtin) or isinstance(value, Partial):
        return "function"
    if  isinstance(value,Effect):
        return "effect"
    return "unknown"


#runtime objects use stable description because Python's default object representation contains memory address
def tau_str(value, nested = False):
    if isinstance(value, bool):
        if value:
            return "true"
        else:
            return "false"
    if isinstance(value, TauPath):
        if value.allow_absolute:
            return '@path.absolute("' + str(value) + '")'
        return '@path("' + str(value) + '")'
    if isinstance(value, TauADT):
        if value.fields == ():
            return "#" + value.tag
        parts = []
        for field in value.fields:
            parts.append(tau_str(field, nested=True))
        return "#" + value.tag + "(" + ", ".join(parts) + ")"

    #Tuple formatting presreves the exact source-level shape
    #The singleton needs its trailing comma so it cannotbe confused with ordinary grouping
    if isinstance(value, tuple):
        if len(value) == 0:
            return "()"
        parts = []
        for item in value:
            parts.append(tau_str(item,nested = True))
        if len(parts) == 1:
            return "(" + parts[0] + ",)"
        return "(" + ", ".join(parts) +")"
    if isinstance(value, str):
        if nested:
            return '"' + value + '"'
        return value
    if isinstance(value, list):
        parts = []
        for item in value:
            parts.append(tau_str(item, True))
        return "[" + ", ".join(parts) + "]"
    if value is None:
        return "none"
    if isinstance(value, Partial):
        return "partial:" + value.name.strip("<>") + "/" + str(len(value.args))
    if isinstance(value, Builtin):
        return "builtin:" + value.name
    if isinstance(value, Effect):
        effect_parts = []
        for item in value.args:
            effect_parts.append(tau_str(item, True))
        return value.name +"("+ ", ".join(effect_parts) + ")"
    if isinstance(value, closure):
        return "fn(" + value.param + "){...}"
    return str(value)


#Resolves a TauPath for a concrete file write
#Unmarked relative paths must remain inside the curernt project working directory
#Absolute host paths are accepted only when .absolute builtin is used
def resolve_effect_path(path):
    if not isinstance(path, TauPath):
        raise Exception(f"write! needs a path")
    raw_path = str(path)
    if os.path.isabs(raw_path):
        if not path.allow_absolute:
            raise Exception(f"absolute paths need .absolute builtin")
        return os.path.realpath(raw_path)
    project_root = os.path.realpath(os.getcwd())
    target = os.path.realpath(os.path.join(project_root, raw_path))
    if os.path.commonpath([project_root, target]) != project_root:
        raise Exception(f"relative paths must stay inside the project directory")
    return target


#Performs one commited effect
#Scenario actions are determinisitc structured log records
#write! is cocnrete: it writes text, overwriting any existing file at the resolved path.
def perform_effect(effect):
    if not isinstance(effect, Effect):
        raise Exception(f"commit! needs an effect")
    if effect.name == "write!":
        path = effect.args[0]
        content = effect.args[1]
        target = resolve_effect_path(path)
        os.makedirs(os.path.dirname(target), exist_ok = True)
        with open(target, "w", encoding = "utf-8") as file:
            file.write(tau_str(content))
    elif effect.name not in {"dispatch!", "reroute!", "page!", "close!"}:
        raise Exception(f"{effect.name} not recognised")
    print(f"action {tau_str(effect)}")

#Builtins that take more than one argument - calling one returns a Partial instead of running, until enough args are collected
#min, max, and mod each need two arguments, so they reuse the partial-application machinery built for map and filter
#split and join each collect a separator first, then the string or list they operate on
#get is the only multi-argument builtin in the simple list builtin set, as it needs both an index and a list
BUILTIN_ARITY = {"<map>": 2,
                 "<filter>": 2,
                 "min":2,
                 "max":2,
                 "mod":2,
                 "log":2,
                 "gcd":2,
                 "lcm":2,
                 "clamp":3,
                 "split": 2,
                 "join": 2,
                 "get":2,
                 "write!":2,
                 "starts_with":2,
                 "ends_with":2,
                 "contains_str":2,
                 "replace":3,
                 "chunks":2,
                 "repeat":2,
                 "slice":3,
                 "index_of_str":2,
                 "take":2,
                 "drop":2,
                 "insert":3,
                 "remove_at":2,
                 "contains":2,
                 "index_of":2,
                 "range":2,
                 "zip":2,
                 "any":2,
                 "all":2,
                 "find":2,
                 "flat_map":2,
                 "partition":2,
                 "const":2,
                 "apply":2,
                 "compose":2,
                 "compare":2,
                 "assert":2,
                 }


#This is the builtins that every program starts with:
BUILTINS = {"print": Builtin("print"),
            "dispatch!": Builtin("dispatch!"),
            "reroute!": Builtin("reroute!"),
             "page!": Builtin("page!"),
             "close!": Builtin("close!"),
             "write!": Builtin("write!"),
             "commit!": Builtin("commit!"),
             "<absolute>":Builtin("<absolute>"),
             "<path>": Builtin("<path>"),
             "<path-absolute>":Builtin("<path-absolute>"),
             "<dot>": Builtin("<dot>"),
             "<map>": Builtin("<map>"),
             "<filter>": Builtin("<filter>"),
             "abs": Builtin("abs"),
             "sqrt": Builtin("sqrt"),
             "floor":Builtin("floor"),
             "ceil":Builtin("ceil"),
             "min":Builtin("min"),
             "max": Builtin("max"),
             "mod":Builtin("mod"),
             "round":Builtin("round"),
             "trunc":Builtin("trunc"),
             "sign":Builtin("sign"),
             "exp":Builtin("exp"),
             "log":Builtin("log"),
             "log2":Builtin("log2"),
             "log10":Builtin("log10"),
             "ln":Builtin("ln"),
             "sin":Builtin("sin"),
             "cos":Builtin("cos"),
             "tan":Builtin("tan"),
             "sec":Builtin("sec"),
             "csc":Builtin("csc"),
             "cot":Builtin("cot"),
             "asin":Builtin("asin"),
             "acos":Builtin("acos"),
             "atan":Builtin("atan"),
             "asec":Builtin("asec"),
             "acsc":Builtin("acsc"),
             "acot":Builtin("acot"),
             "sinh":Builtin("sinh"),
             "cosh":Builtin("cosh"),
             "tanh":Builtin("tanh"),
             "lcm":Builtin("lcm"),
             "gcd":Builtin("gcd"),
             "clamp":Builtin("clamp"),
             "factorial":Builtin("factorial"),
             "is_nan":Builtin("is_nan"),
             "is_inf":Builtin("is_inf"),
             "upper":Builtin("upper"),
             "lower":Builtin("lower"),
             "trim":Builtin("trim"),
             "words": Builtin("words"),
             "starts_with": Builtin("starts_with"),
             "ends_with": Builtin("ends_with"),
             "contains_str": Builtin("contains_str"),
             "replace":Builtin("replace"),
             "chars":Builtin("chars"),
             "chunks":Builtin("chunks"),
             "repeat": Builtin("repeat"),
             "slice":Builtin("slice"),
             "index_of_str":Builtin("index_of_str"),
             "capitalise":Builtin("capitalise"),
             "title":Builtin("title"),
             "is_alpha":Builtin("is_alpha"),
             "is_digit":Builtin("is_digit"),
             "is_space":Builtin("is_space"),
             "ord":Builtin("ord"),
             "chr":Builtin("chr"),
             "split":Builtin("split"),
             "join":Builtin("join"),
             "head":Builtin("head"),
             "len":Builtin("len"),
             "is_empty":Builtin("is_empty"),
             "tail":Builtin("tail"),
             "last":Builtin("last"),
             "init":Builtin("init"),
             "reverse":Builtin("reverse"),
             "sum":Builtin("sum"),
             "get":Builtin("get"),
             "set":Builtin("set"),
             "take":Builtin("take"),
             "drop":Builtin("drop"),
             "insert":Builtin("insert"),
             "remove_at":Builtin("remove_at"),
             "contains":Builtin("contains"),
             "index_of":Builtin("index_of"),
             "sort":Builtin("sort"),
             "range":Builtin("range"),
             "concat":Builtin("concat"),
             "zip":Builtin("zip"),
             "any":Builtin("any"),
             "all":Builtin("all"),
             "find":Builtin("find"),
             "flat_map":Builtin("flat_map"),
             "partition":Builtin("partition"),
             "enumerate":Builtin("enumerate"),
             "repre":Builtin("repr"),
             "identity":Builtin("identity"),
             "const":Builtin("const"),
             "apply":Builtin("apply"),
             "compose":Builtin("compose"),
             "compare":Builtin("compare"),
             "assert":Builtin("assert"),
             "error!":Builtin("error!"),
             "type":Builtin("type"),
             "is_number":Builtin("is_number"),
             "is_int":Builtin("is_int"),
             "is_float":Builtin("is_float"),
             "is_string":Builtin("is_string"),
             "is_bool":Builtin("is_bool"),
             "is_list":Builtin("is_list"),
             "is_function":Builtin("is_function"),
             "str":Builtin("str"),
             "int":Builtin("int"),
             "float":Builtin("float"),
             "bool":Builtin("bool"),
            }

#This runs the actual implementation of the builtin. It is shared with the machien so that both engines agree
def call_builtin(name, arg):
    if name == "print":
        print(arg)
        return arg #This returns the variable so that the pipelines keep flowing
    if name == "<path>":
        return TauPath(require_string(arg, "@path"), False)
    if name == "<path-absolute>":
        return TauPath(require_string(arg, "@path.absolute"), True)
    #Effect builtins only describe the action - they runturn an Effect value, and NEVER perform it 
    if name == "dispatch!" or name == "reroute!" or name == "page!"  or name == "close!":
        return Effect(name, (arg,))
    #commit! actually performs the effects - current version prints them as a stub; a list of the effects commited in order (full version todo)
    if name == "commit!":
        if isinstance(arg, list):
            for each in arg:
                perform_effect(each)
        else:
            perform_effect(arg)
        return arg
    if name == "<absolute>":
        if not isinstance(arg, Builtin) or arg.name != "<path>":
            raise Exception(f"absolute needs @path")
        return Builtin("<path-absolute>")
    #The runtime guard behind x.name - only closures, builtins, and lists may be dot receivers; scalars like strings and numbers are rejected
    if name == "<dot>":
        if isinstance(arg, closure) or isinstance(arg, Builtin) or isinstance(arg, list):
            return arg
        else:
            raise Exception("...")
    #type returns the runtime kind of a value, so programs can inspect what kind of value they received
    if name == "type":
        return tau_type(arg)
    #The predicates reuse tau_type so their answers always match the type builtin
    if name == "is_number":
        return tau_type(arg) == "int" or tau_type(arg) == "float"
    if name == "is_int":
        return tau_type(arg) == "int"
    if name == "is_float":
        return tau_type(arg) == "float"
    if name == "is_string":
        return tau_type(arg) == "string"
    if name == "is_bool":
        return tau_type(arg) == "bool"
    if name == "is_list":
        return tau_type(arg) == "list"
    if name == "is_function":
        return tau_type(arg) == "function"
    #str uses tau_str so functions and effects have deterministic text representations/
    if name == "str":
        return tau_str(arg)
    #int and float report conversion failure as Tau errors instead of leaking python conversion errors
    if name == "int":
        try:
            return int(arg)
        except Exception as e:
            raise Exception(f"int cannot convert that value")
    if name == "float":
        try:
            return float(arg)
        except Exception as e:
            raise Exception(f"float cannot convert that value")
    #Bool uses ordinary truthiness: zero, empty strings and empty lists are false, other values are true/
    if name == "bool":
        return bool(arg)
    #The unary math builtins finish immediately because they do not need to collect any more arguments
    if name == "abs":
        return abs(require_maths_number(arg, name))
    if name == "sqrt":
        value = require_maths_number(arg, name)
        if value <0:
            raise Exception(f"sqrt is for real non negative numbers only. Complex maths not integrated yet")
        return maths.sqrt(value)
    if name == "floor":
        return maths.floor(require_maths_number(arg, name))
    if name == "ceil":
        return maths.ceil(require_maths_number(arg, name))
    #Advanced unary maths opeations reuse the numeric checker so booleans do not accidently count as numbers
    if name =="round":
        return round(require_maths_number(arg, name))
    if name == "trunc":
        return maths.trunc(require_maths_number(arg, name))
    if name == "sign":
        value = require_maths_number(arg, name)
        if maths.isnan(value):
            raise Exception(f"sign cannot use NaN")
        if value >0:
            return 1
        elif value <0:
            return -1
        else:
            return 0
    if name == "exp":
        try:
            return maths.exp(require_maths_number(arg, name))
        except OverflowError:
            raise Exception(f"{name} cannot compute that value")
    if name == "log2":
        value = require_maths_number(arg, name)
        if value <= 0:
            raise Exception(f"{name} needs a positive number")
        else:
            return maths.log2(value)
    if name == "log10":
        value = require_maths_number(arg,name)
        if value <= 0:
            raise Exception(f"{name} needs a positive number")
        else:
            return maths.log10(value)
    if name == "ln":
        value = require_maths_number(arg, name)
        if value <= 0:
            raise Exception(f"{name} needs a positive number")
        else:
            return maths.log(value)
    if name == "factorial":
        value = require_integer(arg, name)
        if value <0:
            raise Exception(f"{name} needs a non-negative integer")
        else:
            return maths.factorial(value)
    if name == "is_nan":
        if isinstance(arg, float) and maths.isnan(arg):
            return True
        else:
            return False
    if name == "is_inf":
        if isinstance(arg, float) and maths.isinf(arg):
            return True
        else:
            return False
    if name == "sin":
        return maths.sin(require_maths_number(arg, name))
    if name == "cos":
        return maths.cos(require_maths_number(arg, name))
    if name == "tan":
        return maths.tan(require_maths_number(arg, name))
    if name == "sec":
        value = maths.cos(require_maths_number(arg, name))
        if value == 0:
            raise Exception(f"sec is undefined for that value")
        else:
            return 1/value
    if name == "csc":
        value = maths.sin(require_maths_number(arg, name))
        if value == 0:
            raise Exception(f"csc is undefined for that value")
        else:
            return 1/value
    if name == "cot":
        value = maths.tan(require_maths_number(arg, name))
        if value == 0:
            raise Exception(f"cot is undefined for that value")
        else:
            return 1/value
    if name == "sinh":
        return maths.sinh(require_maths_number(arg, name))
    if name == "cosh": 
        return maths.cosh(require_maths_number(arg, name))
    if name == "tanh":
        return maths.tanh(require_maths_number(arg, name))
    if name == "asin":
        value = require_maths_number(arg, name)
        if value <-1 or value >1:
            raise Exception(f"asin needs a value between 1 and -1")
        else:
            return maths.asin(value)
    if name == "acos":
        value = require_maths_number(arg, name)
        if value <-1 or value >1:
            raise Exception(f"acos needs a value between 1 and -1")
        else:
            return maths.acos(value)
    if name == "atan":
        return maths.atan(require_maths_number(arg, name))
    if name == "asec":
        value = require_maths_number(arg, name)
        if not (value>=1 or value <=-1):
            raise Exception(f"asec needs a value greater than 1 or less than minus 1")
        else:
            return maths.acos(1/value)
    if name == "acsc":
        value= require_maths_number(arg, name)
        if not(value >=1 or value <= -1):
            raise Exception(f"acsc needs a value greater than 1 or less than minus 1")
        else:
            return maths.asin(1/value)
    if name == "acot":
        value = require_maths_number(arg, name)
        return maths.atan2(1, value)
    #The unary string builtins finish immediately because  they do not need partial application
    if name == "upper":
        return require_string(arg, name).upper()
    if name == "lower":
        return require_string(arg, name).lower()
    if name == "trim":
        return require_string(arg, name).strip()
    if name == "words":
        return require_string(arg, name).split()
    if name == "chars":
        text = require_string(arg, name)
        return list(text)
    if name == "capitalise":
        return require_string(arg, name).capitalize()
    if name == "title":
        return require_string(arg, name).title()
    if name == "is_alpha":
        text = require_string(arg, name)
        if text.isalpha():
            return True
        else:
            return False
    if name == "is_digit":
        text = require_string(arg, name)
        if text.isdigit():
            return True
        else:
            return False
    if name == "is_space":
        text = require_string(arg, name)
        if text.isspace():
            return True
        else:
            return False
    if name == "ord":
        text = require_string(arg, name)
        if len(text) != 1:
            raise Exception(f"ord needs exactly one character")
        return ord(text)
    if name == "chr":
        code = require_integer(arg, name)
        try:
            return chr(code)
        except Exception:
            raise Exception(f"chr cannot convert that value")
    #len supports both lists and strings because both are ordered collections with a meaningful length
    if name == "len":
        if isinstance(arg, list) or isinstance(arg, str):
            return len(arg)
        raise Exception(f"len needs a list or a string")
    if name == "is_empty":
        items = require_list(arg,name)
        if len(items) == 0:
            return True
        else:
            return False
    if name == "head":
        items = require_non_empty_list(arg, name)
        return items[0]
    if name == "tail":
        items = require_non_empty_list(arg, name)
        return items[1:]
    if name == "last":
        items = require_non_empty_list(arg, name)
        return items[-1]
    if name == "init":
        items = require_non_empty_list(arg, name)
        return items[:-1]
    if name == "reverse":
        items = require_list(arg, name)
        return items[::-1]
    #sum is numeric only; booleans are rejected by the shared numeric checker even though Python treats them as numbers
    if name == "sum":
        items= require_list(arg, name)
        total = 0
        for item in items:
            total += require_maths_number(item, name)
        return total
    #set means ordered deduplication
    #Equality scanning is deliberate because Tau lists can contain unhashable values such as nested lists
    if name == "set":
        items = require_list(arg, name)
        result = []
        for item in items:
            if item not in result:
                result.append(item)
        return result

    #sort accepts either one consistent numeric family or strings, but not a mixture
    #<ixingf would make the orderingmeaningless, and would have a bunch of type errors
    if name == "sort":
        items = require_list(arg, name)
        if items ==[]:
            return items
        saw_number = False
        saw_string = False
        for item in items:
            if isinstance(item, str):
                saw_string = True
            elif (isinstance(item, float) or isinstance(item, int)) and not isinstance(item, bool):
                saw_number = True
            else:
                raise Exception(f"sort needs a list of numbers or strings")
        if saw_number and saw_string:
            raise Exception(f"sort needs only numbers or only strings")
        sorted_items = sorted(items)
        return sorted_items

    #concat flattens exactly one level, so nezted lists inside the inner lists remain intact
    if name == "concat":
        outer = require_list(arg, name)
        result = []
        for inner in outer:
            if not isinstance(inner, list):
                raise Exception(f"concat needs a list of lists")
            result.extend(inner)
        return result

    #enumerate uses two-element lists so its pair representation matches zip
    if name == "enumerate":
        items = require_list(arg, name)
        result = []
        index = 0
        for item in items:
            result.append([index, item])
            index +=1 
        return result
    
    #multi-arg builtins start partial application, the first call simply collects the argument
    if name in BUILTIN_ARITY:
        return Partial(name, (arg,))
    else:
        raise Exception(f"unknown builtin {name}") #All builtins are defined above, and so if it doesn't match it, then an error is thrown


#appllies any callable value: builtin runs call_builtin , Partial collects another arg, and closure binds param and runs its body
def call_value(func, arg):
    if isinstance(func, Builtin):
        return call_builtin(func.name, arg)
    if isinstance(func, Partial):
        return func.step(arg)
    if isinstance(func, closure):
        callEnv = {**func.env}
        callEnv[func.param] = arg
        return run_program(func.body, callEnv)[0]
    raise Exception(f"calling non-function")


#Moved from machine.py to evaluator.py to fix the circular dependecy crash that would have otherwise occurred when machine.py tried to call rpn.py (as rpn.py is calling stuff from machine.py as well)
#operator calculations
#shared with the evaluator so both engines agree on operator usage
def apply_op(op, left, right):
    if op == "/":
        if right == 0:
            raise Exception(f"division by {right} error")
        return left/right
    #++ appends rather than adds - lists concatenate, and non-lists get wrapped so anythign can be appended to a list
    if op == "++":
        if isinstance(left, list):
            l = left
        else:
            l = [left]
        if isinstance(right, list):
            r = right
        else:
            r = [right]
        return l + r
    if op == "+":
        if isinstance(left, str) or isinstance(right, str):
            return str(left) + str(right)
        return left + right
    if op == "-":
        return left - right
    if op =="*":
        return left * right
    #Power uses python's normal exponentiation semantics, including float and negative exponents
    #Complex results are rejected for now, as Tau's numeric model currently only includes real integers and floats. They will be added later on
    if op == "**":
        result = left ** right
        if isinstance(result, complex):
            raise Exception(f"power produced a complex number {result}, which Tau does not support")
        return result
    #Floor division divides first then rounds downwards, so negative results move away from zero
    if op == "//":
        if right == 0:
            raise Exception(f"division by 0 error")
        return left //right
    #Remainder is the infix form of the same operation exposed by the mod builtin
    if op == "%":
        if right == 0:
            raise Exception(f"division by 0 error")
        return left % right
    if op =="==":
        return left == right
    if op =="!=":
        return left != right
    if op=="<":
        return left < right
    if op ==">":
        return left > right
    if op == "<=":
        return left <= right
    if op == ">=":
        return left >= right
    raise Exception(f"unknown operator")



#Matches one pattern agains one runtime value
#Returns a binding dictionary on success and None on failure (which is an important distinction, as a wildcard legitimately succeeds with an EMPTY binding dictionary)
def match_pattern(pattern, value):
    if isinstance(pattern, ConstructorPattern):
        if not isinstance(value, TauADT):
            return None
        if pattern.tag != value.tag:
            return None
        if len(pattern.fields) != len(value.fields):
            return None
        bindings = {}
        for index in range(len(pattern.fields)):
            field_pattern = pattern.fields[index]
            field_value = value.fields[index]
            if isinstance(field_pattern, PatternVar):
                bindings[field_pattern.name] = field_value

            #PatternWildcard intentionally binds nothing

        return bindings

    #Tuple patterns match only tuple runtime valuies
    #The tuple size is part of the pattern, so incorrect arity fails rather than partially binding
    if isinstance(pattern, TuplePattern):
        if not isinstance(value, tuple):
            return None
        if len(pattern.fields) != len(value):
            return None
        bindings = {}
        for index in range(0, len(pattern.fields)):
            field_pattern = pattern.fields[index]
            field_value = value[index]
            if isinstance(field_pattern, PatternVar):
                bindings[field_pattern.name] = field_value

            #PatternWilcard intentionally bindings nothing
        return bindings
    if isinstance(pattern, PatternVar):
        return {pattern.name:value}
    if isinstance(pattern, PatternWildcard):
        return {}
    return None


#evaluate() handles the expressions
#evaluates a single AST node -> a value
# env is a dictionary (name -> value) that holds all the current bindings
#Bin op evaluates its own subtrees, which is what makes it a recursive tree walk
def evaluate(node, env):
    #spec needs interleaved machine states, so the naive tree walk evaluator cannot run it. It therefore proactively rejects it rather than crashing or evaluating it incorrectly.
    if isinstance(node, Spec):
        raise Exception(f"spec is only supported by machine engine due to naive evaluator not having the necessary architecture. Please either use the machine, or remove spec from your program")
    #Evaluating a lambda creates a closure that captures the current environment
    if isinstance(node, Lambda):
        return closure(node.param, node.body, env)
    #Evaluates the function and argument, then runs the function body with that argument bound to its parameter 
    if isinstance(node, Call):
        func = evaluate(node.func, env)
        arg = evaluate(node.arg, env)
        return call_value(func, arg)
    if isinstance(node, Number):
        return node.value #literals evaluate to themselves
    if isinstance(node, Bool):
        return node.value #boolean literals also evaluate to themselves
    if isinstance(node, Str):
        return node.value
    #each element is evaluated, and the results collected into a list value
    if isinstance(node, List):
        return [evaluate(element, env) for element in node.elements]

    #Tuple expressions evaluate their fields strictly left to right
    #the result is a python tuple rather than a list becasue Tau tuples are immuatable
    #Structural equality then comes directly from Python tuple equality
    if isinstance(node, Tuple):
        evaluated_fields = []
        for field in node.fields:
            evaluated_fields.append(evaluate(field, env))
        return tuple(evaluated_fields)
    if isinstance(node, ADTConstructor):
        evaluated_fields = []

        #evaluate positional fields strictly left to right before creating the immutable tagged value
        for field in node.fields:
            evaluated_fields.append(evaluate(field, env))
        return TauADT(node.tag, tuple(evaluated_fields))
    if isinstance(node, Match):
        target = evaluate(node.value, env)  #The target evaluates once and only once
        for arm in node.arms:
            bindings = match_pattern(arm.pattern, target)

            #wildchard matches llegitemately produce an empty dictionary
            if bindings is not None:
                arm_env = {**env}
                arm_env.update(bindings)
                
                #arm bindings are local becasue only this copied environment is used
                return run_program(arm.body, arm_env)[0]
        raise Exception(f"no matching pattern at line {node.line}, column {node.col}")
    if isinstance(node, If):
        cond  = evaluate(node.cond,env) #evaluates the condition first
        if cond:
            return evaluate(node.then, env) #truthy, so the the then branch only
        elif node.else_branch is not None:
            return evaluate(node.else_branch, env) #falsy, so the else branch only (which may be a nested if branch)
        return None
    if isinstance(node, Var):
        if node.name in env:
            return env[node.name] #Looks up the binding from env
        else:
            raise Exception(f"undefined variable {node.name} at line {node.line}, col {node.col}")
            #Uses the nodes position to point at the source
    if isinstance(node, BinOp):
        left = evaluate(node.left, env) #evaluates both sides first
        right = evaluate(node.right, env) #then applies the operator
        return apply_op(node.op, left, right)



#run_programs() handles the statements and env
#It runs the list of statements, and then returns the result
#"Let" is part of run_program and not evaluate because it updates env, which only a statement can do
def run_program(statements, env):
    #Every program starts with the builtin bound, so user bindings can still shadow them, since env is merged OVER builtins, not theother way round
    env = {**BUILTINS,**env}
    result = None
    for statement in statements:
        if isinstance(statement, Let):
            value = evaluate(statement.value, env) #The RHS still sees the old env
            #if the bound value is a function, then its name goes inside its OWN captured env, so a let-bound lambda can still call itself recursively.
            if isinstance(value, closure):
                value.env = {**env, statement.name : value}
            env = {**env, statement.name: value} #This is the new dict, which never mutates
            result = value
        #Binds the name inside the closure's OWN captured env (but not a mutation of the old env), which is what lets functions call themselves recursively.
        elif isinstance(statement, FnDef):
            newClosure = closure(statement.param, statement.body, env)
            newEnv = {**env}
            newClosure.env = newEnv
            newEnv[statement.name] =  newClosure
            env = newEnv
            result = newClosure
        #checkpoint pushes a snaphsot of the curret env onto the <trail> list stored inside env itself, hard capped at 100
        elif isinstance(statement, Checkpoint):
            try:
                trail = env["<trail>"]
            except:
                trail = []
            if len(trail) >= 100:
                raise Exception(f"checkpoint limit reached")
            env = {**env, "<trail>":trail + [env]}
            result  = None
        #rewind restores the most recent snapshot; the trail is rpeserved so that the checkpoint remains reachable
        elif isinstance(statement, Rewind):
            try:
                trail = env["<trail>"]
            except:
                trail = []
            if trail == []:
                raise Exception(f"reqind with no checkpoint")
            env = {**trail[-1], "<trail>": trail}
            result = None
            
        else:
            result = evaluate(statement, env) #This is a plain expression, so its just its value
    return result, env #the env is returned, so that the REPL has "memory", and can keep previous bindings in its "memory"