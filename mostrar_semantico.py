import sys

from lexer import Lexer
from sintactico import Parser
from semantico import SemanticAnalyzer


def ast_decorado(node, prefix="", is_last=True, is_root=True):
    label = node.kind

    if node.value is not None:
        label += f": {node.value}"

    tipo = getattr(node, "type", None)
    if tipo is not None:
        label += f" [tipo={tipo}]"

    if is_root:
        lines = [label]
        child_prefix = ""
    else:
        lines = [prefix + ("└── " if is_last else "├── ") + label]
        child_prefix = prefix + ("    " if is_last else "│   ")

    for i, child in enumerate(node.children):
        lines.extend(
            ast_decorado(
                child,
                child_prefix,
                i == len(node.children) - 1,
                False
            )
        )

    return lines


def mostrar_tabla(table):
    headers = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea")

    rows = [
        (
            simbolo.name,
            simbolo.category,
            simbolo.type_label(),
            simbolo.scope,
            str(simbolo.line),
        )
        for simbolo in table.all_symbols
    ]

    widths = []

    for i, header in enumerate(headers):
        widths.append(
            max(
                len(header),
                max((len(row[i]) for row in rows), default=0)
            )
        )

    formato = " | ".join("{:<" + str(w) + "}" for w in widths)

    print(formato.format(*headers))
    print("-+-".join("-" * w for w in widths))

    for row in rows:
        print(formato.format(*row))


def main():
    if len(sys.argv) != 2:
        print("Uso: python mostrar_semantico.py <archivo>")
        return 2

    ruta = sys.argv[1]

    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            codigo = archivo.read()

        tokens, errores_lexicos = Lexer(codigo).tokenize()

        if errores_lexicos:
            print("El programa contiene errores léxicos.")
            return 1

        ast, errores_sintacticos = Parser(tokens).parse()

        if errores_sintacticos:
            print("El programa contiene errores sintácticos.")
            return 1

        analizador = SemanticAnalyzer()
        tabla, errores_semanticos = analizador.analyze(ast)

        if errores_semanticos:
            for error in errores_semanticos:
                print(
                    f"[ERROR SEMÁNTICO] {error.message} "
                    f"en [Línea {error.line}, Col {error.column}]"
                )
            return 1

        print("========== AST DECORADO ==========\n")
        print("\n".join(ast_decorado(ast)))

        print("\n========== TABLA DE SÍMBOLOS ==========\n")
        mostrar_tabla(tabla)

        return 0

    except Exception as error:
        print(f"[ERROR] {type(error).__name__}: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())