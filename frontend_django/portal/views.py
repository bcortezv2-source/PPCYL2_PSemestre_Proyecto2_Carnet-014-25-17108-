from django.shortcuts import render, redirect
import requests
import xmltodict
import json

FLASK_URL = 'http://127.0.0.1:5000'

def login_view(request):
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
    request.session.flush()
    return redirect('login')

def admin_dashboard(request):
    """Vista del administrador: Permite carga, visualización de usuarios y cursos asignados."""
    if request.session.get('rol') != 'administrador': return redirect('login')

    xml_salida = ""
    usuarios = {"tutores": [], "estudiantes": []}
    reporte_cursos = []
    
    tab = request.GET.get('tab', 'carga')

    try:
        if tab == 'usuarios':
            res = requests.get(f'{FLASK_URL}/ver_usuarios')
            if res.status_code == 200: usuarios = res.json()
        elif tab == 'cursos':
            res_c = requests.get(f'{FLASK_URL}/reporte_admin_cursos')
            if res_c.status_code == 200: reporte_cursos = res_c.json().get('cursos_asignados', [])
    except Exception as e:
        xml_salida = f"Error al cargar datos del servidor: {str(e)}"

    if request.method == 'POST':
        xml_entrada = request.POST.get('xml_entrada', '')
        if xml_entrada:
            try:
                diccionario_datos = xmltodict.parse(xml_entrada)
                json_para_flask = json.dumps(diccionario_datos)
                respuesta = requests.post(f'{FLASK_URL}/cargar_configuracion', json=json.loads(json_para_flask))

                if respuesta.status_code == 200: xml_salida = respuesta.text
                else: xml_salida = f"Error del servidor: {respuesta.text}"
            except Exception as e:
                xml_salida = f"Error local al parsear el archivo: {str(e)}"

    return render(request, 'portal/admin_dashboard.html', {
        'xml_salida': xml_salida,
        'usuarios': usuarios,
        'reporte_cursos': reporte_cursos,
        'tab': tab
    })

def tutor_dashboard(request):
    if request.session.get('rol') != 'tutor': return redirect('login')
    usuario = request.session.get('usuario')
    mensaje = ""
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
    except Exception as e:
        errores_validacion.append(f"Error al obtener datos: {str(e)}")

    if request.method == 'POST':
        tipo_accion = request.POST.get('tipo_accion')
        xml_entrada = request.POST.get('xml_entrada', '')

        if xml_entrada:
            try:
                if tipo_accion == 'horarios':
                    res = requests.post(f'{FLASK_URL}/cargar_horarios?tutor_id={usuario}', data=xml_entrada.encode('utf-8'))
                    data = res.json()
                    mensaje = data.get('mensaje', 'Procesamiento de horarios finalizado.')
                    if 'errores' in data: errores_validacion.extend(data.get('errores', []))
                    elif 'error' in data: errores_validacion.append(data.get('error'))
                    if tab == 'horarios':
                        res_h = requests.get(f'{FLASK_URL}/horarios_tutor/{usuario}')
                        if res_h.status_code == 200: horarios = res_h.json().get('horarios', [])
                elif tipo_accion == 'notas':
                    res = requests.post(f'{FLASK_URL}/ingresar_notas?tutor_id={usuario}', data=xml_entrada.encode('utf-8'))
                    data = res.json()
                    mensaje = data.get('mensaje', 'Procesamiento de notas finalizado.')
                    if 'errores' in data: errores_validacion.extend(data.get('errores', []))
                    elif 'error' in data: errores_validacion.append(data.get('error'))
            except Exception as e:
                errores_validacion.append(f"Error de conexión con el backend: {str(e)}")

    return render(request, 'portal/tutor_dashboard.html', {
        'usuario': usuario, 'mensaje': mensaje, 'errores': errores_validacion, 
        'horarios': horarios, 'cursos_asignados': cursos_asignados, 'tab': tab
    })

def estudiante_dashboard(request):
    if request.session.get('rol') != 'estudiante': return redirect('login')
    usuario = request.session.get('usuario')
    notas_agrupadas = {}
    horarios = []
    error = ""
    tab = request.GET.get('tab', 'notas')

    try:
        if tab == 'notas':
            res_n = requests.get(f'{FLASK_URL}/notas_estudiante/{usuario}')
            if res_n.status_code == 200: 
                for n in res_n.json().get('notas', []):
                    curso = n.get('curso', 'Sin Asignar')
                    if curso not in notas_agrupadas: notas_agrupadas[curso] = []
                    notas_agrupadas[curso].append(n)
        elif tab == 'horarios':
            res_h = requests.get(f'{FLASK_URL}/horarios_estudiante/{usuario}')
            if res_h.status_code == 200: horarios = res_h.json().get('horarios', [])
    except Exception as e:
        error = "Error de conexión con el servidor de datos."

    return render(request, 'portal/estudiante_dashboard.html', {
        'usuario': usuario, 'notas_agrupadas': notas_agrupadas, 
        'horarios': horarios, 'error': error, 'tab': tab
    })