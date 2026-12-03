# Proyecto Final de Compiladores

Compilador desarrollado en **Python puro** que implementa las fases de análisis léxico, sintáctico, semántico, generación de código intermedio y generación de código MIPS32.

El código ensamblador generado puede ejecutarse utilizando **MARS 4.5**.

## Integrantes

- Estefany Michelle Peñate Solis
- Cristian Alejandro Rivas Rodríguez
- Estiven Eduardo Morales Rodríguez

---

## 1. Estructura del proyecto

```text
analizador-lexico/
│
├── main.py
├── lexer.py
├── sintactico.py
├── semantico.py
├── intermedio.py
├── mips.py
├── README.md
│
└── tests/
    ├── caso_valido.txt
    ├── caso_valido.asm
    ├── caso_recursion.txt
    ├── caso_recursion.asm
    ├── caso_error_division.txt
    ├── caso_error_division.asm
    ├── caso_error_recursion.txt
    ├── caso_error_recursion.asm
    ├── caso_error_sin_return.txt
    ├── caso_error_sin_return.asm
    ├── caso_sintactico_valido.txt
    ├── caso_sintactico_error.txt
    ├── caso_semantico_valido.txt
    ├── caso_semantico_error.txt
    ├── caso_error.txt
    │
    └── capturas/
        ├── caso_valido.png
        ├── caso_recursion.png
        └── caso_error_division.png
```

---

## 2. Requisitos

Para ejecutar el proyecto se necesita:

- Python 3.8 o superior.
- Java instalado.
- MARS 4.5 para ejecutar el código MIPS generado.

El archivo `Mars4_5.jar` puede colocarse en la carpeta raíz del proyecto para ejecutar los programas desde la terminal.

No se utilizan PLY, ANTLR, Flex ni otras librerías externas de análisis.

---

## 3. Uso del compilador

La forma general de ejecución es:

```text
python main.py <archivo> [opción]
```

Opciones disponibles:

```text
--tokens
--ast
--cuadruplos
--asm
```

Si no se especifica una opción, el compilador genera directamente el archivo `.asm`.

---

## 4. Análisis léxico

Para mostrar los tokens reconocidos:

```text
python main.py tests/caso_valido.txt --tokens
```

El analizador léxico reconoce, entre otros:

- Palabras reservadas.
- Identificadores.
- Literales enteros y flotantes.
- Cadenas.
- Operadores aritméticos.
- Operadores relacionales.
- Operadores de asignación.
- Paréntesis.
- Llaves.
- Comas.
- Punto y coma.
- Comentarios.

También informa la línea y columna de cada token.

Ejemplo:

```text
[TOKEN] Tipo: PR_INT | Lexema: 'int' | Posición: [Línea 1, Col 1]
```

Entre los errores léxicos detectados se encuentran:

- Números mal formados.
- Caracteres no reconocidos.
- Cadenas sin cerrar.

El análisis continúa después de encontrar un error léxico para poder reportar más problemas en una sola ejecución.

---

## 5. Análisis sintáctico

Para visualizar el Árbol de Sintaxis Abstracta (AST):

```text
python main.py tests/caso_valido.txt --ast
```

Ejemplo simplificado:

```text
Programa
└── Funcion: int
    ├── Variable: main
    ├── Parametros
    └── Bloque
        └── Return
            └── Entero: 0
```

El parser implementa recuperación de errores mediante **modo pánico**, permitiendo detectar varios errores sintácticos en una sola ejecución en lugar de detenerse en el primero.

Caso de prueba:

```text
python main.py tests/caso_sintactico_error.txt --ast
```

---

## 6. Análisis semántico

Después de construir el AST se ejecuta el análisis semántico.

Entre las verificaciones implementadas se encuentran:

1. Variables redeclaradas en el mismo ámbito.
2. Asignaciones entre tipos incompatibles.
3. Uso de variables no declaradas.
4. Cantidad incorrecta de argumentos en llamadas a funciones.
5. Operaciones entre tipos incompatibles.
6. Tipo incorrecto en una sentencia `return`.

Además, cada expresión del AST queda decorada con su tipo correspondiente.

Ejemplo de errores:

```text
[ERROR SEMÁNTICO] La variable 'y' no está declarada
[ERROR SEMÁNTICO] La función 'sumar' espera 2 argumento(s) pero recibió 1
```

Si existen errores semánticos, no se genera código intermedio ni código MIPS.

---

## 7. Código intermedio

La Fase 4A genera **código de tres direcciones**, representado internamente mediante cuádruplos:

```text
(op, arg1, arg2, resultado)
```

Para mostrarlo:

```text
python main.py tests/caso_valido.txt --cuadruplos
```

### Ejemplo

Código fuente:

```c
int suma = a + b;
```

Código de tres direcciones:

```text
t1 = a + b
suma = t1
```

Cuádruplos equivalentes:

```text
op | arg1 | arg2 | resultado
+  | a    | b    | t1
=  | t1   |      | suma
```

El temporal `t1` almacena primero el resultado de la operación `a + b` y posteriormente ese valor se asigna a `suma`.

### Instrucciones intermedias principales

El generador utiliza operaciones como:

```text
=
+
-
*
/
<
>
<=
>=
==
!=
neg
itof
label
goto
if_false
param
call
return
func
end_func
halt
```

### Ejemplo de condición

Un `if` puede traducirse de forma similar a:

```text
t1 = x < y
if_false t1 goto L1
param x
call imprimir, 1
L1:
```

`if_false` permite saltar a una etiqueta cuando la condición evaluada es falsa.

### Ejemplo de llamada a función

```text
param nota1
param nota2
param nota3
t4 = call promedio, 3
```

Los parámetros son colocados antes de realizar la llamada y el resultado se guarda en un temporal.

---

## 8. Generación de código MIPS

La Fase 4B convierte los cuádruplos en código ensamblador **MIPS32** compatible con MARS 4.5.

Para generar el archivo:

```text
python main.py tests/caso_valido.txt --asm
```

También puede utilizarse:

```text
python main.py tests/caso_valido.txt
```

El resultado es:

```text
tests/caso_valido.asm
```

Ejemplo del mensaje generado por el compilador:

```text
Compilación completada correctamente.
Archivo MIPS generado: tests/caso_valido.asm
```

---

## 9. Ejecutar el código en MARS 4.5

Con `Mars4_5.jar` ubicado en la raíz del proyecto:

```text
java -jar Mars4_5.jar nc tests/caso_valido.asm
```

El programa válido calcula el promedio de las notas:

```text
8
9
10
```

La operación realizada es:

```text
(8 + 9 + 10) / 3 = 9
```

Salida:

```text
9
```

---

## 10. Registro de activación

Cada llamada a una función crea un registro de activación en la pila.

El compilador utiliza `$sp` como puntero de pila y `$fp` como puntero del marco actual.

Cada variable local, temporal o parámetro dispone de espacio dentro del marco de ejecución.

Diagrama simplificado:

```text
Direcciones mayores
        ↑

+-----------------------------+
| Primer parámetro            |  $fp + ...
+-----------------------------+
| Otros parámetros            |
+-----------------------------+
| Último parámetro            |  $fp + 16
+-----------------------------+
| Dirección de retorno ($ra)  |  $fp + 8
+-----------------------------+
| $fp anterior                |  $fp + 0
+-----------------------------+  ← $fp
| Variable local / temporal   |  $fp - 8
+-----------------------------+
| Variable local / temporal   |  $fp - 16
+-----------------------------+
| ...                         |
+-----------------------------+

        ↓
Direcciones menores
```

### Prólogo de una función

Al entrar a una función se realizan, entre otras, las siguientes operaciones:

```text
addi $sp, $sp, -16
sw $ra, 8($sp)
sw $fp, 0($sp)
move $fp, $sp
```

Después se reserva espacio para variables locales y temporales.

### Epílogo

Al salir de la función se restaura el estado anterior:

```text
move $sp, $fp
lw $fp, 0($sp)
lw $ra, 8($sp)
addi $sp, $sp, 16
jr $ra
```

Este mecanismo permite realizar llamadas normales y llamadas recursivas.

---

## 11. Recursión

El compilador soporta funciones recursivas.

El caso:

```text
tests/caso_recursion.txt
```

calcula factoriales utilizando recursión dentro de un ciclo.

Ejecución:

```text
java -jar Mars4_5.jar nc tests/caso_recursion.asm
```

Salida esperada:

```text
1
2
6
24
120
```

---

## 12. Errores de ejecución

El código MIPS incluye comprobaciones en tiempo de ejecución.

### División entre cero

Caso:

```text
tests/caso_error_division.txt
```

Ejecución:

```text
java -jar Mars4_5.jar nc tests/caso_error_division.asm
```

Resultado:

```text
[ERROR DE EJECUCION] Division entre cero
```

### Más de 1000 llamadas anidadas

Caso:

```text
tests/caso_error_recursion.txt
```

El runtime mantiene un contador de profundidad de llamadas.

Cuando supera 1000:

```text
[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas
```

### Función sin return

Caso:

```text
tests/caso_error_sin_return.txt
```

Si una función que debe devolver un valor llega al final sin ejecutar un `return`, se genera:

```text
[ERROR DE EJECUCION] La funcion 'evaluar' termino sin retornar un valor
```

---

## 13. Casos principales de prueba

### Caso válido

```text
python main.py tests/caso_valido.txt
java -jar Mars4_5.jar nc tests/caso_valido.asm
```

Salida:

```text
9
```

### Caso recursivo

```text
python main.py tests/caso_recursion.txt
java -jar Mars4_5.jar nc tests/caso_recursion.asm
```

Salida:

```text
1
2
6
24
120
```

### División entre cero

```text
python main.py tests/caso_error_division.txt
java -jar Mars4_5.jar nc tests/caso_error_division.asm
```

Salida:

```text
[ERROR DE EJECUCION] Division entre cero
```

---

## 14. Capturas de ejecución en MARS

### Caso válido

![Caso válido](tests/capturas/caso_valido.png)

### Caso recursivo

![Caso recursión](tests/capturas/caso_recursion.png)

### División entre cero

![División entre cero](tests/capturas/caso_error_division.png)

---

## 15. Resumen de fases

### Fase 1 — Análisis léxico

Archivo:

```text
lexer.py
```

Responsabilidades:

- Leer el código fuente.
- Reconocer tokens.
- Identificar palabras reservadas.
- Detectar errores léxicos.
- Mantener línea y columna.

### Fase 2 — Análisis sintáctico

Archivo:

```text
sintactico.py
```

Responsabilidades:

- Recibir los tokens.
- Comprobar la estructura gramatical.
- Construir el AST.
- Aplicar precedencia de operadores.
- Recuperarse de errores mediante modo pánico.

### Fase 3 — Análisis semántico

Archivo:

```text
semantico.py
```

Responsabilidades:

- Administrar ámbitos.
- Mantener información de símbolos.
- Comprobar declaraciones.
- Verificar tipos.
- Comprobar funciones y argumentos.
- Verificar sentencias `return`.
- Decorar las expresiones del AST con su tipo.

### Fase 4A — Código intermedio

Archivo:

```text
intermedio.py
```

Responsabilidades:

- Recorrer el AST decorado.
- Crear temporales.
- Crear etiquetas.
- Generar código de tres direcciones.
- Generar cuádruplos.
- Traducir expresiones, `if`, `while`, `for`, llamadas y `return`.

### Fase 4B — MIPS

Archivo:

```text
mips.py
```

Responsabilidades:

- Traducir cuádruplos a MIPS32.
- Administrar variables y temporales.
- Implementar registros de activación.
- Manejar parámetros y llamadas.
- Permitir recursión.
- Implementar operaciones aritméticas y comparaciones enteras.
- Implementar `if_false` y menos unario.
- Detectar errores de ejecución.

### Punto de entrada

Archivo:

```text
main.py
```

Ejecuta las fases en este orden:

```text
Código fuente
     ↓
Análisis léxico
     ↓
Tokens
     ↓
Análisis sintáctico
     ↓
AST
     ↓
Análisis semántico
     ↓
AST validado y decorado
     ↓
Código intermedio
     ↓
Cuádruplos
     ↓
Generación MIPS
     ↓
Archivo .asm
     ↓
MARS 4.5
```

---

## 16. Códigos de salida

El programa utiliza los siguientes códigos de salida:

```text
0 → ejecución correcta
1 → se encontraron errores en el programa fuente o durante el proceso
2 → uso incorrecto o error al leer/escribir archivos
```

---

## 17. Comandos rápidos

Tokens:

```text
python main.py tests/caso_valido.txt --tokens
```

AST:

```text
python main.py tests/caso_valido.txt --ast
```

Código intermedio y cuádruplos:

```text
python main.py tests/caso_valido.txt --cuadruplos
```

Generar MIPS:

```text
python main.py tests/caso_valido.txt --asm
```

Generar MIPS utilizando el modo predeterminado:

```text
python main.py tests/caso_valido.txt
```

Ejecutar en MARS:

```text
java -jar Mars4_5.jar nc tests/caso_valido.asm
```

---

## 18. Resultado final

El proyecto implementa el flujo completo de un compilador:

```text
Fuente → Tokens → AST → Análisis semántico → Cuádruplos → MIPS32
```

Los errores léxicos, sintácticos y semánticos se reportan antes de generar código, mientras que los errores que dependen de la ejecución son detectados por el runtime generado en MIPS.