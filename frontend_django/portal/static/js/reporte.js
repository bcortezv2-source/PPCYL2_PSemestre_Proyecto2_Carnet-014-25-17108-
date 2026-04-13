/**
 * reporte.js - Motor compartido de exportación a PDF para AcadNet
 */

function generarPDF(elementId, nombreArchivo) {
    const element = document.getElementById(elementId);
    
    if (!element) {
        console.error("Error: No se encontró el elemento " + elementId);
        return;
    }

    const opt = {
        margin:       0.5,
        filename:     nombreArchivo + '.pdf',
        image:        { type: 'jpeg', quality: 0.98 },
        // IMPORTANTE: useCORS permite capturar imágenes que vienen del servidor Flask
        html2canvas:  { scale: 2, backgroundColor: '#ffffff', useCORS: true },
        jsPDF:        { unit: 'in', format: 'letter', orientation: 'landscape' }
    };

    // Ejecutar la conversión
    html2pdf().set(opt).from(element).save();
}

// Lógica para cambiar de vistas en los reportes
function cambiarVistaReporte(valor) {
    const vistas = ['vista_matriz', 'vista_promedios', 'vista_tops'];
    vistas.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.style.display = 'none';
    });
    
    const vistaActiva = document.getElementById('vista_' + valor);
    if (vistaActiva) vistaActiva.style.display = 'block';
}