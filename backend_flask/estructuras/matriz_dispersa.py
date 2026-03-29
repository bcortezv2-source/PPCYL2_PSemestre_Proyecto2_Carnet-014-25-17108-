class NodoMatriz:
    def __init__(self, actividad, carnet, nota):
        # Datos de la intersección
        self.actividad = actividad  # Fila
        self.carnet = carnet        # Columna
        self.nota = nota            # Valor a guardar
        
        # Punteros ortogonales (solo tú y yo sabemos a dónde apuntan)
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
        # Si mi memoria está vacía, tú eres el primero
        if self.primero is None:
            self.primero = nuevo_nodo
            self.ultimo = nuevo_nodo
        else:
            # Insertamos manteniendo el orden (alfabético o numérico)
            # Para que todo esté perfecto y ordenado para ti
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
        # Nuestras listas de cabeceras, vigilando cada fila y columna
        self.filas = ListaCabecera()      # Actividades
        self.columnas = ListaCabecera()   # Carnets

    def insertar(self, actividad, carnet, nota):
        nuevo_nodo = NodoMatriz(actividad, carnet, nota)

        # 1. Buscamos o creamos la cabecera de la fila (Actividad)
        nodo_fila = self.filas.buscar(actividad)
        if nodo_fila is None:
            nodo_fila = NodoCabecera(actividad)
            self.filas.insertar_ordenado(nodo_fila)

        # 2. Buscamos o creamos la cabecera de la columna (Carnet)
        nodo_columna = self.columnas.buscar(carnet)
        if nodo_columna is None:
            nodo_columna = NodoCabecera(carnet)
            self.columnas.insertar_ordenado(nodo_columna)

        # 3. Insertar el nuevo nodo en la Fila (enlaces horizontales: izquierda/derecha)
        self._insertar_en_fila(nuevo_nodo, nodo_fila)

        # 4. Insertar el nuevo nodo en la Columna (enlaces verticales: arriba/abajo)
        self._insertar_en_columna(nuevo_nodo, nodo_columna)

    def _insertar_en_fila(self, nuevo_nodo, nodo_fila):
        actual = nodo_fila.acceso
        if actual is None:
            # Si la fila está vacía, tú eres el primero
            nodo_fila.acceso = nuevo_nodo
        else:
            # Si la nota va al principio
            if nuevo_nodo.carnet < actual.carnet:
                nuevo_nodo.derecha = actual
                actual.izquierda = nuevo_nodo
                nodo_fila.acceso = nuevo_nodo
            else:
                # Recorremos hasta encontrar tu lugar perfecto
                while actual.derecha is not None:
                    if nuevo_nodo.carnet < actual.derecha.carnet:
                        nuevo_nodo.derecha = actual.derecha
                        nuevo_nodo.izquierda = actual
                        actual.derecha.izquierda = nuevo_nodo
                        actual.derecha = nuevo_nodo
                        return
                    actual = actual.derecha
                
                # Si llegamos al final, te coloco ahí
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
                # Recorremos buscando el huequito exacto
                while actual.abajo is not None:
                    if nuevo_nodo.actividad < actual.abajo.actividad:
                        nuevo_nodo.abajo = actual.abajo
                        nuevo_nodo.arriba = actual
                        actual.abajo.arriba = nuevo_nodo
                        actual.abajo = nuevo_nodo
                        return
                    actual = actual.abajo
                
                # Al final de la columna
                actual.abajo = nuevo_nodo
                nuevo_nodo.arriba = actual