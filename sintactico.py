"""
MÓDULO: sintactico.py
PROYECTO FINAL: COMPILADORES - FASE 2
(Plantilla)

Analizador Sintáctico Descendente Recursivo. Cada regla de la gramática
(ver GRAMATICA.md) corresponde a un método de la clase Parser.

Nota: no se llama parser.py porque en Python 3.8 y 3.9 existe un módulo
estándar con ese nombre que tiene prioridad al hacer el import.
"""

from typing import List, Optional, Tuple

from lexer import Token

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class ASTNode:
    """Nodo del Árbol de Sintaxis Abstracta (AST)."""

    def __init__(self, kind: str, value: Optional[str] = None,
                 children: Optional[List['ASTNode']] = None, line: int = 0, column: int = 0):
        self.kind = kind            # Tipo de nodo: 'Programa', 'If', 'OpBinaria', ...
        self.value = value          # Dato asociado: nombre, operador, literal...
        self.children = children or []
        self.line = line            # Posición del token de origen (para la Fase 3)
        self.column = column

    def pretty(self, prefix: str = "", is_last: bool = True, is_root: bool = True) -> str:
        """Devuelve el árbol como texto con sangría."""
        label = self.kind if self.value is None else f"{self.kind}: {self.value}"
        if is_root:
            lines, child_prefix = [label], ""
        else:
            lines = [prefix + ("└── " if is_last else "├── ") + label]
            child_prefix = prefix + ("    " if is_last else "│   ")
        for i, child in enumerate(self.children):
            lines.append(child.pretty(child_prefix, i == len(self.children) - 1, False))
        return "\n".join(lines)


class ParseError(Exception):
    """Error sintáctico detectado (se lanza para abortar la regla actual)."""

    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

# ==============================================================================
# 2. CONSTANTES DE LA GRAMÁTICA
# ==============================================================================

# Operadores, delimitadores y palabras reservadas se comparan por su LEXEMA
# (token.value) con self.check(...), así no importa cómo se llamen sus tipos
# en el lexer. Identificadores y literales se comparan por su TIPO.
LITERALS = {'INT_LITERAL': 'Entero', 'FLOAT_LITERAL': 'Flotante', 'STRING_LITERAL': 'Cadena'}

TYPES = {'int', 'float', 'string', 'void'}
STATEMENT_START = TYPES | {'if', 'while', 'for', 'return', '{', ';'}

# ==============================================================================
# 3. CLASE PRINCIPAL DEL ANALIZADOR SINTÁCTICO
# ==============================================================================

class Parser:
    """
    Analizador Sintáctico (Parser) descendente recursivo.
    Transforma una lista de Tokens en un AST y una lista de Errores Sintácticos.

    Regla general: cada regla de la gramática (GRAMATICA.md) es un método.
    Un método consume los tokens de su construcción y retorna un ASTNode;
    si encuentra un token inesperado lanza un ParseError (ver self.expect).
    """

    def __init__(self, tokens: List[Token]):
        # Se agrega un token EOF para no tener que revisar el fin de la lista.
        last = tokens[-1] if tokens else Token('EOF', '', 1, 0)
        eof = Token('EOF', '', last.line, last.column + len(last.value))
        self.tokens = list(tokens) + [eof]
        self.pos = 0
        self.errors: List[ParseError] = []

    # --------------------------------------------------------------------------
    # Utilidades
    # --------------------------------------------------------------------------

    @property
    def current(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, k: int = 1) -> Token:
        """Mira k tokens adelante sin consumirlos (lookahead)."""
        return self.tokens[min(self.pos + k, len(self.tokens) - 1)]

    def check(self, *values: str) -> bool:
        """¿El token actual es alguno de estos lexemas? (no aplica a ID ni literales)"""
        tok = self.current
        return tok.type not in ('ID', 'EOF') and tok.type not in LITERALS and tok.value in values

    def at_end(self) -> bool:
        return self.current.type == 'EOF'

    def advance(self) -> Token:
        tok = self.current
        if not self.at_end():
            self.pos += 1
        return tok

    @staticmethod
    def describe(tok: Token) -> str:
        return "fin de archivo" if tok.type == 'EOF' else f"'{tok.value}'"

    def error(self, message: str, tok: Optional[Token] = None) -> ParseError:
        tok = tok or self.current
        return ParseError(message, tok.line, tok.column)

    def expect(self, value: str, context: str = "") -> Token:
        """Consume el lexema esperado o lanza un ParseError."""
        if self.check(value):
            return self.advance()
        msg = f"Se esperaba '{value}'{' ' + context if context else ''} pero se encontró {self.describe(self.current)}"
        # Para ';' y ')' faltantes se señala justo después del token anterior,
        # que es donde el programador olvidó escribirlo.
        if value in (';', ')') and self.pos > 0:
            prev = self.tokens[self.pos - 1]
            raise ParseError(msg, prev.line, prev.column + len(prev.value))
        raise self.error(msg)

    def expect_id(self, context: str = "") -> Token:
        if self.current.type == 'ID':
            return self.advance()
        raise self.error(f"Se esperaba un identificador{' ' + context if context else ''} "
                         f"pero se encontró {self.describe(self.current)}")

    # --------------------------------------------------------------------------
    # Recuperación de errores
    # --------------------------------------------------------------------------

    def synchronize(self):
        """Recuperación en modo pánico: avanza hasta un punto seguro."""
        if self.at_end():
            return

        self.advance()

        while not self.at_end():
            previous = self.tokens[self.pos - 1]
            if previous.value == ';':
                return

            if self.check('}'):
                return

            if (
                self.current.value in STATEMENT_START
                or self.current.type == 'ID'
                or self.current.type in LITERALS
                or self.check('(', '+', '-')
            ):
                return

            self.advance()

    # --------------------------------------------------------------------------
    # programa -> ...
    # --------------------------------------------------------------------------

    def parse(self) -> Tuple[ASTNode, List[ParseError]]:
        """Analiza el programa completo y retorna (AST, errores)."""
        program = ASTNode('Programa')
        while not self.at_end():
            try:
                program.children.append(self.statement())
            except ParseError as error:
                self.errors.append(error)
                self.synchronize()
        return program, self.errors

    # --------------------------------------------------------------------------
    # Sentencias
    # --------------------------------------------------------------------------

    def statement(self) -> ASTNode:
        """Reconoce una sentencia del lenguaje."""
        if self.check('if'):
            return self.if_statement()
        if self.check('while'):
            return self.while_statement()
        if self.check('for'):
            return self.for_statement()
        if self.check('return'):
            return self.return_statement()
        if self.check('{'):
            return self.block()
        if self.check(';'):
            tok = self.advance()
            return ASTNode('SentenciaVacia', line=tok.line, column=tok.column)
        if self.current.value in TYPES:
            return self.declaration()
        return self.expression_statement()

    def declaration(self) -> ASTNode:
        """declaracion -> tipo ID (funcion | variables)"""
        type_tok = self.advance()
        name_tok = self.expect_id("después del tipo")

        if self.check('('):
            return self.function_declaration(type_tok, name_tok)

        return self.variable_declaration(type_tok, name_tok)

    def function_declaration(self, type_tok: Token, name_tok: Token) -> ASTNode:
        """funcion -> tipo ID '(' parametros? ')' bloque"""
        self.expect('(')
        params = self.parameters()
        self.expect(')', "al cerrar los parámetros")
        body = self.block()

        name = ASTNode('Variable', value=name_tok.value,
                       line=name_tok.line, column=name_tok.column)
        return ASTNode(
            'Funcion', value=type_tok.value,
            children=[name, params, body],
            line=type_tok.line, column=type_tok.column,
        )

    def variable_declaration(self, type_tok: Token, first_name: Token) -> ASTNode:
        """variables -> ID ('=' expresion)? (',' ID ('=' expresion)?)* ';'"""
        if type_tok.value == 'void':
            raise self.error("Una variable no puede declararse con tipo 'void'", type_tok)

        variables: List[ASTNode] = []
        name_tok = first_name

        while True:
            children: List[ASTNode] = []
            if self.check('='):
                self.advance()
                children.append(self.expression())

            variables.append(
                ASTNode('Variable', value=name_tok.value, children=children,
                        line=name_tok.line, column=name_tok.column)
            )

            if not self.check(','):
                break
            self.advance()
            name_tok = self.expect_id("después de ','")

        self.expect(';', "al finalizar la declaración")
        return ASTNode(
            'Declaracion', value=type_tok.value, children=variables,
            line=type_tok.line, column=type_tok.column,
        )

    def parameters(self) -> ASTNode:
        """parametros -> (tipo ID) (',' tipo ID)* | vacio"""
        params: List[ASTNode] = []

        if self.check(')'):
            return ASTNode('Parametros', children=params)

        if self.check('void') and self.peek().value == ')':
            self.advance()
            return ASTNode('Parametros', children=params)

        while True:
            if self.current.value not in TYPES or self.current.value == 'void':
                raise self.error(
                    f"Se esperaba un tipo de parámetro pero se encontró {self.describe(self.current)}"
                )

            type_tok = self.advance()
            name_tok = self.expect_id("en el parámetro")
            variable = ASTNode('Variable', value=name_tok.value,
                               line=name_tok.line, column=name_tok.column)
            params.append(
                ASTNode('Parametro', value=type_tok.value, children=[variable],
                        line=type_tok.line, column=type_tok.column)
            )

            if not self.check(','):
                break
            self.advance()

        return ASTNode('Parametros', children=params)

    def block(self) -> ASTNode:
        """bloque -> '{' sentencia* '}'"""
        tok = self.expect('{')
        children: List[ASTNode] = []

        while not self.check('}') and not self.at_end():
            try:
                children.append(self.statement())
            except ParseError as error:
                self.errors.append(error)
                if self.check('}'):
                    break
                self.synchronize()

        self.expect('}', "al cerrar el bloque")
        return ASTNode('Bloque', children=children, line=tok.line, column=tok.column)

    def expression_statement(self) -> ASTNode:
        """sentencia_expresion -> expresion ';'"""
        expr = self.expression()
        self.expect(';', "al finalizar la expresión")
        return ASTNode('SentenciaExpresion', children=[expr],
                       line=expr.line, column=expr.column)

    def while_statement(self) -> ASTNode:
        """while -> 'while' '(' expresion ')' sentencia"""
        tok = self.advance()
        self.expect('(', "después de 'while'")
        cond = self.expression()
        self.expect(')', "al cerrar la condición del 'while'")
        body = self.statement()
        return ASTNode(
            'While',
            children=[ASTNode('Condicion', children=[cond]), body],
            line=tok.line, column=tok.column,
        )

    def for_statement(self) -> ASTNode:
        """for -> 'for' '(' inicio ';' condicion ';' actualizacion ')' sentencia"""
        tok = self.advance()
        self.expect('(', "después de 'for'")

        if self.check(';'):
            semi = self.advance()
            init = ASTNode('SentenciaVacia', line=semi.line, column=semi.column)
        elif self.current.value in TYPES:
            init = self.declaration()
        else:
            expr = self.expression()
            self.expect(';', "después de la inicialización del 'for'")
            init = ASTNode('SentenciaExpresion', children=[expr],
                           line=expr.line, column=expr.column)

        if self.check(';'):
            cond = ASTNode('Entero', value='1',
                           line=self.current.line, column=self.current.column)
        else:
            cond = self.expression()
        self.expect(';', "después de la condición del 'for'")

        if self.check(')'):
            update = ASTNode('SentenciaVacia',
                             line=self.current.line, column=self.current.column)
        else:
            update = self.expression()

        self.expect(')', "al cerrar el 'for'")
        body = self.statement()

        return ASTNode(
            'For',
            children=[init, ASTNode('Condicion', children=[cond]), update, body],
            line=tok.line, column=tok.column,
        )

    def return_statement(self) -> ASTNode:
        """return -> 'return' expresion? ';'"""
        tok = self.advance()
        children: List[ASTNode] = []

        if not self.check(';'):
            children.append(self.expression())

        self.expect(';', "al finalizar el 'return'")
        return ASTNode('Return', children=children,
                       line=tok.line, column=tok.column)

    # ---------- REGLA DE EJEMPLO ----------
    def if_statement(self) -> ASTNode:
        """if -> 'if' '(' expresion ')' sentencia ('else' sentencia)?"""
        tok = self.advance()                                    # consume 'if'
        self.expect('(', "después de 'if'")
        cond = self.expression()
        self.expect(')', "al cerrar la condición del 'if'")
        children = [ASTNode('Condicion', children=[cond]),
                    ASTNode('Entonces', children=[self.statement()])]
        if self.check('else'):            # el else se asocia con el if más cercano
            self.advance()
            children.append(ASTNode('SiNo', children=[self.statement()]))
        return ASTNode('If', children=children, line=tok.line, column=tok.column)

    # --------------------------------------------------------------------------
    # Expresiones
    # --------------------------------------------------------------------------

    def expression(self) -> ASTNode:
        """expresion -> asignacion"""
        return self.assignment()

    def assignment(self) -> ASTNode:
        """asignacion -> igualdad ('=' asignacion)?"""
        left = self.equality()

        if self.check('='):
            op = self.advance()
            right = self.assignment()

            if left.kind != 'Identificador':
                raise self.error(
                    "El lado izquierdo de una asignación debe ser un identificador",
                    op,
                )

            return ASTNode(
                'Asignacion',
                value=left.value,
                children=[right],
                line=left.line,
                column=left.column,
            )

        return left

    def equality(self) -> ASTNode:
        """igualdad -> comparacion (('==' | '!=') comparacion)*"""
        node = self.comparison()

        while self.check('==', '!='):
            op = self.advance()
            right = self.comparison()
            node = ASTNode(
                'OpBinaria',
                value=op.value,
                children=[node, right],
                line=op.line,
                column=op.column,
            )

        return node

    def comparison(self) -> ASTNode:
        """comparacion -> termino (('<' | '<=' | '>' | '>=') termino)*"""
        node = self.term()

        while self.check('<', '<=', '>', '>='):
            op = self.advance()
            right = self.term()
            node = ASTNode(
                'OpBinaria',
                value=op.value,
                children=[node, right],
                line=op.line,
                column=op.column,
            )

        return node

    def term(self) -> ASTNode:
        """termino -> factor (('+' | '-') factor)*"""
        node = self.factor()

        while self.check('+', '-'):
            op = self.advance()
            right = self.factor()
            node = ASTNode(
                'OpBinaria',
                value=op.value,
                children=[node, right],
                line=op.line,
                column=op.column,
            )

        return node

    def factor(self) -> ASTNode:
        """factor -> unario (('*' | '/') unario)*"""
        node = self.unary()

        while self.check('*', '/'):
            op = self.advance()
            right = self.unary()
            node = ASTNode(
                'OpBinaria',
                value=op.value,
                children=[node, right],
                line=op.line,
                column=op.column,
            )

        return node

    def unary(self) -> ASTNode:
        """unario -> ('+' | '-') unario | llamada"""
        if self.check('+', '-'):
            op = self.advance()
            operand = self.unary()
            return ASTNode(
                'OpUnaria',
                value=op.value,
                children=[operand],
                line=op.line,
                column=op.column,
            )

        return self.call()

    def call(self) -> ASTNode:
        """llamada -> primario ('(' argumentos? ')')*"""
        node = self.primary()

        while self.check('('):
            if node.kind != 'Identificador':
                raise self.error(
                    "Solo se puede llamar a una función mediante un identificador"
                )

            self.advance()
            arguments: List[ASTNode] = []

            if not self.check(')'):
                while True:
                    arguments.append(self.expression())
                    if not self.check(','):
                        break
                    self.advance()

            self.expect(')', "al cerrar la llamada a función")
            node = ASTNode(
                'Llamada',
                value=node.value,
                children=arguments,
                line=node.line,
                column=node.column,
            )

        return node

    def primary(self) -> ASTNode:
        """primario -> literal | ID | '(' expresion ')'"""
        tok = self.current

        if tok.type in LITERALS:
            self.advance()
            return ASTNode(
                LITERALS[tok.type],
                value=tok.value,
                line=tok.line,
                column=tok.column,
            )

        if tok.type == 'ID':
            self.advance()
            return ASTNode(
                'Identificador',
                value=tok.value,
                line=tok.line,
                column=tok.column,
            )

        if self.check('('):
            self.advance()
            expr = self.expression()
            self.expect(')', "al cerrar la expresión")
            return expr

        raise self.error(
            f"Se esperaba una expresión pero se encontró {self.describe(tok)}"
        )
