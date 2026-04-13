Aquí tienes el documento unificado, formateado profesionalmente con Markdown y sin un solo emoji, listo para copiar y pegar en tu repositorio:

Markdown
# AcadNet - Sistema de Gestión Académica

**INTEGRANTES:**
* Brayan Alexander Alfonso Cortez Vicente - 014-25-17108
* Antonhy Bladimir Rodriguez Caceres - 014-25-27
* Kevin Alexander Lopez Escobar - 014-25-8237
* Erwin Alexander Acajabon Gomez - 014-25-6753

AcadNet es una plataforma integral de gestión académica diseñada bajo una arquitectura desacoplada de microservicios. El sistema permite la administración de cursos, estudiantes y catedráticos, utilizando estructuras de datos avanzadas (Matriz Dispersa) para el manejo eficiente de calificaciones y reportes en tiempo real.

---

## Arquitectura del Sistema
El proyecto se divide en dos componentes principales que se comunican a través de una API REST:

* **Frontend (Django):** Encargado de la capa de presentación (MVT). Gestiona las sesiones de usuario y renderiza las interfaces interactivas consumiendo servicios del backend.
* **Backend (Flask):** Actúa como el motor lógico y de persistencia. Implementa las estructuras de datos abstractas y genera reportes dinámicos utilizando Graphviz.

---

## Tecnologías Utilizadas
* **Lenguaje:** Python 3.x
* **Web Frameworks:** Django (Frontend) & Flask (Backend)
* **Estructuras de Datos:** Matriz Dispersa (Listas Ortogonales), Pilas (Lógica de horarios).
* **Reportes:** Graphviz (DOT), Chart.js (Visualización), html2pdf.js (Exportación).
* **Persistencia:** XML (Base de datos basada en archivos).

---

## Estructura del Proyecto
```text
AcadNet/
├── backend/ (Flask API)
│   ├── estructuras/
│   │   └── matriz_dispersa.py    # Implementación de Listas Ortogonales
│   ├── registros/                # Persistencia XML (Bóveda)
│   ├── app.py                    # Motor principal y Endpoints
│   └── reporte.js                # Lógica de exportación compartida
├── frontend/ (Django App)
│   ├── portal/
│   │   ├── templates/            # Dashboards (Admin, Tutor, Estudiante)
│   │   └── views.py              # Consumo de API y lógica de plantillas
│   └── static/
│       ├── css/                  # Estilos institucionales
│       └── js/                   # Scripts de interactividad
└── manage.py
Lógica de Negocio y Estructuras
1. Matriz Dispersa (Calificaciones)
Se implementó una Matriz Dispersa para gestionar las notas. A diferencia de una matriz tradicional, esta solo reserva memoria para los datos existentes (intersección Alumno/Actividad), utilizando nodos con punteros cuádruples (arriba, abajo, izquierda, derecha) y cabeceras de filas y columnas ordenadas.

2. Reglas de Integridad Académica
Límite de 100 puntos: El sistema valida que la sumatoria de actividades por curso no exceda los 100 puntos.

Upsert Automático: Si se carga una nota para una actividad y carnet ya existentes, el sistema actualiza el valor en lugar de duplicar el nodo.

Validación de Horarios: Uso de una Pila para procesar horarios XML y detectar colisiones mediante comparaciones de intervalos de tiempo.

Módulos de Reportes
El sistema genera tres tipos de reportes visuales de alta fidelidad:

Administrador: Mosaico organizado de 3 columnas que muestra el rendimiento general por curso y estadísticas de aprobación/reprobación.

Tutor: Matriz estructurada (Tabla) que cruza alumnos vs actividades, incluyendo promedios dinámicos y exportación a PDF.

Estudiante: Boleta de calificaciones oficial con desglose detallado de actividades y semáforo de aprobación.

Instalación y Configuración
Prerrequisitos
Python 3.10+

Graphviz instalado en el sistema operativo (agregado al PATH).

Configuración del Backend (Flask)
Navegar a la carpeta backend/.

Instalar dependencias: pip install flask flask-cors

Ejecutar el servidor: python app.py
El servidor correrá en http://127.0.0.1:5000

Configuración del Frontend (Django)
Navegar a la carpeta raíz del proyecto.

Instalar dependencias: pip install django requests

Ejecutar el portal: python manage.py runserver
El portal estará disponible en http://127.0.0.1:8000

Uso del Sistema
Carga Inicial: El Administrador debe cargar el archivo de configuración XML para poblar la base de datos de cursos y usuarios.

Gestión de Tutor: El tutor puede cargar notas y horarios mediante XML. El sistema validará automáticamente las reglas de 100 puntos y colisiones horarias.

Consulta: Todos los usuarios pueden visualizar y descargar sus reportes en formato PDF desde la pestaña "Reportes".