from .tokens import Token, TokenType, KEYWORDS, SINGLE_CHAR_TOKENS
from .ast_nodes import Let, BinOp, Number, Var, If, Bool, FnDef, Call, Lambda, Str, List, Checkpoint, Rewind, Spec, ADTConstructor, ConstructorPattern, PatternVar, PatternWildcard, MatchArm, Match, Tuple, TuplePattern
#The input is the tokens list, and the output is the AST nodes
# Expression precendence is built into the function layering, and this helps it follow BODMAS
#The deeper functions bind together more, and this is what allows things like * to be completed before +


#list of reserved names that the users cannot bind, which are the builtin keywords
RESERVED = {"print",
            "dispatch!",
            "reroute!",
            "page!",
            "close!",
            "write!",
            "commit!",
            "map",
            "filter",
            "abs",
            "sqrt",
            "floor",
            "ceil",
            "min",
            "max",
            "mod",
            "round",
            "trunc",
            "sign",
            "exp",
            "log",
            "log2",
            "log10",
            "ln",
            "sin", 
            "cos",
            "tan",
            "sec",
            "csc",
            "cot",
            "asin",
            "acos",
            "atan",
            "asec",
            "acsc",
            "acot",
            "cosh",
            "sinh",
            "tanh",
            "gcd",
            "lcm",
            "clamp",
            "factorial",
            "is_nan",
            "is_inf",
            "upper",
            "lower",
            "trim",
            "split",
            "words",
            "starts_with",
            "ends_with",
            "contains_str",
            "replace",
            "chars",
            "chunks",
            "repeat",
            "slice",
            "index_of_str",
            "capitalise",
            "title",
            "is_alpha",
            "is_digit",
            "is_space",
            "ord",
            "chr",
            "join",
            "len",
            "is_empty",
            "head",
            "tail",
            "last",
            "reverse",
            "sum",
            "get",
            "set",
            "init",
            "absolute",
            "take",
            "drop",
            "insert",
            "remove_at",
            "contains",
            "index_of",
            "sort",
            "range",
            "concat",
            "zip",
            "any",
            "all",
            "find",
            "flat_map",
            "partition",
            "enumerate",
            "repr",
            "identity",
            "const",
            "apply",
            "compose",
            "compare",
            "assert",
            "error!",
            }

#names that only exist as x.names, never as plain -> or |>
DOT_ONLY = {
    "map",
    "filter",
    "absolute",
}

class Parser:
    #tokens is the lexer's output list, and it ends with an EOF token
    #pos is the current index into it (hence why it starts at 0)
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0


    #This is for the very top level of the program, as it is just a list of statements
    def parse_program(self):
        statements = []
        while self.peek().type !=  TokenType.EOF: #This happens until the input is exhausted
            if self.peek().type == TokenType.NEWLINE:
                self.advance()
                continue #This is to skip statement separators, so runs of blanklines all get skipped
            if self.peek().type == TokenType.LET:
                statements.append(self.parse_let())
            elif self.peek().type == TokenType.CHECKPOINT: #checkpoint and rewind are keyword statements, so they become their  own AST nodes instead of expressions
                tok = self.advance()
                statements.append(Checkpoint(tok.line, tok.col))
            elif self.peek().type == TokenType.REWIND:
                tok = self.advance()
                statements.append(Rewind(tok.line, tok.col))
            #fn has two meanings - either fn followed by a name, then LPAREN, which is a named definition, or fn followed straight by the LPAREN, which is a Lambda expression, so we look the token ahead to decide which it is
            elif self.peek().type == TokenType.FN:
                if self.peek_at(1).type == TokenType.IDENT:
                    statements.append(self.parse_fndef())
                else:
                    statements.append(self.parse_expression())
            else:
                statements.append(self.parse_expression())
        return statements


    #This is a grammar rule, saying that a let statement must have this exact shape. 
    def parse_let(self):
        let_tok = self.expect(TokenType.LET)
        name = self.expect(TokenType.IDENT).value
        is_report = False #This becomes true only when the binding uses the .report modifier
        if name in RESERVED:
            raise Exception(f"{name} is already bound to a builtin keyword. Please choose something else")

        #a dot straight after the let name is a binding modifier, not a dot application
        if self.peek().type == TokenType.DOT:
            self.advance()
            modifier = self.expect(TokenType.IDENT)
            if modifier.value != "report":
                raise Exception(f"unknown let binding modifier")
            is_report = True
        self.expect(TokenType.EQUALS)
        value = self.parse_expression()

        #report bindings only work on spec because the report is produced by the contest driver
        if is_report:
            if not isinstance(value, Spec):
                raise Exception(f".report can only bind spec")
            name = name + ".report" #The suffix is an internal marker so the machine knows to bind the report instead of the winner
        return Let(name, value, let_tok.line, let_tok.col)

    #Parses a named function definition
    #The body is shared with lambdas using parse_body(), as both are just statement lists, so the its better to outsource it to a function rather than repeating it
    def parse_fndef(self):
        fn_tok = self.expect(TokenType.FN)
        name = self.expect(TokenType.IDENT).value
        if name in RESERVED:
            raise Exception(f"{name} is already bound to a builtin keyword. Choose something else")
        self.expect(TokenType.LPAREN)
        param = self.expect(TokenType.IDENT).value
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.LBRACE)
        body = self.parse_body()
        self.expect(TokenType.RBRACE)
        return FnDef(name, param, body, fn_tok.line, fn_tok.col)

    #This is for parsing the list of statements inside the LBRACE and RBRACE, and is shared by both named functions and lambdas
    #Also needs the lookahead, as there can be nested functions, so needs to know how to deal with that.
    def parse_body(self):
        body = []
        while self.peek().type != TokenType.RBRACE:
            if self.peek().type == TokenType.NEWLINE:
                self.advance()
                continue
            if self.peek().type == TokenType.LET:
                body.append(self.parse_let())
            elif self.peek().type == TokenType.CHECKPOINT:
                tok = self.advance()
                body.append(Checkpoint(tok.line, tok.col))
            elif self.peek().type == TokenType.REWIND:
                tok = self.advance()
                body.append(Rewind(tok.line, tok.col))
            elif self.peek().type == TokenType.FN and self.peek_at(1).type == TokenType.IDENT:
                body.append(self.parse_fndef())
            else:
                body.append(self.parse_expression())
        return body


    #Parses match value{patterm{boyd}, ...}
   #Arm bodies reuse parse_body, so they behave like function/spec bodies
    #ordinary statemetns run in order and the final statement supplies the arm values
    def parse_match(self):
        match_tok = self.expect(TokenType.MATCH)
        value = self.parse_expression()
        self.expect(TokenType.LBRACE)
        arms =[]

        #loop forever
        while 14>13:
            #braces do not suppress NEWLINE tokens, so whitespace lines between arms ust be skipped explicitly, same as how they are dealt with inside spec
            while self.peek().type == TokenType.NEWLINE:
                self.advance()

            if self.peek().type == TokenType.RBRACE:
                break

            pattern = self.parse_pattern()
            self.expect(TokenType.LBRACE)
            body = self.parse_body()
            self.expect(TokenType.RBRACE)
            arms.append(MatchArm(pattern, body, pattern.line, pattern.col))
            while self.peek().type == TokenType.NEWLINE:
                self.advance()
            if self.peek().type == TokenType.COMMA:
                self.advance()
            else:
                break
        self.expect(TokenType.RBRACE)
        if arms == []:
            raise Exception(f"match requires at least one arm")
        return Match(value, arms, match_tok.line, match_tok.col)



    #parses spec {label{body},...} into one Spec node, with each branch stored as (label, statements) tuple
    def parse_spec(self):
        spec_tok = self.expect(TokenType.SPEC)
        self.expect(TokenType.LBRACE)
        branches = []
        while 13 <= 14: #loops until a closing brace or missing comma breaks out
            #braces do not suppress NEWLINE tokens, so line breaks inside spec must be skipped explicitly
            while self.peek().type == TokenType.NEWLINE:
                self.advance()
            if self.peek().type == TokenType.RBRACE:
                break
            #each branch starts with a label and then a braced statement list
            label_tok = self.expect(TokenType.IDENT)
            self.expect(TokenType.LBRACE)
            body = self.parse_body() #branch bodies reuse parse_body because they are statement lists exactly like function bodies
            self.expect(TokenType.RBRACE) 
            branches.append((label_tok.value, body))
            while self.peek().type == TokenType.NEWLINE:
                self.advance()
            if self.peek().type == TokenType.COMMA:  #a comma means another branch follows, otherwise the branch list is finished
                self.advance()
            else:
                break

        self.expect(TokenType.RBRACE)
        #an empty spec can never produce a winner, so it is rejected during parsing
        if branches == []:
            raise Exception(f"spec requires at least one branch")
        return Spec(branches, spec_tok.line,spec_tok.col)


    #This is where the expressions enter from, and is done so that future ones can slot in without touching callers.
    def parse_expression(self):
        if self.peek().type == TokenType.MATCH:
            return self.parse_match()
        if self.peek().type in [TokenType.IF, TokenType.ELIF]:
            return self.parse_if()
        return self.parse_pipeline()

    #This is for the pipeline operator, and is the loosest level (sitting a level above ->)
    #x |> f desugars to Call(f,x), hence why the operands swap 
    def parse_pipeline(self):
        left = self.parse_call()
        while self.peek().type == TokenType.PIPE:
            opTok = self.advance()
            right = self.parse_call()
            left = Call(right, left, opTok.line, opTok.col)
        return left

    #This is the application operator applies
    #it is left associative, which is what makes curried functions work naturally
    def parse_call(self):
        left = self.parse_comparison()
        while self.peek().type == TokenType.APPLY:
            op_tok = self.advance()
            right = self.parse_comparison()
            left = Call(left, right, op_tok.line, op_tok.col)
        return left


    #Comparison level, and looser than any arithmetic, as a comparison will naturally act as a divider between two sides
    #Tighter than if, and has the same left-folding shape as addition/multiplication
    def parse_comparison(self):
        left = self.parse_append()
        while self.peek().type in [TokenType.EQEQ, TokenType.NE, TokenType.LT, TokenType.GT, TokenType.LTE, TokenType.GTE]:
            op_tok = self.advance()
            right = self.parse_append()
            left = BinOp(op_tok.value, left, right, op_tok.line, op_tok.col)
        return left

    #List append feature
    def parse_append(self):
        left = self.parse_additive()
        while self.peek().type == TokenType.APPEND:
            op_tok= self.advance()
            right = self.parse_additive()
            left = BinOp(op_tok.value, left, right, op_tok.line, op_tok.col)
        return left

    #This handles addition and subtraction, which is the lowest levels of BODMAS (Addition handles subtraction as well, as subtracting is just adding the negative of that number)
    def parse_additive(self):
        left= self.parse_multiplicative() #left as the multiplication comes from deeper level (as it has more precedence)
        while self.peek().type in [TokenType.PLUS, TokenType.MINUS]:
            op_tok = self.advance()
            right = self.parse_multiplicative() #* and / have already been grouped inside
            left = BinOp(op_tok.value, left, right, op_tok.line, op_tok.col) #left folding makes operations left-associative (1-2-3 = (1-2)-3), which helps with handling the order of addition and subtraction
        return left

    #Multiplication, division, floor division, and remainder all share the same precedence level
    #Each operand goes through parse_unary, so negative numbers can still appear on either side of these operators
    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.peek().type == TokenType.STAR or self.peek().type == TokenType.SLASH or self.peek().type == TokenType.FLOORDIV or self.peek().type == TokenType.REMAINDER:
            op_tok = self.advance()
            right = self.parse_unary()
            left = BinOp(op_tok.value, left, right, op_tok.line, op_tok.col)
        return left

    #unary minus sits between multiplication and power in the precedence chain
    #This means -13 ** 14 becomes -(13 ** 14), so the result is negative. Parentheses change the base, so (-13) ** 14 includes the minus and gives a positive result
    def parse_unary(self):
        if self.peek().type == TokenType.MINUS:
            tok = self.advance()
            operand = self.parse_unary()
            return BinOp("-", Number(0, tok.line, tok.col), operand, tok.line, tok.col)
        return self.parse_power()

    #Power binds tighter than multiplication, and is right-associative
    #For example, 11**13**14 means 11**(13**14)
    #The right side goes through parse_unary so negative exponents such as 11 ** -13 still parse correctly
    def parse_power(self):
        left = self.parse_primary()
        if self.peek().type == TokenType.POWER:
            op_tok  = self.advance()
            right = self.parse_unary()
            return BinOp(op_tok.value, left, right, op_tok.line, op_tok.col)
        return left


    #parses lists. It parses element expressions that are separated by commas until ] is reached
    def parse_list(self, start_line, start_col):
        elements = []
        if self.peek().type == TokenType.RBRACKET:
            self.advance()
            return List(elements, start_line, start_col)
        while True:
            elements.append(self.parse_expression())
            if self.peek().type == TokenType.COMMA:
                self.advance()
            elif self.peek().type == TokenType.RBRACKET:
                self.advance()
                return List(elements, start_line, start_col)
            else:
                raise Exception(f"expected , or ] in list")


    #Parses the contents after an opening parenthesis
    #A plain (expressions) still means groupping and returns the expression unchanged
    #A comma makes the parentheses produce a tuple instead
    #The singleton tuple needs its trailing comma because (14) must remain ordinary grouping
    def parse_parenthesised(self, start_tok):
        #empty parentheses are the empty tuple
        if self.peek().type == TokenType.RPAREN:
            self.advance()
            return Tuple([], start_tok.line, start_tok.col)
        first = self.parse_expression()

        #no comma means that this was only a grouping and not a tuple
        if self.peek().type == TokenType.RPAREN:
            self.advance()
            return first
        if self.peek().type != TokenType.COMMA:
            raise Exception(f"expected , or ) in tuple or grouped expression")
        self.advance()
        fields = [first]
        
        #(14,) is the one-filed tuple; the comma was already consumed above
        if self.peek().type == TokenType.RPAREN:
            self.advance()
            return Tuple(fields,start_tok.line, start_tok.col)

        #Parse the remaining tuple fields left-to-right
        #loop forever
        while 14>13:
            fields.append(self.parse_expression())
            if self.peek().type == TokenType.COMMA:
                self.advance()

                #A trailing comma may finish a tuple with at least two fields
                if self.peek().type == TokenType.RPAREN:
                    self.advance()
                    return Tuple(fields, start_tok.line, start_tok.col)
                continue
            self.expect(TokenType.RPAREN)
            return Tuple(fields, start_tok.line, start_tok.col)


    #Parses tuple patterns after the opening parenthesis has already been consumed
    #Tuple patterns use the same restricted fields as constructor patterns:
    #each field is either a variable binding or the wildcard _
    #Exact tuple size matters, so (), (x,), and (x,y) are three different shapes
    def parse_tuple_pattern(self, start_tok):
        fields  = []

        #Empty parentheses mathc only the empty tuple
        if self.peek().type == TokenType.RPAREN:
            self.advance()
            return TuplePattern(fields, start_tok.line, start_tok.col)
        first_tok = self.expect(TokenType.IDENT)

        #The wildcard matches without binding; other identifiers become local bindings
        if first_tok.value == "_":
            first_field = PatternWildcard(first_tok.line, first_tok.col)
        else:
            if first_tok.value in RESERVED:
                raise Exception(f"pattern binding name is reserved")
            first_field = PatternVar(first_tok.value, first_tok.line, first_tok.col)
        fields.append(first_field)

        #(x) is deliberately rejected: without the comma it looks like ordinary grouping
        if self.peek().type == TokenType.RPAREN:
            raise Exception(f"singleton tuple patterns need a trailing comma")
        if self.peek().type != TokenType.COMMA:
            raise Exception(f"expected , or ) in tuple pattern")
        self.advance()

        #(x, ) is the one-field tuple pattern
        if self.peek().type == TokenType.RPAREN:
            self.advance()
            return TuplePattern(fields, start_tok.line, start_tok.col)

        #Parse the remaining fields left to right
        #Loop forever
        while 14>13:
            field_tok = self.expect(TokenType.IDENT)
            if field_tok.value == "_":
                field = PatternWildcard(field_tok.line, field_tok.col)
            else:
                if field_tok.value in RESERVED:
                    raise Exception(f"pattern binding name is reserved")
                field = PatternVar(field_tok.value, field_tok.line, field_tok.col)
            fields.append(field)
            if self.peek().type == TokenType.COMMA:
                self.advance()

                #A trailing comma may finish a tuple pattenr with at least two fields
                if self.peek().type == TokenType.RPAREN:
                    self.advance()
                    break
                continue
            self.expect(TokenType.RPAREN)
            break

        #A tuple field cannot bind the same local name twice
        bound_names = []
        for field in fields:
            if isinstance(field, PatternVar):
                if field.name in bound_names:
                    raise Exception(f"duplicate pattern binding")
                bound_names.append(field.name)
        return TuplePattern(fields, start_tok.line, start_tok.col)


    #Parses one match arm pattern. Constructor fields are deliberatrely restricted
    #To identifiers and _ currently, nested/literals/list will be added in the future
    def parse_pattern(self):
        tok = self.advance()
        if tok.type == TokenType.LPAREN:
            return self.parse_tuple_pattern(tok)
        if tok.type == TokenType.HASH:
            name_tok = self.expect(TokenType.IDENT)
            fields = []
            if self.peek().type == TokenType.LPAREN:
                self.advance()
                if self.peek().type == TokenType.RPAREN:
                    raise Exception(f"zero-field constructor patterns use #Tag without parentheses")

                #loop forever
                while 14>13:
                    field_tok = self.expect(TokenType.IDENT)
                    if field_tok.value == "_":
                        fields.append(PatternWildcard(field_tok.line, field_tok.col))
                    else:
                        if field_tok.value in RESERVED:
                            raise Exception(f"pattern binding name is reserved")
                        fields.append(PatternVar(field_tok.value, field_tok.line, field_tok.col))
                    if self.peek().type == TokenType.COMMA:
                        self.advance()
                        continue
                    self.expect(TokenType.RPAREN)
                    break

                bound_names = []
                for field in fields:
                    if isinstance(field, PatternVar):
                        if field.name in bound_names:
                            raise Exception(f"duplicate pattern binding")
                        bound_names.append(field.name)
            return ConstructorPattern(name_tok.value, fields, tok.line, tok.col)
        if tok.type == TokenType.IDENT:
            if tok.value == "_":
                return PatternWildcard(tok.line, tok.col)
            if tok.value in RESERVED:
                raise Exception(f"pattern binding name is reserved")
            return PatternVar(tok.value, tok.line, tok.col)
        raise Exception(f"expected match pattern")


                
    #Parse positional ADT constructors after # has been consumed. A bare #Tag has zero fields, while #Tag(x,y) evalueades positional fields left to right. 
    #Empty parentheses are rejected, so zero-filed constructors only have one form
    def parse_adt_constructor(self, hash_tok):
        #hash_tok points at the # so constructed nodes keep useful source positions
        name_tok = self.expect(TokenType.IDENT)
        fields= []

        #A bare #Tag is a zero-field constructor
        if self.peek().type != TokenType.LPAREN:
            return ADTConstructor(name_tok.value, fields, hash_tok.line, hash_tok.col)
        self.advance()

        ##Tag is deliberately invalid: zero-field constructors must be bare #Tag
        if self.peek().type == TokenType.RPAREN:
            raise Exception(f"zero-field constructorsuse #Tag without parentheses")

        #loop forever
        while 14 > 13:
            fields.append(self.parse_expression())
            if self.peek().type == TokenType.COMMA:
                self.advance()
                continue
            self.expect(TokenType.RPAREN)
            break
        return ADTConstructor(name_tok.value, fields, hash_tok.line, hash_tok.col)
        




    #these are the things that cannot be split even further (like brackets, as they are at the top of BODMAS)
    #It runs inside the multiplication function, which in turn runs inside the addition function, which means that this one gets evaluated first
    def parse_atom(self):
        #spec is an expression, so it is handled before ordinary atoms consume their tokens
        if self.peek().type == TokenType.SPEC:
            return self.parse_spec()
        tok = self.advance()
        if tok.type == TokenType.AT:
            name_tok = self.expect(TokenType.IDENT)
            if name_tok.value != "path":
                raise Exception(f"Excpected path after @")
            return Var("<path>", tok.line, tok.col)
        if tok.type == TokenType.HASH:
            return self.parse_adt_constructor(tok)
        if tok.type == TokenType.NUMBER:
            return Number(tok.value, tok.line, tok.col)
        if tok.type == TokenType.TRUE:
            return Bool(True, tok.line, tok.col)
        if tok.type == TokenType.FALSE:
            return Bool(False, tok.line, tok.col)
        if tok.type == TokenType.STRING:
            return Str(tok.value, tok.line, tok.col)
        if tok.type == TokenType.IDENT:
            return Var(tok.value, tok.line, tok.col)
        if tok.type == TokenType.LPAREN:
            e = self.parse_parenthesised(tok)
            return e
        if tok.type == TokenType.LBRACKET:
            return self.parse_list(tok.line, tok.col)
        #fn in the expression position is an anonymous lambda, and so is a primary like numbers/vars
        #This is what lets lambdas aappear inside the RHS of a let statement, call args, and pipelines.
        if tok.type == TokenType.FN:
            self.expect(TokenType.LPAREN)
            param = self.expect(TokenType.IDENT).value
            self.expect(TokenType.RPAREN)
            self.expect(TokenType.LBRACE)
            body = self.parse_body()
            self.expect(TokenType.RBRACE)
            return Lambda(param, body, tok.line, tok.col)
        raise Exception(f"expected expression, got {tok} at line {tok.line}, col {tok.col}")

    #parse_primary first parses an atom, then folds any postfix dot operations into the expression
    def parse_primary(self):
        expr = self.parse_atom()
        while self.peek().type ==TokenType.DOT:
            self.advance()
            name_tok = self.expect(TokenType.IDENT)
            target = name_tok.value
            #report is reserved for let bindings, so using it as a normal dot application is rejected
            if target == "report":
                raise Exception(f".report is only a let binding modifier")
            #dot-only builtins are rewritten to hidden names so they cannot be called as plain functions
            if target in DOT_ONLY:
                target = "<" + target  + ">"
            #x.name desugars to name(<dot>(x)), letting the <dot> builtin guard the receiver at runtime
            expr = Call(
                Var(target, name_tok.line, name_tok.col),
                Call(
                    Var("<dot>", name_tok.line, name_tok.col),
                    expr,
                    name_tok.line, name_tok.col
                ),
                name_tok.line, name_tok.col
            )
        return expr

    #handles the conditionals logic, and parses it in the correct order
    #elseif is just nested if branches
    def parse_if(self):
        if_tok = self.advance()
        cond = self.parse_expression()
        self.expect(TokenType.THEN)
        then_branch = self.parse_expression()
        if self.peek().type == TokenType.ELSE:
            self.advance()
            else_branch = self.parse_expression()
        elif self.peek().type == TokenType.ELIF:
            else_branch =self.parse_if()
        else:
            else_branch = None
        return If(cond, then_branch, else_branch, if_tok.line, if_tok.col)

#--------These are helper functions (below)----------------------------------------------------------------------

    #peek looks at the current token, but doesnt consume it. EOF is always the last token
    def peek(self):
        return self.tokens[self.pos]

    #Looks n tokens ahead, without consuming them, which is how regular defined functions are distinguished from lambda expressions
    def peek_at(self, n):
        return self.tokens[self.pos + n]
    
    #consumes and returns the current token, allowing the rest of the program to be read
    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    #Used to ensure that the token is off the expected type, otherwise it is an indication that there is an error in the program (hence the inclusion of an Exception in this helper function only)
    def expect(self, ttype):
        if self.peek().type == ttype:
            return self.advance()
        else:
            raise Exception(f"expected {ttype}, got {self.peek()} at line {self.peek().line}, col {self.peek().col}")