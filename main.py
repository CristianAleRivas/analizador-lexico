"""Punto de entrada del proyecto - Fases 1 y 2."""

import sys

from lexer import Lexer, LexicalError, Token
from sintactico import Parser


def mostrar_lexico(tokens, errors) -> None:
    items = list(tokens) + list(errors)
    items.sort(key=lambda item: (item.line, item.column))

    for item in items:
        if isinstance(item, Token):
            print(
                "[TOKEN] Tipo: {:<14} | Lexema: {!r} | "
                "Posición: [Línea {}, Col {}]".format(
                    item.type, item.value, item.line, item.column
                )
            )
        elif isinstance(item, LexicalError):
            print(
                "[ERROR LÉXICO] {}: {!r} en Posición: [Línea {}, Col {}]".format(
                    item.message, item.char, item.line, item.column
                )
            )


def mostrar_sintactico(ast, errors) -> None:
    print(ast.pretty())
    for error in errors:
        print(
            "[ERROR SINTÁCTICO] {} en Posición: [Línea {}, Col {}]".format(
                error.message, error.line, error.column
            )
        )


def main() -> int:
    args = sys.argv[1:]

    if not args or len(args) > 2:
        print(
            "Uso: python main.py <ruta_archivo> [--tokens|--ast]",
            file=sys.stderr,
        )
        return 2

    mode = None
    for option in ("--tokens", "--ast"):
        if option in args:
            mode = option
            args.remove(option)
            break

    if len(args) != 1:
        print(
            "Uso: python main.py <ruta_archivo> [--tokens|--ast]",
            file=sys.stderr,
        )
        return 2

    file_path = args[0]

    try:
        with open(file_path, "r", encoding="utf-8") as source_file:
            source = source_file.read()
    except (OSError, UnicodeError) as error:
        print("Error al leer {!r}: {}".format(file_path, error), file=sys.stderr)
        return 2

    tokens, lexical_errors = Lexer(source).tokenize()

    # Sin opción se conserva el comportamiento de Fase 1.
    if mode in (None, "--tokens"):
        mostrar_lexico(tokens, lexical_errors)
        return 1 if lexical_errors else 0

    # El parser no debe trabajar sobre una entrada con errores léxicos.
    if lexical_errors:
        mostrar_lexico(tokens, lexical_errors)
        print("No se ejecuta el análisis sintáctico porque existen errores léxicos.")
        return 1

    parser = Parser(tokens)
    ast, syntax_errors = parser.parse()
    mostrar_sintactico(ast, syntax_errors)

    return 1 if syntax_errors else 0


if __name__ == "__main__":
    sys.exit(main())
