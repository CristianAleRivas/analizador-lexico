"""
MÓDULO: intermedio.py
PROYECTO FINAL: COMPILADORES - FASE 4 (PARTE A)
(Plantilla)

Generador de Código Intermedio: recorre el AST decorado por la Fase 3 (cada
expresión tiene el atributo .type) y produce Código de Tres Direcciones,
representado internamente como una lista de Cuádruplos (op, arg1, arg2, result).
"""

from typing import Dict, List, NamedTuple, Optional

from sintactico import ASTNode

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class Quad(NamedTuple):
    """Cuádruplo: una instrucción de código de tres direcciones."""
    op: str
    arg1: Optional[str] = None
    arg2: Optional[str] = None
    result: Optional[str] = None

    def __str__(self) -> str:
        op, a1, a2, r = self
        if op == '=':
            return f"{r} = {a1}"
        if op in BINARY_OPS:
            return f"{r} = {a1} {op} {a2}"
        if op == 'neg':
            return f"{r} = -{a1}"
        if op == 'itof':
            return f"{r} = (float) {a1}"
        if op == 'label':
            return f"{r}:"
        if op == 'goto':
            return f"goto {r}"
        if op == 'if_false':
            return f"if_false {a1} goto {r}"
        if op == 'param':
            return f"param {a1}"
        if op == 'call':
            return f"{r} = call {a1}, {a2}" if r else f"call {a1}, {a2}"
        if op == 'return':
            return f"return {a1}" if a1 is not None else "return"
        if op == 'func':
            return f"func {a1}({a2 or ''}):"
        return op                                   # end_func, halt


BINARY_OPS = {'+', '-', '*', '/', '<', '>', '<=', '>=', '==', '!='}
ARITHMETIC_OPS = {'+', '-', '*', '/'}
DEFAULTS = {'int': '0', 'float': '0.0', 'string': '""'}

# ==============================================================================
# 2. GENERADOR
# ==============================================================================

class IntermediateCodeGenerator:

    def __init__(self):
        self.code: List[Quad] = []
        self.temp_count = 0
        self.label_count = 0
        self.scopes: List[Dict[str, str]] = [{}]       # nombre fuente -> nombre en el código
        self.rename_count: Dict[str, int] = {}
        self.global_names = set()
        self.functions: Dict[str, ASTNode] = {}
        self.current_return_type: Optional[str] = None
        # Tipo de cada variable y temporal, por función ('' = código global).
        # La generación de MIPS lo necesita para elegir instrucciones de enteros o de float.
        self.current_function = ''
        self.types: Dict[str, Dict[str, str]] = {'': {}}
        self.return_types: Dict[str, str] = {}

    # ---------- utilidades ----------
    def emit(self, op, arg1=None, arg2=None, result=None):
        self.code.append(Quad(op, arg1, arg2, result))

    def new_temp(self, type_: str) -> str:
        self.temp_count += 1
        name = f"t{self.temp_count}"
        self.types[self.current_function][name] = type_
        return name

    def new_label(self) -> str:
        self.label_count += 1
        return f"L{self.label_count}"

    def declare(self, name: str, type_: str) -> str:
        """Da a cada variable un nombre único cuando oculta a otra (limite -> limite.1)."""
        visible = any(name in s for s in self.scopes) or \
            (len(self.scopes) > 1 and name in self.global_names)
        if visible:
            self.rename_count[name] = self.rename_count.get(name, 0) + 1
            ir_name = f"{name}.{self.rename_count[name]}"
        else:
            ir_name = name
        self.scopes[-1][name] = ir_name
        self.types[self.current_function][ir_name] = type_
        return ir_name

    def resolve(self, name: str) -> str:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name

    def convert(self, operand: str, from_type: str, to_type: str) -> str:
        """Inserta la conversión implícita int -> float que validó la Fase 3."""
        if from_type == 'int' and to_type == 'float':
            t = self.new_temp('float')
            self.emit('itof', operand, None, t)
            return t
        return operand

    # ---------- programa ----------
    def generate(self, ast: ASTNode) -> List[Quad]:
        """
        Estructura del código generado:
          1. Código global (variables globales y sentencias fuera de funciones)
          2. call main, 0  (si existe main)  y  halt
          3. Cada función: func nombre(params): ... end_func
        """
        functions = [n for n in ast.children if n.kind == 'Funcion']
        for n in ast.children:
            if n.kind == 'Declaracion':
                self.global_names.update(v.value for v in n.children)
        for f in functions:
            # En el AST de Fase 2: Funcion.value = tipo de retorno y
            # el primer hijo Variable contiene el nombre de la función.
            self.functions[f.children[0].value] = f

        for n in ast.children:
            if n.kind != 'Funcion':
                self.statement(n)
        if 'main' in self.functions:
            self.emit('call', 'main', '0')
        self.emit('halt')
        for f in functions:
            self.function(f)
        return self.code

    def function(self, node: ASTNode):
        """Traduce una declaración de función completa."""
        name_node, params_node, body_node = node.children
        name = name_node.value
        return_type = node.value

        previous_function = self.current_function
        previous_return_type = self.current_return_type

        self.current_function = name
        self.current_return_type = return_type
        self.types.setdefault(name, {})
        self.return_types[name] = return_type
        self.scopes.append({})

        try:
            param_names = []
            for param in params_node.children:
                variable = param.children[0]
                ir_name = self.declare(variable.value, param.value)
                param_names.append(ir_name)

            self.emit('func', name, ', '.join(param_names))
            self.statement(body_node)
            self.emit('end_func')
        finally:
            self.scopes.pop()
            self.current_function = previous_function
            self.current_return_type = previous_return_type

    # ---------- sentencias ----------
    def statement(self, node: ASTNode):
        method = getattr(self, f"stmt_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"TODO: stmt_{node.kind}")
        method(node)

    def stmt_Declaracion(self, node: ASTNode):
        declared_type = node.value
        for variable in node.children:
            # Igual que en Fase 3, el inicializador se evalúa antes de insertar
            # el nuevo nombre, para respetar correctamente el sombreado.
            if variable.children:
                init_node = variable.children[0]
                value = self.expr(init_node)
                value = self.convert(value, init_node.type, declared_type)
            else:
                value = DEFAULTS[declared_type]

            ir_name = self.declare(variable.value, declared_type)
            self.emit('=', value, None, ir_name)

    def stmt_SentenciaExpresion(self, node: ASTNode):
        if not node.children:
            return
        expr_node = node.children[0]
        if expr_node.kind == 'Llamada':
            self.call(expr_node, want_result=False)
        else:
            self.expr(expr_node)

    def stmt_SentenciaVacia(self, node: ASTNode):
        pass

    def stmt_Bloque(self, node: ASTNode):
        self.scopes.append({})
        try:
            for child in node.children:
                self.statement(child)
        finally:
            self.scopes.pop()

    def stmt_If(self, node: ASTNode):
        cond = self.expr(node.children[0].children[0])
        has_else = len(node.children) > 2

        if has_else:
            else_label, end_label = self.new_label(), self.new_label()
            self.emit('if_false', cond, None, else_label)
            self.statement(node.children[1].children[0])
            self.emit('goto', None, None, end_label)
            self.emit('label', None, None, else_label)
            self.statement(node.children[2].children[0])
            self.emit('label', None, None, end_label)
        else:
            end_label = self.new_label()
            self.emit('if_false', cond, None, end_label)
            self.statement(node.children[1].children[0])
            self.emit('label', None, None, end_label)

    # ---------- EJEMPLO RESUELTO ----------
    def stmt_While(self, node: ASTNode):
        start, end = self.new_label(), self.new_label()
        self.emit('label', None, None, start)
        cond = self.expr(node.children[0].children[0])
        self.emit('if_false', cond, None, end)
        self.statement(node.children[1])
        self.emit('goto', None, None, start)
        self.emit('label', None, None, end)

    def stmt_For(self, node: ASTNode):
        self.scopes.append({})
        try:
            init, cond_node, step, body = node.children

            if init.kind != 'SentenciaVacia':
                self.statement(init)

            start, end = self.new_label(), self.new_label()
            self.emit('label', None, None, start)

            cond = self.expr(cond_node.children[0])
            self.emit('if_false', cond, None, end)

            self.statement(body)

            if step.kind != 'SentenciaVacia':
                self.expr(step)

            self.emit('goto', None, None, start)
            self.emit('label', None, None, end)
        finally:
            self.scopes.pop()

    def stmt_Return(self, node: ASTNode):
        if not node.children:
            self.emit('return')
            return

        value_node = node.children[0]
        value = self.expr(value_node)
        if self.current_return_type is not None:
            value = self.convert(value, value_node.type, self.current_return_type)
        self.emit('return', value)

    # ---------- expresiones: retornan el operando que tiene el resultado ----------
    def expr(self, node: ASTNode) -> str:
        if node.kind in ('Entero', 'Flotante', 'Cadena'):
            return str(node.value)

        if node.kind in ('Identificador', 'Variable'):
            return self.resolve(node.value)

        if node.kind == 'Asignacion':
            value_node = node.children[0]
            value = self.expr(value_node)
            value = self.convert(value, value_node.type, node.type)
            target = self.resolve(node.value)
            self.emit('=', value, None, target)
            return target

        if node.kind == 'OpUnaria':
            operand = self.expr(node.children[0])
            if node.value == '+':
                return operand
            temp = self.new_temp(node.type)
            self.emit('neg', operand, None, temp)
            return temp

        if node.kind == 'OpBinaria':
            left_node, right_node = node.children
            left = self.expr(left_node)
            right = self.expr(right_node)

            # Para operaciones numéricas mixtas, ambos operandos se llevan a float.
            # Las comparaciones siguen produciendo int, pero pueden comparar floats.
            if left_node.type in ('int', 'float') and right_node.type in ('int', 'float'):
                common = 'float' if 'float' in (left_node.type, right_node.type) else 'int'
                left = self.convert(left, left_node.type, common)
                right = self.convert(right, right_node.type, common)

            temp = self.new_temp(node.type)
            self.emit(node.value, left, right, temp)
            return temp

        if node.kind == 'Llamada':
            result = self.call(node, want_result=True)
            # Una llamada void solo puede aparecer como sentencia; Fase 3 ya lo valida.
            return result or ''

        raise NotImplementedError(f"TODO: expr_{node.kind}")

    def call(self, node: ASTNode, want_result: bool) -> Optional[str]:
        expected_types: List[str] = []
        function_node = self.functions.get(node.value)
        if function_node is not None:
            params_node = function_node.children[1]
            expected_types = [param.value for param in params_node.children]

        # Primero se evalúan todos los argumentos; después se emiten los param.
        operands: List[str] = []
        for index, argument in enumerate(node.children):
            operand = self.expr(argument)
            if index < len(expected_types):
                operand = self.convert(operand, argument.type, expected_types[index])
            operands.append(operand)

        for operand in operands:
            self.emit('param', operand)

        result = None
        if want_result and getattr(node, 'type', 'void') != 'void':
            result = self.new_temp(node.type)

        self.emit('call', node.value, str(len(operands)), result)
        return result


def format_code(code: List[Quad]) -> str:
    """Código de tres direcciones numerado; el cuerpo de las funciones va con sangría."""
    lines, inside = [], False
    for i, q in enumerate(code):
        if q.op == 'func':
            inside = True
        indent = "" if q.op in ('func', 'end_func', 'label') or not inside else "    "
        lines.append(f"{i:>4}: {indent}{q}")
        if q.op == 'end_func':
            inside = False
    return "\n".join(lines)


def format_quads(code: List[Quad]) -> str:
    """Tabla de cuádruplos: # | op | arg1 | arg2 | resultado."""
    rows = [(str(i), q.op, q.arg1 or "", q.arg2 or "", q.result or "") for i, q in enumerate(code)]
    headers = ("#", "op", "arg1", "arg2", "resultado")
    widths = [max([len(h)] + [len(r[c]) for r in rows]) for c, h in enumerate(headers)]
    fmt = lambda r: " | ".join(v.ljust(w) for v, w in zip(r, widths)).rstrip()
    return "\n".join([fmt(headers), "-+-".join("-" * w for w in widths)] + [fmt(r) for r in rows])
