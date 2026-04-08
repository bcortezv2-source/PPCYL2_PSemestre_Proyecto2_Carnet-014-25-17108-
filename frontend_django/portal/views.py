from django.shortcuts import render, redirect
import requests

# URL de (Flask)
FLASK_URL = 'http://127.0.0.1:5000'

def login_view(request):
    if request.method == 'POST':
        usuario = request.POST.get('usuario')
        contrasenia = request.POST.get('contrasenia')
        
        try:
            # Django accede a Flask para verificar las credenciales. 
            respuesta = requests.post(f'{FLASK_URL}/login', json={'usuario': usuario, 'contrasenia': contrasenia})
            
            if respuesta.status_code == 200:
                datos = respuesta.json()
                rol = datos.get('rol')
                
                # Guardamos en la sesión quién entró para no olvidarlo
                request.session['usuario'] = usuario
                request.session['rol'] = rol
                
                # Redirigimos según el rol que nos diga Flask
                if rol == 'administrador':
                    return redirect('admin_dashboard')
                elif rol == 'tutor':
                    return redirect('tutor_dashboard')
                elif rol == 'estudiante':
                    return redirect('estudiante_dashboard')
            else:
                return render(request, 'portal/login.html', {'error': 'Credenciales incorrectas. No intenten engañarme.'})
        except requests.exceptions.RequestException:
            return render(request, 'portal/login.html', {'error': 'No puedo contactar a Flask, mi amor. ¿Está encendido?'})

    return render(request, 'portal/login.html')

from django.shortcuts import render, redirect
import requests
import xmltodict  # Nuestra nueva herramienta
import json       # Para manejar el formato JSON

FLASK_URL = 'http://127.0.0.1:5000'

# Vistas para cada rol

def admin_dashboard(request):
    if request.session.get('rol') != 'administrador': return redirect('login')
    
    xml_salida = ""
    if request.method == 'POST':
        xml_entrada = request.POST.get('xml_entrada', '')
        
        if xml_entrada:
            try:
                # convierte el texto XML en un diccionario de Python
                diccionario_datos = xmltodict.parse(xml_entrada)
                
                # empaqueta como JSON estrictamente como pide el PDF
                json_para_flask = json.dumps(diccionario_datos)
                
                # lo recibe Flask usando JSON
                respuesta = requests.post(f'{FLASK_URL}/cargar_configuracion', json=json.loads(json_para_flask))
                
                if respuesta.status_code == 200:
                    xml_salida = respuesta.text
                else:
                    xml_salida = "Error desde Flask: " + respuesta.text
            
            except Exception as e:
                xml_salida = f"Ay, mi amor, algo falló al convertir a JSON o contactar a Flask: {str(e)}"

    return render(request, 'portal/admin_dashboard.html', {'xml_salida': xml_salida})

def tutor_dashboard(request):
    # Solo los tutores pueden ver esto
    if request.session.get('rol') != 'tutor': return redirect('login')
    
    usuario = request.session.get('usuario')
    mensaje = ""
    
    if request.method == 'POST':
        tipo_accion = request.POST.get('tipo_accion')
        xml_entrada = request.POST.get('xml_entrada', '')
        
        if xml_entrada:
            try:
                # Si mandan horarios, usamos la ruta de Regex y Pilas
                if tipo_accion == 'horarios':
                    res = requests.post(f'{FLASK_URL}/cargar_horarios', data=xml_entrada.encode('utf-8'))
                    mensaje = str(res.json()) if res.status_code == 200 else "Error al procesar."
                # Si mandan notas, usamos la ruta de nuestra Matriz Dispersa
                elif tipo_accion == 'notas':
                    res = requests.post(f'{FLASK_URL}/ingresar_notas', data=xml_entrada.encode('utf-8'))
                    mensaje = str(res.json()) if res.status_code == 200 else "Error al procesar."
            except Exception:
                mensaje = "No pude conectarme con Flask, cielo."

    return render(request, 'portal/tutor_dashboard.html', {'usuario': usuario, 'mensaje': mensaje})

def estudiante_dashboard(request):
    if request.session.get('rol') != 'estudiante': return redirect('login')
    return render(request, 'portal/estudiante_dashboard.html')

def logout_view(request):
    request.session.flush() # Borramos su rastro
    return redirect('login')