"""
MÓDULO: lexer.py
PROYECTO FINAL: COMPILADORES - FASE 1
"""

import re
from typing import List, Tuple, NamedTuple


class Token(NamedTuple):
    """Estructura para representar un Token detectado."""
    type: str
    value: str
    line: int
    column: int


class LexicalError(NamedTuple):
    """Estructura para representar un error léxico detectado."""
    message: str
    char: str
    line: int
    column: int


class Lexer:
    """Analizador léxico del lenguaje del proyecto."""

    TOKEN_SPECIFICATION = [
        # Elementos ignorados / espacios
        ('NEWLINE',              r'\n'),
        ('SKIP',                 r'[ \t\r\f\v]+'),
        ('COMMENT_SINGLE',       r'//[^\r\n]*'),
        ('COMMENT_MULTI',        r'/\*[\s\S]*?\*/'),
        ('UNTERMINATED_COMMENT', r'/\*[\s\S]*\Z'),

        # Errores que deben reconocerse antes que los literales válidos
        ('UNTERMINATED_STRING',  r'"(?:\\[^\r\n]|[^"\\\r\n])*(?=\r?\n|\Z)'),
        ('MALFORMED_NUMBER',     r'\d+(?:\.\d+)?[A-Za-z_][A-Za-z0-9_]*'),

        # Literales
        ('FLOAT_LITERAL',        r'\d+\.\d+'),
        ('INT_LITERAL',          r'\d+'),
        ('STRING_LITERAL',       r'"(?:\\[^\r\n]|[^"\\\r\n])*"'),

        # Identificadores / palabras reservadas
        ('ID',                   r'[A-Za-z_][A-Za-z0-9_]*'),

        # Operadores de dos caracteres (antes que los de uno)
        ('OP_EQ',                r'=='),
        ('OP_NE',                r'!='),
        ('OP_LE',                r'<='),
        ('OP_GE',                r'>='),

        # Operadores de un carácter
        ('OP_PLUS',              r'\+'),
        ('OP_MINUS',             r'-'),
        ('OP_MULTIPLY',          r'\*'),
        ('OP_DIVIDE',            r'/'),
        ('OP_LT',                r'<'),
        ('OP_GT',                r'>'),
        ('OP_ASSIGN',            r'='),

        # Delimitadores
        ('LPAREN',               r'\('),
        ('RPAREN',               r'\)'),
        ('LBRACE',               r'\{'),
        ('RBRACE',               r'\}'),
        ('COMMA',                r','),
        ('SEMICOLON',            r';'),

        # Cualquier otro carácter es un error léxico
        ('MISMATCH',             r'.'),
    ]

    KEYWORD_MAP = {
        'if': 'PR_IF',
        'else': 'PR_ELSE',
        'while': 'PR_WHILE',
        'for': 'PR_FOR',
        'return': 'PR_RETURN',
        'int': 'PR_INT',
        'float': 'PR_FLOAT',
        'string': 'PR_STRING',
        'void': 'PR_VOID',
        'char': 'PR_CHAR',
        'double': 'PR_DOUBLE',
        'do': 'PR_DO',
        'break': 'PR_BREAK',
        'continue': 'PR_CONTINUE',
    }

    def __init__(self, code: str):
        self.code = code
        tok_regex = '|'.join(
            f'(?P<{name}>{pattern})'
            for name, pattern in self.TOKEN_SPECIFICATION
        )
        self.regex = re.compile(tok_regex)

    def tokenize(self) -> Tuple[List[Token], List[LexicalError]]:
        """Retorna (tokens, errores) sin detenerse ante el primer error."""
        tokens: List[Token] = []
        errors: List[LexicalError] = []

        line_num = 1
        line_start = 0

        for mo in self.regex.finditer(self.code):
            kind = mo.lastgroup
            value = mo.group()
            position = mo.start()
            col_num = position - line_start + 1

            if kind == 'NEWLINE':
                line_start = mo.end()
                line_num += 1
                continue

            if kind == 'SKIP' or kind == 'COMMENT_SINGLE':
                continue

            if kind == 'COMMENT_MULTI':
                newline_count = value.count('\n')
                if newline_count:
                    line_num += newline_count
                    last_newline = value.rfind('\n')
                    line_start = mo.start() + last_newline + 1
                continue

            if kind == 'UNTERMINATED_COMMENT':
                errors.append(
                    LexicalError(
                        'Comentario multilínea sin cerrar',
                        '/*',
                        line_num,
                        col_num,
                    )
                )
                continue

            if kind == 'UNTERMINATED_STRING':
                errors.append(
                    LexicalError(
                        'Cadena sin cerrar',
                        value,
                        line_num,
                        col_num,
                    )
                )
                continue

            if kind == 'MALFORMED_NUMBER':
                errors.append(
                    LexicalError(
                        f"Número mal formado '{value}'",
                        value,
                        line_num,
                        col_num,
                    )
                )
                continue

            if kind == 'MISMATCH':
                errors.append(
                    LexicalError(
                        'Carácter no reconocido',
                        value,
                        line_num,
                        col_num,
                    )
                )
                continue

            if kind == 'ID':
                kind = self.KEYWORD_MAP.get(value, 'ID')

            tokens.append(Token(kind, value, line_num, col_num))

        return tokens, errors
