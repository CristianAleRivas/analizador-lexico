"""Punto de entrada del proyecto - Fase 1: análisis léxico."""

import sys

from lexer import Lexer, LexicalError, Token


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


def main() -> int:
    args = sys.argv[1:]

    if not args or len(args) > 2:
        print(
            "Uso: python main.py <ruta_archivo> [--tokens]",
            file=sys.stderr,
        )
        return 2

    if "--tokens" in args:
        args.remove("--tokens")

    if len(args) != 1:
        print(
            "Uso: python main.py <ruta_archivo> [--tokens]",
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

    tokens, errors = Lexer(source).tokenize()
    mostrar_lexico(tokens, errors)

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
