class NodoMatriz:
    def __init__(self, curso, actividad, carnet, nota):
        # Datos de la intersección
        self.curso = curso          # <-- GUARDA EL CÓDIGO DEL CURSO
        self.actividad = actividad  # Fila
        self.carnet = carnet        # Columna
        self.nota = nota            # Valor a guardar
        
        # Punteros ortogonales
        self.arriba = None
        self.abajo = None
        self.derecha = None
        self.izquierda = None

class NodoCabecera:
    def __init__(self, id_cabecera):
        self.id = id_cabecera  # Puede ser el nombre de la actividad o el carnet
        self.siguiente = None
        self.anterior = None
        self.acceso = None     # Este puntero nos llevará al primer NodoMatriz de esta fila o columna

class ListaCabecera:
    def __init__(self):
        self.primero = None
        self.ultimo = None

    def insertar_ordenado(self, nuevo_nodo):
        # Si la lista está vacía, el nuevo nodo es el primero y el último
        if self.primero is None:
            self.primero = nuevo_nodo
            self.ultimo = nuevo_nodo
        else:
            # Insertamos manteniendo el orden (alfabético o numérico)
            if nuevo_nodo.id < self.primero.id:
                nuevo_nodo.siguiente = self.primero
                self.primero.anterior = nuevo_nodo
                self.primero = nuevo_nodo
            elif nuevo_nodo.id > self.ultimo.id:
                self.ultimo.siguiente = nuevo_nodo
                nuevo_nodo.anterior = self.ultimo
                self.ultimo = nuevo_nodo
            else:
                actual = self.primero
                while actual is not None:
                    if nuevo_nodo.id < actual.id:
                        nuevo_nodo.siguiente = actual
                        nuevo_nodo.anterior = actual.anterior
                        actual.anterior.siguiente = nuevo_nodo
                        actual.anterior = nuevo_nodo
                        break
                    actual = actual.siguiente

    def buscar(self, id_cabecera):
        actual = self.primero
        while actual is not None:
            if actual.id == id_cabecera:
                return actual
            actual = actual.siguiente
        return None
    

class MatrizDispersa:
    def __init__(self):
        # listas de cabeceras
        self.filas = ListaCabecera()      # Actividades
        self.columnas = ListaCabecera()   # Carnets

    def insertar(self, curso, actividad, carnet, nota):
        nuevo_nodo = NodoMatriz(curso, actividad, carnet, nota)  
        # busca o crea la cabecera de la fila (Actividad)
        nodo_fila = self.filas.buscar(actividad)
        if nodo_fila is None:
            nodo_fila = NodoCabecera(actividad)
            self.filas.insertar_ordenado(nodo_fila)

        # busca o crea la cabecera de la columna (Carnet)
        nodo_columna = self.columnas.buscar(carnet)
        if nodo_columna is None:
            nodo_columna = NodoCabecera(carnet)
            self.columnas.insertar_ordenado(nodo_columna)

        # inserta el nuevo nodo en la Fila (enlaces horizontales: izquierda/derecha)
        self._insertar_en_fila(nuevo_nodo, nodo_fila)

        # inserta el nuevo nodo en la Columna (enlaces verticales: arriba/abajo)
        self._insertar_en_columna(nuevo_nodo, nodo_columna)

    def _insertar_en_fila(self, nuevo_nodo, nodo_fila):
        actual = nodo_fila.acceso
        if actual is None:
            # Si la fila está vacía, simplemente coloco el nuevo nodo
            nodo_fila.acceso = nuevo_nodo
        else:
            # Si la nota va al principio
            if nuevo_nodo.carnet < actual.carnet:
                nuevo_nodo.derecha = actual
                actual.izquierda = nuevo_nodo
                nodo_fila.acceso = nuevo_nodo
            else:
                # recorremos buscando el espacio en medio
                while actual.derecha is not None:
                    if nuevo_nodo.carnet < actual.derecha.carnet:
                        nuevo_nodo.derecha = actual.derecha
                        nuevo_nodo.izquierda = actual
                        actual.derecha.izquierda = nuevo_nodo
                        actual.derecha = nuevo_nodo
                        return
                    actual = actual.derecha
                
                # Si no encontramos un espacio en medio, lo colocamos al final
                actual.derecha = nuevo_nodo
                nuevo_nodo.izquierda = actual

    def _insertar_en_columna(self, nuevo_nodo, nodo_columna):
        actual = nodo_columna.acceso
        if actual is None:
            # Si la columna está vacía
            nodo_columna.acceso = nuevo_nodo
        else:
            # Si la nota va hasta arriba
            if nuevo_nodo.actividad < actual.actividad:
                nuevo_nodo.abajo = actual
                actual.arriba = nuevo_nodo
                nodo_columna.acceso = nuevo_nodo
            else:
                # Recorremos buscando el espacio en medio
                while actual.abajo is not None:
                    if nuevo_nodo.actividad < actual.abajo.actividad:
                        nuevo_nodo.abajo = actual.abajo
                        nuevo_nodo.arriba = actual
                        actual.abajo.arriba = nuevo_nodo
                        actual.abajo = nuevo_nodo
                        return
                    actual = actual.abajo
                
                # Si no encontramos un espacio en medio, lo colocamos al final
                actual.abajo = nuevo_nodo
                nuevo_nodo.arriba = actual

    def generar_codigo_dot(self):
        """Genera el código en lenguaje DOT para dibujar grafico en Graphviz"""
        # Limpiamos nombres para que Graphviz no detecte caracteres raros en los IDs de los nodos
        def limpiar_id(texto):
            return str(texto).replace(" ", "_").replace("-", "_").replace(".", "")

        dot = "digraph MatrizDispersa {\n"
        dot += '  node [shape=box, style=filled, fillcolor="#fce4ec", color="#d81b60", fontcolor="#880e4f", fontname="Arial", width=1.5];\n'
        dot += '  edge [color="#f06292"];\n'
        dot += "  rankdir=TB;\n\n" # De arriba hacia abajo

        # Si mi matriz está vacía, no hay nada que dibujar
        if self.filas.primero is None or self.columnas.primero is None:
            dot += '  Vacio [label="Matriz Vacía, mi amor"];\n'
            dot += "}\n"
            return dot

        # EL NODO RAÍZ (La esquina superior izquierda)
        dot += '  Raiz [label="AcadNet", fillcolor="#d81b60", fontcolor="white"];\n\n'

        # LAS CABECERAS DE LAS COLUMNAS (Los Carnets)
        dot += "  // --- Columnas (Carnets) ---\n"
        actual_col = self.columnas.primero
        grupo = 1
        while actual_col is not None:
            dot += f'  C_{actual_col.id} [label="Carnet:\\n{actual_col.id}", group={grupo}];\n'
            actual_col.grupo = grupo # Truco para alinear Graphviz
            actual_col = actual_col.siguiente
            grupo += 1

        # Alineamos la raíz y las columnas en la misma fila (rank=same)
        dot += "  { rank=same; Raiz; "
        actual_col = self.columnas.primero
        while actual_col is not None:
            dot += f"C_{actual_col.id}; "
            actual_col = actual_col.siguiente
        dot += "}\n"

        # Enlazamos la raíz con la primera columna y luego las columnas entre sí
        actual_col = self.columnas.primero
        dot += f"  Raiz -> C_{actual_col.id};\n"
        while actual_col.siguiente is not None:
            dot += f"  C_{actual_col.id} -> C_{actual_col.siguiente.id} [dir=both];\n"
            actual_col = actual_col.siguiente

        # LAS CABECERAS DE LAS FILAS (Las Actividades)
        dot += "\n  // --- Filas (Actividades) ---\n"
        actual_fila = self.filas.primero
        while actual_fila is not None:
            id_f = limpiar_id(actual_fila.id)
            dot += f'  F_{id_f} [label="{actual_fila.id}", group=0];\n'
            actual_fila = actual_fila.siguiente

        # Enlazamos la raíz con la primera fila y luego las filas entre sí (hacia abajo)
        actual_fila = self.filas.primero
        id_primera_f = limpiar_id(actual_fila.id)
        dot += f"  Raiz -> F_{id_primera_f};\n"
        while actual_fila.siguiente is not None:
            id_f = limpiar_id(actual_fila.id)
            id_siguiente_f = limpiar_id(actual_fila.siguiente.id)
            dot += f"  F_{id_f} -> F_{id_siguiente_f} [dir=both];\n"
            actual_fila = actual_fila.siguiente

        # LAS NOTAS (Los nodos internos)
        dot += "\n  // --- Nodos de Datos (Notas) ---\n"
        actual_fila = self.filas.primero
        while actual_fila is not None:
            id_f = limpiar_id(actual_fila.id)
            nodo_actual = actual_fila.acceso
            
            # Alineamos toda la fila
            dot += f"  {{ rank=same; F_{id_f}; "
            while nodo_actual is not None:
                id_nodo = f"N_{id_f}_{nodo_actual.carnet}"
                dot += f"{id_nodo}; "
                nodo_actual = nodo_actual.derecha
            dot += "}\n"

            # Creamos los nodos
            nodo_actual = actual_fila.acceso
            while nodo_actual is not None:
                id_nodo = f"N_{id_f}_{nodo_actual.carnet}"
                # Buscamos el grupo de la columna para que baje en línea recta perfecta
                nodo_col = self.columnas.buscar(nodo_actual.carnet)
                dot += f'  {id_nodo} [label="Nota:\\n{nodo_actual.nota}", group={nodo_col.grupo}];\n'
                nodo_actual = nodo_actual.derecha
            
            # Enlazamos horizontalmente (Izquierda - Derecha)
            nodo_actual = actual_fila.acceso
            if nodo_actual is not None:
                id_primer_nodo = f"N_{id_f}_{nodo_actual.carnet}"
                dot += f"  F_{id_f} -> {id_primer_nodo};\n"
                while nodo_actual.derecha is not None:
                    id_actual = f"N_{id_f}_{nodo_actual.carnet}"
                    id_derecho = f"N_{id_f}_{nodo_actual.derecha.carnet}"
                    dot += f"  {id_actual} -> {id_derecho} [dir=both];\n"
                    nodo_actual = nodo_actual.derecha
            actual_fila = actual_fila.siguiente

        # ENLACES VERTICALES (Arriba - Abajo)
        dot += "\n  // --- Enlaces Verticales ---\n"
        actual_col = self.columnas.primero
        while actual_col is not None:
            nodo_actual = actual_col.acceso
            if nodo_actual is not None:
                id_f = limpiar_id(nodo_actual.actividad)
                id_primer_nodo = f"N_{id_f}_{nodo_actual.carnet}"
                dot += f"  C_{actual_col.id} -> {id_primer_nodo};\n"
                while nodo_actual.abajo is not None:
                    id_actual = f"N_{limpiar_id(nodo_actual.actividad)}_{nodo_actual.carnet}"
                    id_abajo = f"N_{limpiar_id(nodo_actual.abajo.actividad)}_{nodo_actual.abajo.carnet}"
                    dot += f"  {id_actual} -> {id_abajo} [dir=both];\n"
                    nodo_actual = nodo_actual.abajo
            actual_col = actual_col.siguiente

        dot += "}\n"
        return dot