**Anterior**

<configuracion>

&#x20;   <cursos>

&#x20;       <curso codigo="0771">Introduccion a la programacion</curso>

&#x20;       <curso codigo="0772">Estructuras de Datos</curso>

&#x20;   </cursos>

&#x20;   <tutores>

&#x20;       <tutor registro\_personal="1001" contrasenia="tutor123">Carlos Arias</tutor>

&#x20;   </tutores>

&#x20;   <estudiantes>

&#x20;       <estudiante carnet="2024001" contrasenia="est123">William Guala</estudiante>

&#x20;   </estudiantes>

&#x20;   <asignaciones>

&#x20;       <c\_tutores>

&#x20;           <tutor\_curso codigo="0771">1001</tutor\_curso>

&#x20;       </c\_tutores>

&#x20;       <c\_estudiante>

&#x20;           <estudiante\_curso codigo="0771">2024001</estudiante\_curso>

&#x20;           <estudiante\_curso codigo="0772">2024001</estudiante\_curso>

&#x20;       </c\_estudiante>

&#x20;   </asignaciones>

</configuracion>



**Nuevo archivo de configuración (Cambia la asignación de tutor a cursos)**

<configuracion>

&#x20;   <cursos>

&#x20;       <curso codigo="0771">Introduccion a la programacion y computacion 2</curso>

&#x20;       <curso codigo="0772">Estructuras de Datos</curso>

&#x20;       <curso codigo="0773">Manejo e Implementacion de Archivos</curso>

&#x20;   </cursos>

&#x20;   <tutores>

&#x20;       <tutor registro\_personal="1001" contrasenia="tutor123">Carlos Arias</tutor>

&#x20;       <tutor registro\_personal="1002" contrasenia="tutor456">Luis Espino</tutor>

&#x20;   </tutores>

&#x20;   <estudiantes>

&#x20;       <estudiante carnet="2024001" contrasenia="est123">William Guala</estudiante>

&#x20;       <estudiante carnet="2024002" contrasenia="est456">Ana Perez</estudiante>

&#x20;   </estudiantes>

&#x20;   <asignaciones>

&#x20;       <c\_tutores>

&#x20;           <tutor\_curso codigo="0771">1001</tutor\_curso>

&#x20;           <tutor\_curso codigo="0772">1002</tutor\_curso>

&#x20;       </c\_tutores>

&#x20;       <c\_estudiante>

&#x20;           <estudiante\_curso codigo="0771">2024001</estudiante\_curso>

&#x20;           <estudiante\_curso codigo="0772">2024001</estudiante\_curso>

&#x20;           <estudiante\_curso codigo="0771">2024002</estudiante\_curso>

&#x20;       </c\_estudiante>

&#x20;   </asignaciones>

</configuracion>

