AcadNet - Sistema de Gestión Académica
INTEGRANTES:

Brayan Alexander Alfonso Cortez Vicente - 014-25-17108

Antonhy Bladimir Rodriguez Caceres - 014-25-27

Kevin Alexander Lopez Escobar - 014-25-8237

Erwin Alexander Acajabon Gomez - 014-25-6753

AcadNet es una plataforma de gestión académica diseñada bajo una arquitectura de microservicios. El sistema utiliza estructuras de datos avanzadas como Matrices Dispersas Ortogonales y Pilas para el manejo eficiente de registros académicos, calificaciones y validación de horarios en tiempo real.

Arquitectura de Contenedores
El sistema se despliega mediante Docker Compose y se divide en dos contenedores independientes que garantizan el aislamiento de procesos:

acadnet-frontend (Django):

Puerto: 8000

Función: Capa de presentación y gestión de sesiones. Actúa como cliente de la API, consumiendo los recursos del backend y renderizando las plantillas de usuario.

acadnet-backend (Flask):

Puerto: 5000

Función: Motor lógico y de persistencia. Contiene la implementación de la Matriz Dispersa, procesa los archivos XML y genera reportes gráficos mediante Graphviz.

Catálogo de Endpoints (Backend API)
La comunicación entre componentes se realiza a través de las siguientes rutas de la API REST:

Autenticación y Usuarios
POST /login: Verifica las credenciales de acceso y retorna el rol del usuario (Administrador, Tutor o Estudiante).

GET /ver_usuarios: Retorna el listado completo de tutores y estudiantes registrados en el sistema.

Carga de Información (Persistencia XML)
POST /cargar_configuracion: Recibe un archivo XML para poblar la base de datos de cursos, usuarios y asignaciones iniciales.

POST /cargar_horarios?tutor_id={id}: Procesa horarios mediante una estructura de Pila y valida colisiones de tiempo para un tutor específico.

POST /ingresar_notas?tutor_id={id}: Inserta o actualiza calificaciones en la Matriz Dispersa, validando el límite de 100 puntos por curso.

Consultas de Datos
GET /notas_estudiante/{carnet}: Recupera todas las calificaciones asociadas a un estudiante desde la Matriz Dispersa.

GET /horarios_tutor/{tutor_id}: Retorna los horarios asignados a un tutor específico.

GET /horarios_estudiante/{estudiante_id}: Retorna los horarios consolidados de los cursos en los que el estudiante está inscrito.

GET /cursos_tutor/{tutor_id}: Lista los códigos y nombres de los cursos asignados a un tutor.

Reportes y Gráficas
GET /reporte_admin_general: Genera un mosaico en Graphviz con el rendimiento general de todos los cursos.

GET /reporte_tutor_materia/{tutor_id}: Genera una tabla comparativa de estudiantes vs actividades para los cursos del tutor.

GET /reporte_estudiante_notas/{carnet}: Genera la boleta de calificaciones oficial en formato visual.

GET /datos_graficas_tutor/{tutor_id}: Retorna datos estructurados en JSON para la generación de gráficas estadísticas en el frontend (Chart.js).

GET /get_reporte/{nombre_archivo}: Permite la descarga y visualización de los archivos PNG generados por Graphviz.

Lógica de Estructuras de Datos
Matriz Dispersa Ortogonal
Se utiliza para la gestión de calificaciones. La implementación se basa en nodos con punteros en cuatro direcciones, permitiendo el acceso por filas (cursos) y columnas (estudiantes) de forma eficiente. Esta estructura optimiza la memoria al no almacenar celdas vacías.

Gestión de Horarios con Pilas
La carga de horarios utiliza una estructura de Pila para procesar los nodos del XML. Durante el desapilado, el sistema ejecuta un algoritmo de detección de colisiones comparando los intervalos de tiempo (Hora Inicio y Hora Fin) contra los registros ya existentes en la base de datos.

Configuración del Entorno
Despliegue con Docker
Para levantar la infraestructura completa en AWS o entorno local:

Bash
sudo docker compose up -d --build
Acceso al Sistema
Portal Web: http://18.222.231.151:8000

API Documentation: http://18.222.231.151:5000/

Documentación técnica para el Proyecto Final de Programación.