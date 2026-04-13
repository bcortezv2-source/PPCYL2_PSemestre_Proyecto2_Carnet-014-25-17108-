from django.shortcuts import render, redirect
import requests
import xmltodict
import json

# URL para comunicación interna entre contenedores (Docker)
FLASK_URL = 'http://backend-api:5000'

# URL para que el NAVEGADOR del usuario encuentre las imágenes en AWS
# Cambia esta IP si alguna vez reinicias la instancia y AWS te da una nueva
PUBLIC_URL = 'http://18.222.231.151:5000'

def login_view(request):
    """Maneja el acceso al sistema y redirección por roles."""
    error = ""
    if request.method == 'POST':
        usuario = request.POST.get('usuario')
        contrasenia = request.POST.get('contrasenia')
        try:
            res = requests.post(f'{FLASK_URL}/login', json={"usuario": usuario, "contrasenia": contrasenia})
            if res.status_code == 200:
                data = res.json()
                if data.get('valido'):
                    request.session['usuario'] = usuario
                    request.session['rol'] = data.get('rol')
                    
                    if data['rol'] == 'administrador': return redirect('admin_dashboard')
                    elif data['rol'] == 'tutor': return redirect('tutor_dashboard')
                    elif data['rol'] == 'estudiante': return redirect('estudiante_dashboard')
            error = "Credenciales incorrectas o usuario no registrado."
        except Exception as e:
            error = f"Error de conexión con el backend: {str(e)}"
            
    return render(request, 'portal/login.html', {'error': error})

def logout_view(request):
    """Limpia la sesión y sale del sistema."""
    request.session.flush()
    return redirect('login')

def admin_dashboard(request):
    """Panel de Administración: Carga masiva, listado de usuarios y reporte general."""
    if request.session.get('rol') != 'administrador': return redirect('login')

    xml_salida = ""
    usuarios = {"tutores": [], "estudiantes": []}
    reporte_cursos = []
    reporte_url = ""
    tab = request.GET.get('tab', 'carga')

    try:
        if tab == 'usuarios':
            res = requests.get(f'{FLASK_URL}/ver_usuarios')
            if res.status_code == 200: usuarios = res.json()
        elif tab == 'cursos':
            res_c = requests.get(f'{FLASK_URL}/reporte_admin_cursos')
            if res_c.status_code == 200: reporte_cursos = res_c.json().get('cursos_asignados', [])
        elif tab == 'reportes':
            res_r = requests.get(f'{FLASK_URL}/reporte_admin_general')
            if res_r.status_code == 200: 
                # TRADUCCIÓN DE URL: Atrapa 127.0.0.1 o backend-api y lo vuelve público
                url_interna = res_r.json().get('url', '')
                reporte_url = url_interna.replace('http://127.0.0.1:5000', PUBLIC_URL).replace('http://backend-api:5000', PUBLIC_URL)
    except Exception as e:
        xml_salida = f"Error de comunicación: {str(e)}"

    if request.method == 'POST':
        xml_entrada = request.POST.get('xml_entrada', '')
        if xml_entrada:
            try:
                diccionario = xmltodict.parse(xml_entrada)
                respuesta = requests.post(f'{FLASK_URL}/cargar_configuracion', json=diccionario)
                xml_salida = respuesta.text if respuesta.status_code == 200 else f"Error: {respuesta.text}"
            except Exception as e:
                xml_salida = f"Error de formato XML: {str(e)}"

    return render(request, 'portal/admin_dashboard.html', {
        'xml_salida': xml_salida, 'usuarios': usuarios, 
        'reporte_cursos': reporte_cursos, 'reporte_url': reporte_url, 'tab': tab
    })

def tutor_dashboard(request):
    """Panel de Tutor: Gestión de notas, horarios y reporte por materia."""
    if request.session.get('rol') != 'tutor': return redirect('login')
    usuario = request.session.get('usuario')
    
    mensaje, reporte_url = "", ""
    datos_graficas_json = "{}"  
    errores_validacion = []
    horarios, cursos_asignados = [], []
    tab = request.GET.get('tab', 'carga')

    try:
        if tab == 'horarios':
            res_h = requests.get(f'{FLASK_URL}/horarios_tutor/{usuario}')
            if res_h.status_code == 200: horarios = res_h.json().get('horarios', [])
        elif tab == 'cursos':
            res_c = requests.get(f'{FLASK_URL}/cursos_tutor/{usuario}')
            if res_c.status_code == 200: cursos_asignados = res_c.json().get('cursos', [])
        elif tab == 'reportes':
            res_r = requests.get(f'{FLASK_URL}/reporte_tutor_materia/{usuario}')
            if res_r.status_code == 200: 
                # TRADUCCIÓN DE URL
                url_interna = res_r.json().get('url', '')
                reporte_url = url_interna.replace('http://127.0.0.1:5000', PUBLIC_URL).replace('http://backend-api:5000', PUBLIC_URL)
            
            res_g = requests.get(f'{FLASK_URL}/datos_graficas_tutor/{usuario}')
            if res_g.status_code == 200: 
                datos_graficas_json = json.dumps(res_g.json())
    except Exception as e:
        errores_validacion.append(f"Error de red: {str(e)}")

    if request.method == 'POST':
        tipo = request.POST.get('tipo_accion')
        xml = request.POST.get('xml_entrada', '')
        if xml:
            try:
                ruta = 'cargar_horarios' if tipo == 'horarios' else 'ingresar_notas'
                res = requests.post(f'{FLASK_URL}/{ruta}?tutor_id={usuario}', data=xml.encode('utf-8'))
                data = res.json()
                mensaje = data.get('mensaje', 'Procesado.')
                if 'errores' in data: errores_validacion.extend(data['errores'])
            except Exception as e:
                errores_validacion.append(str(e))

    return render(request, 'portal/tutor_dashboard.html', {
        'usuario': usuario, 'mensaje': mensaje, 'errores': errores_validacion, 
        'horarios': horarios, 'cursos_asignados': cursos_asignados, 
        'reporte_url': reporte_url, 'datos_graficas_json': datos_graficas_json, 'tab': tab
    })

def estudiante_dashboard(request):
    """Panel de Estudiante: Consulta de notas (matriz) y horarios personales."""
    if request.session.get('rol') != 'estudiante': return redirect('login')
    usuario = request.session.get('usuario')
    notas_agrupadas = {}
    horarios, reporte_url = [], ""
    error = ""
    tab = request.GET.get('tab', 'notas')

    try:
        if tab == 'notas':
            res_n = requests.get(f'{FLASK_URL}/notas_estudiante/{usuario}')
            if res_n.status_code == 200: 
                for n in res_n.json().get('notas', []):
                    curso = n.get('curso', 'Materia sin asignar')
                    valor = float(n.get('valor', 0)) 
                    if curso not in notas_agrupadas: 
                        notas_agrupadas[curso] = {'actividades': [], 'total': 0}
                    notas_agrupadas[curso]['actividades'].append(n)
                    notas_agrupadas[curso]['total'] += valor
        elif tab == 'horarios':
            res_h = requests.get(f'{FLASK_URL}/horarios_estudiante/{usuario}')
            if res_h.status_code == 200: horarios = res_h.json().get('horarios', [])
        elif tab == 'reportes':
            res_r = requests.get(f'{FLASK_URL}/reporte_estudiante_notas/{usuario}')
            if res_r.status_code == 200: 
                # TRADUCCIÓN DE URL
                url_interna = res_r.json().get('url', '')
                reporte_url = url_interna.replace('http://127.0.0.1:5000', PUBLIC_URL).replace('http://backend-api:5000', PUBLIC_URL)
    except Exception as e:
        error = f"Error al conectar con la bóveda: {str(e)}"

    return render(request, 'portal/estudiante_dashboard.html', {
        'usuario': usuario, 'notas_agrupadas': notas_agrupadas, 
        'horarios': horarios, 'reporte_url': reporte_url, 'error': error, 'tab': tab
    })