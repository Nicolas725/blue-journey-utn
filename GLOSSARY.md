# Blue Journey

Webapp exploratoria donde un **Oyente** principiante o intermedio investiga, descubre y colecciona álbumes de jazz y blues, con la IA como centro de razonamiento y control (Co-Work Real).

## Personas y colecciones

**Oyente**:
La persona que usa Blue Journey para explorar el catálogo y armar su **Biblioteca personal**. Hay varios, cada uno con su propia **Biblioteca personal**, y se eligen con el **Selector de Oyente**.
_Avoid_: Usuario, operador, cliente

**Selector de Oyente**:
La lista fija de **Oyentes** de la que se elige quién está usando Blue Journey. No pide contraseña ni autentica: solo indica a nombre de quién se pide, se aprueba y se guarda cada cambio. Elegir otro **Oyente** no modifica datos.
_Avoid_: Login, inicio de sesión, usuario

**Biblioteca personal**:
La colección privada de álbumes de un **Oyente**. Solo cambia mediante una **Propuesta** aprobada por ese **Oyente**.
_Avoid_: Colección, favoritos, mi lista

**Catálogo semilla**:
El conjunto acotado de álbumes reales sobre el que trabajan las **Recomendaciones**. Se carga con un script de instalación, que se puede repetir, y no cambia mientras se usa la aplicación.
_Avoid_: Dataset, catálogo completo

## Interacción Co-Work

**Recomendación**:
Un álbum del **Catálogo semilla** que la IA sugiere al **Oyente** a partir de los álbumes que seleccionó, siempre con la explicación de por qué. Pedirla no modifica ningún dato.
_Avoid_: Sugerencia, resultado

**Abstención**:
La respuesta en la que la IA declara que no puede dar una **Recomendación** o preparar una **Propuesta** fundamentada con la evidencia del **Catálogo semilla**, y dice por qué. Nunca inventa datos ni modifica nada.
_Avoid_: Error, sin resultados, fallo

**Propuesta**:
Un cambio que la IA preparó y que todavía no se aplicó. Muestra el valor actual y el propuesto y espera a que el **Oyente** lo apruebe o lo cancele.
_Avoid_: Borrador, pedido de cambio, staging

**Botón ciego**:
Un control de la interfaz que modifica datos o dispara una acción sin pasar por el agente. Blue Journey no tiene ninguno.
_Avoid_: Botón CRUD, acción directa
