"""
MÓDULO: semantico.py
PROYECTO FINAL: COMPILADORES - FASE 3
(Plantilla completada parcialmente por Eduardo)

Analizador Semántico: recorre el AST de la Fase 2 con un método visit_<Tipo>
por cada tipo de nodo, mantiene una Tabla de Símbolos con ámbitos anidados y
verifica tipos, declaraciones, llamadas y returns.
"""

from typing import Dict, List, NamedTuple, Optional, Tuple

from sintactico import ASTNode

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class Symbol(NamedTuple):
    """Entrada de la Tabla de Símbolos."""
    name: str
    category: str                   # 'variable', 'parametro' o 'funcion'
    type: str                       # tipo de la variable o tipo de retorno de la función
    scope: str                      # nombre del ámbito donde se declaró
    line: int
    params: Tuple[str, ...] = ()    # solo funciones: tipos de los parámetros
    variadic: bool = False          # solo funciones predefinidas como imprimir(...)

    def type_label(self) -> str:
        if self.category == 'funcion':
            return f"{self.type}({', '.join(self.params)})"
        return self.type


class SemanticError(NamedTuple):
    message: str
    line: int
    column: int


class SymbolTable:
    """Pila de ámbitos. Cada ámbito es un diccionario nombre -> Symbol."""

    def __init__(self):
        self.scopes: List[Tuple[str, Dict[str, Symbol]]] = [('global', {})]
        self.all_symbols: List[Symbol] = []

    @property
    def current_scope(self) -> str:
        return self.scopes[-1][0]

    def open_scope(self, name: str):
        self.scopes.append((name, {}))

    def close_scope(self):
        # Protege el ámbito global.
        if len(self.scopes) > 1:
            self.scopes.pop()

    def declare(self, symbol: Symbol) -> Optional[Symbol]:
        """Declara en el ámbito actual. Si ya existía ahí, retorna el anterior."""
        current = self.scopes[-1][1]

        if symbol.name in current:
            return current[symbol.name]

        current[symbol.name] = symbol

        # Las funciones predefinidas usan scope '-' y no se muestran en la tabla.
        if symbol.scope != '-':
            self.all_symbols.append(symbol)

        return None

    def lookup(self, name: str) -> Optional[Symbol]:
        """Busca desde el ámbito actual hacia el global."""
        for _, scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

        return None

# ==============================================================================
# 2. REGLAS DE TIPOS
# ==============================================================================

ERROR = 'error'
NUMERIC = ('int', 'float')


def assignable(target: str, value: str) -> bool:
    """Indica si un valor de tipo value puede almacenarse en target."""
    if value == ERROR:
        return True

    if target == value:
        return True

    # Conversión implícita segura permitida: int -> float.
    return target == 'float' and value == 'int'


def binary_result(op: str, left: str, right: str) -> str:
    """Retorna el tipo resultante de una operación binaria o ERROR."""
    if left == ERROR or right == ERROR:
        return ERROR

    # Operadores aritméticos.
    if op in ('+', '-', '*', '/'):
        # Concatenación de cadenas únicamente con +.
        if op == '+' and left == 'string' and right == 'string':
            return 'string'

        if left in NUMERIC and right in NUMERIC:
            return 'float' if 'float' in (left, right) else 'int'

        return ERROR

    # Comparaciones numéricas. El lenguaje usa int como resultado lógico.
    if op in ('<', '<=', '>', '>='):
        if left in NUMERIC and right in NUMERIC:
            return 'int'
        return ERROR

    # Igualdad: mismo tipo o mezcla numérica int/float.
    if op in ('==', '!='):
        if left == right or (left in NUMERIC and right in NUMERIC):
            return 'int'
        return ERROR

    return ERROR

# ==============================================================================
# 3. ANALIZADOR SEMÁNTICO
# ==============================================================================

class SemanticAnalyzer:
    """Recorre el AST, mantiene ámbitos y verifica tipos y declaraciones."""

    def __init__(self):
        self.table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function: Optional[Symbol] = None
        self.scope_counter = 0

        # Función predefinida: imprimir(...) acepta cualquier cosa y es void.
        self.table.declare(
            Symbol('imprimir', 'funcion', 'void', '-', 0, variadic=True)
        )

    def error(self, message: str, node: ASTNode):
        self.errors.append(SemanticError(message, node.line, node.column))

    def analyze(self, ast: ASTNode) -> Tuple[SymbolTable, List[SemanticError]]:
        self.visit(ast)
        return self.table, self.errors

    def visit(self, node: ASTNode):
        method = getattr(self, f"visit_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"TODO: visit_{node.kind}")
        return method(node)

    def visit_children(self, node: ASTNode):
        for child in node.children:
            self.visit(child)

    def typed(self, node: ASTNode, result: str) -> str:
        """Guarda en la expresión el tipo calculado para las fases siguientes."""
        node.semantic_type = result
        node.type = result
        return result

    def new_scope_name(self, prefix: str, node: ASTNode) -> str:
        self.scope_counter += 1
        return f"{prefix}_{self.scope_counter}_L{node.line}"

    def declare_symbol(self, symbol: Symbol, node: ASTNode) -> bool:
        previous = self.table.declare(symbol)
        if previous is not None:
            self.error(
                f"'{symbol.name}' ya fue declarado en este ámbito",
                node,
            )
            return False
        return True

    # --------------------------------------------------------------------------
    # Programa
    # --------------------------------------------------------------------------

    def visit_Programa(self, node: ASTNode):
        self.visit_children(node)

    # --------------------------------------------------------------------------
    # Literales
    # --------------------------------------------------------------------------

    def visit_Entero(self, node: ASTNode):
        return self.typed(node, 'int')

    def visit_Flotante(self, node: ASTNode):
        return self.typed(node, 'float')

    def visit_Cadena(self, node: ASTNode):
        return self.typed(node, 'string')

    # --------------------------------------------------------------------------
    # Condiciones y ámbitos
    # --------------------------------------------------------------------------

    def check_condition(self, cond: ASTNode, keyword: str):
        """Verifica que la condición de if/while/for sea numérica."""
        expr = cond.children[0]
        result = self.visit(expr)

        if result not in NUMERIC and result != ERROR:
            self.error(
                f"La condición del '{keyword}' debe ser numérica, se encontró '{result}'",
                expr,
            )

    def visit_If(self, node: ASTNode):
        """If -> [Condicion, Entonces, SiNo?]"""
        self.check_condition(node.children[0], 'if')

        for branch in node.children[1:]:
            self.visit(branch.children[0])

    def visit_Bloque(self, node: ASTNode):
        scope_name = self.new_scope_name('bloque', node)
        self.table.open_scope(scope_name)
        try:
            self.visit_children(node)
        finally:
            self.table.close_scope()

    def visit_While(self, node: ASTNode):
        """While -> [Condicion, cuerpo]"""
        self.check_condition(node.children[0], 'while')

        if len(node.children) > 1:
            self.visit(node.children[1])

    def visit_For(self, node: ASTNode):
        """For -> [inicio, Condicion, actualización, cuerpo]"""
        scope_name = self.new_scope_name('for', node)
        self.table.open_scope(scope_name)

        try:
            if len(node.children) > 0:
                self.visit(node.children[0])

            if len(node.children) > 1:
                self.check_condition(node.children[1], 'for')

            if len(node.children) > 2:
                self.visit(node.children[2])

            if len(node.children) > 3:
                self.visit(node.children[3])
        finally:
            self.table.close_scope()

    # --------------------------------------------------------------------------
    # Declaraciones y variables
    # --------------------------------------------------------------------------

    def visit_Declaracion(self, node: ASTNode):
        declared_type = node.value

        if declared_type == 'void':
            self.error("Una variable no puede tener tipo 'void'", node)
            return

        for variable in node.children:
            name = variable.value

            # La redeclaración solo se revisa en el ámbito actual.
            if name in self.table.scopes[-1][1]:
                self.error(
                    f"'{name}' ya fue declarado en este ámbito",
                    variable,
                )
                continue

            value_type = None
            if variable.children:
                value_type = self.visit(variable.children[0])

            symbol = Symbol(
                name,
                'variable',
                declared_type,
                self.table.current_scope,
                variable.line,
            )
            self.table.declare(symbol)

            if (
                value_type is not None
                and value_type != ERROR
                and not assignable(declared_type, value_type)
            ):
                self.error(
                    f"No se puede asignar '{value_type}' a '{name}' de tipo '{declared_type}'",
                    variable,
                )

    def visit_Variable(self, node: ASTNode):
        symbol = self.table.lookup(node.value)

        if symbol is None:
            self.error(f"La variable '{node.value}' no está declarada", node)
            return self.typed(node, ERROR)

        if symbol.category == 'funcion':
            self.error(
                f"'{node.value}' es una función y debe invocarse con paréntesis",
                node,
            )
            return self.typed(node, ERROR)

        return self.typed(node, symbol.type)

    # --------------------------------------------------------------------------
    # Sentencias
    # --------------------------------------------------------------------------

    def visit_SentenciaExpresion(self, node: ASTNode):
        if node.children:
            self.visit(node.children[0])

    def visit_SentenciaVacia(self, node: ASTNode):
        return None

    # --------------------------------------------------------------------------
    # Expresiones
    # --------------------------------------------------------------------------

    def visit_Asignacion(self, node: ASTNode):
        name = node.value

        if not node.children:
            self.error("Asignación incompleta", node)
            return self.typed(node, ERROR)

        value_type = self.visit(node.children[0])
        symbol = self.table.lookup(name)

        if symbol is None:
            self.error(f"La variable '{name}' no está declarada", node)
            return self.typed(node, ERROR)

        if symbol.category == 'funcion':
            self.error(f"No se puede asignar a la función '{name}'", node)
            return self.typed(node, ERROR)

        if value_type != ERROR and not assignable(symbol.type, value_type):
            self.error(
                f"No se puede asignar '{value_type}' a '{name}' de tipo '{symbol.type}'",
                node,
            )
            return self.typed(node, ERROR)

        return self.typed(node, symbol.type)

    def visit_OpBinaria(self, node: ASTNode):
        left = self.visit(node.children[0])
        right = self.visit(node.children[1])

        if left == ERROR or right == ERROR:
            return self.typed(node, ERROR)

        result = binary_result(node.value, left, right)

        if result == ERROR:
            self.error(
                f"El operador '{node.value}' no se puede aplicar a '{left}' y '{right}'",
                node,
            )

        return self.typed(node, result)

    def visit_OpUnaria(self, node: ASTNode):
        operand = self.visit(node.children[0])

        if operand == ERROR:
            return self.typed(node, ERROR)

        if node.value in ('+', '-') and operand in NUMERIC:
            return self.typed(node, operand)

        self.error(
            f"El operador unario '{node.value}' no se puede aplicar a '{operand}'",
            node,
        )
        return self.typed(node, ERROR)

    def visit_Llamada(self, node: ASTNode):
        name = node.value
        symbol = self.table.lookup(name)

        # Se visitan siempre los argumentos para descubrir errores dentro de ellos.
        argument_types = [self.visit(argument) for argument in node.children]

        if symbol is None:
            self.error(f"La función '{name}' no está declarada", node)
            return self.typed(node, ERROR)

        if symbol.category != 'funcion':
            self.error(f"'{name}' no es una función", node)
            return self.typed(node, ERROR)

        # Una expresión void no puede usarse como argumento de otra función.
        for argument, argument_type in zip(node.children, argument_types):
            if argument_type == 'void':
                self.error("Una expresión 'void' no puede usarse como argumento", argument)

        if not symbol.variadic:
            if len(argument_types) != len(symbol.params):
                self.error(
                    f"La función '{name}' espera {len(symbol.params)} argumento(s) "
                    f"pero recibió {len(argument_types)}",
                    node,
                )
            else:
                for index, (expected, actual) in enumerate(
                    zip(symbol.params, argument_types),
                    start=1,
                ):
                    if actual != ERROR and not assignable(expected, actual):
                        self.error(
                            f"Argumento {index} de '{name}': se esperaba '{expected}' "
                            f"pero se recibió '{actual}'",
                            node.children[index - 1],
                        )

        return self.typed(node, symbol.type)

    def visit_Identificador(self, node: ASTNode):
        symbol = self.table.lookup(node.value)

        if symbol is None:
            self.error(f"El identificador '{node.value}' no está declarado", node)
            return self.typed(node, ERROR)

        if symbol.category == 'funcion':
            self.error(
                f"La función '{node.value}' debe invocarse con paréntesis",
                node,
            )
            return self.typed(node, ERROR)

        return self.typed(node, symbol.type)

    # --------------------------------------------------------------------------
    # PARTE PENDIENTE PARA MICHELLE
    # --------------------------------------------------------------------------

    def visit_Funcion(self, node: ASTNode):
        """Registra la función, abre su ámbito, declara parámetros y analiza el cuerpo."""
        return_type = node.value
        name_node = node.children[0]
        params_node = node.children[1]
        body_node = node.children[2]

        param_types = tuple(param.value for param in params_node.children)
        function_symbol = Symbol(
            name_node.value,
            'funcion',
            return_type,
            self.table.current_scope,
            node.line,
            params=param_types,
        )

        # Se registra antes de analizar el cuerpo para permitir recursión.
        self.declare_symbol(function_symbol, name_node)

        previous_function = self.current_function
        self.current_function = function_symbol
        self.table.open_scope(f"funcion_{name_node.value}")

        try:
            self.visit(params_node)
            self.visit(body_node)
        finally:
            self.table.close_scope()
            self.current_function = previous_function

    def visit_Parametros(self, node: ASTNode):
        for parameter in node.children:
            self.visit(parameter)

    def visit_Parametro(self, node: ASTNode):
        """Declara un parámetro dentro del ámbito actual de la función."""
        if not node.children:
            self.error("Parámetro incompleto", node)
            return

        variable = node.children[0]
        parameter_type = node.value

        if parameter_type == 'void':
            self.error("Un parámetro no puede tener tipo 'void'", node)
            return

        symbol = Symbol(
            variable.value,
            'parametro',
            parameter_type,
            self.table.current_scope,
            variable.line,
        )
        self.declare_symbol(symbol, variable)

    def visit_Return(self, node: ASTNode):
        """Valida el return contra el tipo declarado de la función actual."""
        if self.current_function is None:
            # Aun se visita la expresión para no ocultar otros errores.
            if node.children:
                self.visit(node.children[0])
            self.error("'return' solo puede usarse dentro de una función", node)
            return

        expected = self.current_function.type

        if not node.children:
            if expected != 'void':
                self.error(
                    f"La función '{self.current_function.name}' debe retornar un valor de tipo '{expected}'",
                    node,
                )
            return

        actual = self.visit(node.children[0])

        if expected == 'void':
            self.error(
                f"La función '{self.current_function.name}' es void y no debe retornar un valor",
                node,
            )
            return

        if actual != ERROR and not assignable(expected, actual):
            self.error(
                f"Return incompatible en '{self.current_function.name}': se esperaba '{expected}' pero se obtuvo '{actual}'",
                node,
            )


def format_table(table: SymbolTable) -> str:
    headers = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea")
    rows = [(s.name, s.category, s.type_label(), s.scope, str(s.line)) for s in table.all_symbols]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    widths = [max(w, 6) for w in widths]
    fmt = lambda r: " | ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([fmt(headers), sep] + [fmt(r) for r in rows])
       