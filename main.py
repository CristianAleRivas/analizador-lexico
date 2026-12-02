"""Punto de entrada final del compilador - Fases 1 a 4."""

import os
import sys

from lexer import Lexer, LexicalError, Token
from sintactico import Parser
from semantico import SemanticAnalyzer
from intermedio import IntermediateCodeGenerator, format_code, format_quads
from mips import MipsGenerator


USAGE = (
    "Uso: python main.py <ruta_archivo> "
    "[--tokens|--ast|--cuadruplos|--asm]"
)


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
    if ast is not None:
        print(ast.pretty())

    for error in errors:
        print(
            "[ERROR SINTÁCTICO] {} en Posición: [Línea {}, Col {}]".format(
                error.message, error.line, error.column
            )
        )


def mostrar_semantico(errors) -> None:
    for error in errors:
        print(
            "[ERROR SEMÁNTICO] {} en Posición: [Línea {}, Col {}]".format(
                error.message, error.line, error.column
            )
        )


def ruta_asm(file_path: str) -> str:
    base, _ = os.path.splitext(file_path)
    return base + ".asm"


def main() -> int:
    args = sys.argv[1:]
    valid_modes = {"--tokens", "--ast", "--cuadruplos", "--asm"}

    if not args or len(args) > 2:
        print(USAGE, file=sys.stderr)
        return 2

    mode = "--asm"

    options = [arg for arg in args if arg.startswith("--")]
    if len(options) > 1:
        print(USAGE, file=sys.stderr)
        return 2

    if options:
        option = options[0]
        if option not in valid_modes:
            print(f"Opción desconocida: {option}", file=sys.stderr)
            print(USAGE, file=sys.stderr)
            return 2
        mode = option
        args.remove(option)

    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2

    file_path = args[0]

    try:
        with open(file_path, "r", encoding="utf-8") as source_file:
            source = source_file.read()
    except (OSError, UnicodeError) as error:
        print("Error al leer {!r}: {}".format(file_path, error), file=sys.stderr)
        return 2

    try:
        tokens, lexical_errors = Lexer(source).tokenize()

        if mode == "--tokens":
            mostrar_lexico(tokens, lexical_errors)
            return 1 if lexical_errors else 0

        if lexical_errors:
            mostrar_lexico(tokens, lexical_errors)
            print("No se continúa porque existen errores léxicos.", file=sys.stderr)
            return 1

        ast, syntax_errors = Parser(tokens).parse()

        if mode == "--ast":
            mostrar_sintactico(ast, syntax_errors)
            return 1 if syntax_errors else 0

        if syntax_errors:
            mostrar_sintactico(ast, syntax_errors)
            print("No se continúa porque existen errores sintácticos.", file=sys.stderr)
            return 1

        _, semantic_errors = SemanticAnalyzer().analyze(ast)

        if semantic_errors:
            mostrar_semantico(semantic_errors)
            print("No se genera código porque existen errores semánticos.", file=sys.stderr)
            return 1

        intermediate = IntermediateCodeGenerator()
        code = intermediate.generate(ast)

        if mode == "--cuadruplos":
            print("CÓDIGO INTERMEDIO:")
            print(format_code(code))
            print("\nCUÁDRUPLOS:")
            print(format_quads(code))
            return 0

        asm = MipsGenerator(
            code,
            intermediate.types,
            intermediate.return_types,
        ).generate()

        output_path = ruta_asm(file_path)

        try:
            with open(output_path, "w", encoding="utf-8") as asm_file:
                asm_file.write(asm)
        except (OSError, UnicodeError) as error:
            print(
                "Error al escribir {!r}: {}".format(output_path, error),
                file=sys.stderr,
            )
            return 2

        print("Compilación completada correctamente.")
        print(f"Archivo MIPS generado: {output_path}")
        return 0

    except Exception as error:
        print(
            "[ERROR DEL COMPILADOR] {}: {}".format(
                type(error).__name__, error
            ),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
