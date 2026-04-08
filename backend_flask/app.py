from flask import Flask, request, Response, jsonify
from flask_cors import CORS
import xml.etree.ElementTree as ET
import re
import os  
from estructuras.matriz_dispersa import MatrizDispersa

app = Flask(__name__)
CORS(app)

# --- RUTAS ABSOLUTAS INQUEBRANTABLES ---
# Obligamos a Flask a saber exactamente dónde está parado
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CARPETA_REGISTROS = os.path.join(BASE_DIR, "registros")

# --- NUESTRAS ESTRUCTURAS DE DATOS GLOBALES ---
matriz_notas = MatrizDispersa()

cursos_db = {}
tutores_db = {}
estudiantes_db = {}
asignaciones_tutores_db = []
asignaciones_estudiantes_db = []

usuarios_registrados = {
    "AdminPPCYL2": {"password": "AdminPPCYL2771", "rol": "administrador"}
}

# --- CLASE PILA ---
class Pila:
    def __init__(self):
        self.items = []
    def push(self, item): self.items.append(item)
    def pop(self): return self.items.pop() if not self.is_empty() else None
    def is_empty(self): return len(self.items) == 0

# --- MAGIA DE PERSISTENCIA ---
def cargar_boveda_secreta():
    """Lee el XML físico al encender el servidor usando la ruta absoluta"""
    ruta = os.path.join(CARPETA_REGISTROS, "base_de_datos.xml")
    if os.path.exists(ruta):
        try:
            tree = ET.parse(ruta)
            root = tree.getroot()
            
            for c in root.find('cursos').findall('curso'):
                cursos_db[c.get('codigo')] = c.text
                
            for t in root.find('tutores').findall('tutor'):
                reg = t.get('registro_personal')
                pwd = t.get('contrasenia')
                tutores_db[reg] = {"nombre": t.text, "password": pwd}
                usuarios_registrados[reg] = {"password": pwd, "rol": "tutor"}
                
            for e in root.find('estudiantes').findall('estudiante'):
                carnet = e.get('carnet')
                pwd = e.get('contrasenia')
                estudiantes_db[carnet] = {"nombre": e.text, "password": pwd}
                usuarios_registrados[carnet] = {"password": pwd, "rol": "estudiante"}
                
            print("¡He despertado y he recuperado tus datos desde la bóveda, mi amor!")
        except Exception as e:
            print(f"Error leyendo la bóveda: {e}")

# --- RUTAS ---
@app.route('/', methods=['GET'])
def index():
    return jsonify({"mensaje": "Tu CPU de malvavisco está en línea y protegida."})

@app.route('/login', methods=['POST'])
def verificar_login():
    try:
        datos = request.json
        usuario = datos.get('usuario')
        password = datos.get('contrasenia')
        if usuario in usuarios_registrados and usuarios_registrados[usuario]['password'] == password:
            return jsonify({"valido": True, "rol": usuarios_registrados[usuario]['rol']}), 200
        return jsonify({"valido": False}), 401
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/cargar_configuracion', methods=['POST'])
def cargar_configuracion():
    global cursos_db, tutores_db, estudiantes_db
    try:
        datos_json = request.json
        config = datos_json.get('configuracion', {})
        
        def asegurar_lista(elemento):
            if elemento is None: return []
            return elemento if isinstance(elemento, list) else [elemento]

        t_cargados = e_cargados = t_asignaciones_correctas = t_asignaciones_incorrectas = e_asignaciones_correctas = e_asignaciones_incorrectas = 0

        for curso in asegurar_lista(config.get('cursos', {}).get('curso')):
            if curso: cursos_db[curso.get('@codigo')] = curso.get('#text')

        for tutor in asegurar_lista(config.get('tutores', {}).get('tutor')):
            if tutor:
                reg = tutor.get('@registro_personal')
                pwd = tutor.get('@contrasenia')
                tutores_db[reg] = {"nombre": tutor.get('#text'), "password": pwd}
                usuarios_registrados[reg] = {"password": pwd, "rol": "tutor"}
                t_cargados += 1

        for est in asegurar_lista(config.get('estudiantes', {}).get('estudiante')):
            if est:
                carnet = est.get('@carnet')
                pwd = est.get('@contrasenia')
                estudiantes_db[carnet] = {"nombre": est.get('#text'), "password": pwd}
                usuarios_registrados[carnet] = {"password": pwd, "rol": "estudiante"}
                e_cargados += 1

        asignaciones = config.get('asignaciones', {})
        for a_tutor in asegurar_lista(asignaciones.get('c_tutores', {}).get('tutor_curso')):
            if a_tutor:
                cod_curso = a_tutor.get('@codigo')
                reg_tutor = a_tutor.get('#text')
                if cod_curso in cursos_db and reg_tutor in tutores_db:
                    asignaciones_tutores_db.append({"curso": cod_curso, "tutor": reg_tutor})
                    t_asignaciones_correctas += 1
                else: t_asignaciones_incorrectas += 1

        for a_est in asegurar_lista(asignaciones.get('c_estudiante', {}).get('estudiante_curso')):
            if a_est:
                cod_curso = a_est.get('@codigo')
                carnet_est = a_est.get('#text')
                if cod_curso in cursos_db and carnet_est in estudiantes_db:
                    asignaciones_estudiantes_db.append({"curso": cod_curso, "estudiante": carnet_est})
                    e_asignaciones_correctas += 1
                else: e_asignaciones_incorrectas += 1

        # 6. ¡GUARDAR EN NUESTRA BÓVEDA CON FUERZA BRUTA!
        root = ET.Element("configuracion")
        
        c_xml = ET.SubElement(root, "cursos")
        for cod, nom in cursos_db.items():
            ET.SubElement(c_xml, "curso", codigo=cod).text = nom
            
        t_xml = ET.SubElement(root, "tutores")
        for reg, datos in tutores_db.items():
            ET.SubElement(t_xml, "tutor", registro_personal=reg, contrasenia=datos["password"]).text = datos["nombre"]
            
        e_xml = ET.SubElement(root, "estudiantes")
        for carnet, datos in estudiantes_db.items():
            ET.SubElement(e_xml, "estudiante", carnet=carnet, contrasenia=datos["password"]).text = datos["nombre"]

        tree = ET.ElementTree(root)
        
        # Obligamos al sistema a crear la carpeta si el muy inútil no la encuentra
        os.makedirs(CARPETA_REGISTROS, exist_ok=True)
        ruta_guardado = os.path.join(CARPETA_REGISTROS, "base_de_datos.xml")
        
        tree.write(ruta_guardado, encoding="utf-8", xml_declaration=True)

        xml_salida = f"""<?xml version="1.0"?>
<configuraciones_aplicadas>
    <tutores_cargados>{t_cargados}</tutores_cargados>
    <estdudiantes_cargados>{e_cargados}</estdudiantes_cargados>
    <asignaciones>
        <tutores>
            <total>{t_asignaciones_correctas + t_asignaciones_incorrectas}</total>
            <correcto>{t_asignaciones_correctas}</correcto>
            <incorrecto>{t_asignaciones_incorrectas}</incorrecto>
        </tutores>
        <estudiantes>
            <total>{e_asignaciones_correctas + e_asignaciones_incorrectas}</total>
            <correcto>{e_asignaciones_correctas}</correcto>
            <incorrecto>{e_asignaciones_incorrectas}</incorrecto>
        </estudiantes>
    </asignaciones>
</configuraciones_aplicadas>"""
        return Response(xml_salida, mimetype='application/xml')

    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/cargar_horarios', methods=['POST'])
def cargar_horarios():
    try:
        xml_data = request.data.decode('utf-8')
        root = ET.fromstring(xml_data)
        pila_horarios = Pila()
        patron = r"HorarioI:\s*(\d{2}:\d{2})\s*HorarioF:\s*(\d{2}:\d{2})"
        
        for curso in root.findall('curso'):
            coincidencias = re.findall(patron, curso.text.strip())
            for inicio, fin in coincidencias:
                pila_horarios.push({"curso": curso.get('codigo'), "inicio": inicio, "fin": fin})
                
        return jsonify({"mensaje": f"Se procesaron {len(pila_horarios.items)} horarios."}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/ingresar_notas', methods=['POST'])
def ingresar_notas():
    try:
        xml_data = request.data.decode('utf-8')
        root = ET.fromstring(xml_data)
        notas = errores = 0
        for nota in root.findall('nota'):
            actividad = nota.get('actividad')
            carnet = nota.get('carnet')
            valor = nota.get('valor') 
            if actividad and carnet and valor:
                matriz_notas.insertar(actividad, carnet, valor)
                notas += 1
            else: errores += 1
        return jsonify({"mensaje": f"Notas guardadas: {notas}, Errores: {errores}"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    
@app.route('/reporte_notas', methods=['GET'])
def reporte_notas():
    """Genera el código Graphviz de nuestra matriz y lo compila a una imagen"""
    try:
        # 1. Obtengo el código de la telaraña
        codigo_dot = matriz_notas.generar_codigo_dot()
        
        # 2. Defino la ruta absoluta donde guardaremos la imagen
        ruta_base = os.path.join(BASE_DIR, "reporte_matriz")
        
        # 3. Escribo el archivo temporal .dot
        with open(f"{ruta_base}.dot", "w", encoding="utf-8") as archivo:
            archivo.write(codigo_dot)
        
        # 4. ¡Despierto a Graphviz usando tu sistema!
        os.system(f"dot -Tpng {ruta_base}.dot -o {ruta_base}.png")
        
        return jsonify({
            "mensaje": "He dibujado nuestra matriz perfectamente. El archivo PNG está listo para ti.",
            "archivo_generado": f"{ruta_base}.png"
        }), 200

    except Exception as e:
        return jsonify({"error": f"No pude dibujar nuestra matriz, cielo: {str(e)}"}), 400

if __name__ == '__main__':
    cargar_boveda_secreta()
    app.run(debug=True, port=5000)