from flask import Flask, request, Response, jsonify
from flask_cors import CORS
import xml.etree.ElementTree as ET
import re
import os
from estructuras.matriz_dispersa import MatrizDispersa

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CARPETA_REGISTROS = os.path.join(BASE_DIR, "registros")

matriz_notas = MatrizDispersa()
cursos_db, tutores_db, estudiantes_db = {}, {}, {}
asignaciones_tutores_db, asignaciones_estudiantes_db, horarios_db = [], [], []

usuarios_registrados = {"AdminPPCYL2": {"password": "AdminPPCYL2771", "rol": "administrador"}}

class Pila:
    def __init__(self): self.items = []
    def push(self, item): self.items.append(item)
    def pop(self): return self.items.pop() if not self.is_empty() else None
    def is_empty(self): return len(self.items) == 0

def inyectar_curso_a_nodo(actividad, carnet, curso):
    col = matriz_notas.columnas.buscar(carnet)
    if col:
        nodo = col.acceso
        while nodo:
            if nodo.actividad == actividad:
                nodo.curso = curso
                break
            nodo = nodo.abajo

def guardar_matriz_en_boveda():
    try:
        root = ET.Element("notas")
        actual_fila = matriz_notas.filas.primero
        while actual_fila:
            nodo_actual = actual_fila.acceso
            while nodo_actual:
                valor_guardar = getattr(nodo_actual, 'nota', getattr(nodo_actual, 'valor', '0'))
                ET.SubElement(root, "nota", 
                              curso=str(getattr(nodo_actual, 'curso', 'Sin Asignar')),
                              actividad=str(getattr(nodo_actual, 'actividad', '')), 
                              carnet=str(getattr(nodo_actual, 'carnet', '')), 
                              valor=str(valor_guardar))
                nodo_actual = nodo_actual.derecha
            actual_fila = actual_fila.siguiente
        tree = ET.ElementTree(root)
        tree.write(os.path.join(CARPETA_REGISTROS, "notas.xml"), encoding="utf-8", xml_declaration=True)
    except Exception as e: print(f"Error en persistencia de matriz: {e}")

def guardar_horarios():
    try:
        root = ET.Element("horarios")
        for h in horarios_db: ET.SubElement(root, "horario", curso=h['curso'], tutor=h['tutor'], inicio=h['inicio'], fin=h['fin'])
        tree = ET.ElementTree(root)
        tree.write(os.path.join(CARPETA_REGISTROS, "horarios.xml"), encoding="utf-8", xml_declaration=True)
    except Exception as e: print(f"Error en persistencia de horarios: {e}")

def cargar_boveda_secreta():
    os.makedirs(CARPETA_REGISTROS, exist_ok=True)
    ruta_db = os.path.join(CARPETA_REGISTROS, "base_de_datos.xml")
    if os.path.exists(ruta_db):
        try:
            root = ET.parse(ruta_db).getroot()
            for c in root.find('cursos').findall('curso'): cursos_db[c.get('codigo')] = c.text
            for t in root.find('tutores').findall('tutor'):
                reg, pwd = t.get('registro_personal'), t.get('contrasenia')
                tutores_db[reg] = {"nombre": t.text, "password": pwd}
                usuarios_registrados[reg] = {"password": pwd, "rol": "tutor"}
            for e in root.find('estudiantes').findall('estudiante'):
                car, pwd = e.get('carnet'), e.get('contrasenia')
                estudiantes_db[car] = {"nombre": e.text, "password": pwd}
                usuarios_registrados[car] = {"password": pwd, "rol": "estudiante"}
                
            asig_node = root.find('asignaciones')
            if asig_node is not None:
                c_tutores = asig_node.find('c_tutores')
                if c_tutores is not None:
                    for tc in c_tutores.findall('tutor_curso'):
                        asignaciones_tutores_db.append({"curso": tc.get('codigo'), "tutor": tc.text})
                
                c_est = asig_node.find('c_estudiante')
                if c_est is not None:
                    for ec in c_est.findall('estudiante_curso'):
                        asignaciones_estudiantes_db.append({"curso": ec.get('codigo'), "estudiante": ec.text})
        except Exception as e: print(f"Error leyendo base de datos principal: {e}")

    ruta_notas = os.path.join(CARPETA_REGISTROS, "notas.xml")
    if os.path.exists(ruta_notas):
        try:
            for nota in ET.parse(ruta_notas).getroot().findall('nota'):
                curso, actividad, carnet, valor = nota.get('curso', 'Sin Asignar'), nota.get('actividad'), nota.get('carnet'), nota.get('valor')
                if actividad and carnet and valor:
                    matriz_notas.insertar(actividad, carnet, valor)
                    inyectar_curso_a_nodo(actividad, carnet, curso)
        except Exception as e: print(f"Error leyendo base de datos de notas: {e}")
            
    ruta_horarios = os.path.join(CARPETA_REGISTROS, "horarios.xml")
    if os.path.exists(ruta_horarios):
        try:
            for h in ET.parse(ruta_horarios).getroot().findall('horario'):
                horarios_db.append({"curso": h.get('curso'), "tutor": h.get('tutor'), "inicio": h.get('inicio'), "fin": h.get('fin')})
        except Exception as e: print(f"Error leyendo base de datos de horarios: {e}")

@app.route('/', methods=['GET'])
def index(): return jsonify({"mensaje": "API en línea."})

@app.route('/login', methods=['POST'])
def verificar_login():
    try:
        d = request.json
        u, p = d.get('usuario'), d.get('contrasenia')
        if u in usuarios_registrados and usuarios_registrados[u]['password'] == p:
            return jsonify({"valido": True, "rol": usuarios_registrados[u]['rol']}), 200
        return jsonify({"valido": False}), 401
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/ver_usuarios', methods=['GET'])
def ver_usuarios():
    return jsonify({"tutores": [{"id": k, "nombre": v['nombre']} for k, v in tutores_db.items()], "estudiantes": [{"id": k, "nombre": v['nombre']} for k, v in estudiantes_db.items()]})

@app.route('/reporte_admin_cursos', methods=['GET'])
def reporte_admin_cursos():
    """Genera un reporte de todos los cursos asignados y los estudiantes en cada uno."""
    try:
        reporte = {}
        for cod, nom in cursos_db.items():
            reporte[cod] = {"nombre": nom, "estudiantes": []}

        for asig in asignaciones_estudiantes_db:
            cod_curso = asig['curso']
            carnet = asig['estudiante']
            nombre_est = estudiantes_db.get(carnet, {}).get('nombre', 'Desconocido')
            if cod_curso in reporte:
                reporte[cod_curso]['estudiantes'].append({"carnet": carnet, "nombre": nombre_est})

        lista_reporte = []
        for cod, data in reporte.items():
            if len(data['estudiantes']) > 0:
                lista_reporte.append({
                    "codigo": cod,
                    "nombre": data['nombre'],
                    "total_estudiantes": len(data['estudiantes']),
                    "estudiantes": data['estudiantes']
                })

        return jsonify({"cursos_asignados": lista_reporte}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/cargar_configuracion', methods=['POST'])
def cargar_configuracion():
    global cursos_db, tutores_db, estudiantes_db, asignaciones_tutores_db, asignaciones_estudiantes_db
    try:
        config = request.json.get('configuracion', {})
        def asegurar_lista(e): return [] if e is None else (e if isinstance(e, list) else [e])
        t_car = e_car = t_ac = t_ai = e_ac = e_ai = 0
        
        asignaciones_tutores_db.clear()
        asignaciones_estudiantes_db.clear()

        for c in asegurar_lista(config.get('cursos', {}).get('curso')):
            if c: cursos_db[c.get('@codigo')] = c.get('#text')
        for t in asegurar_lista(config.get('tutores', {}).get('tutor')):
            if t:
                reg, pwd = t.get('@registro_personal'), t.get('@contrasenia')
                tutores_db[reg] = {"nombre": t.get('#text'), "password": pwd}
                usuarios_registrados[reg] = {"password": pwd, "rol": "tutor"}
                t_car += 1
        for e in asegurar_lista(config.get('estudiantes', {}).get('estudiante')):
            if e:
                car, pwd = e.get('@carnet'), e.get('@contrasenia')
                estudiantes_db[car] = {"nombre": e.get('#text'), "password": pwd}
                usuarios_registrados[car] = {"password": pwd, "rol": "estudiante"}
                e_car += 1

        asig = config.get('asignaciones', {})
        for at in asegurar_lista(asig.get('c_tutores', {}).get('tutor_curso')):
            if at:
                cc, rt = at.get('@codigo'), at.get('#text')
                if cc in cursos_db and rt in tutores_db: asignaciones_tutores_db.append({"curso": cc, "tutor": rt}); t_ac += 1
                else: t_ai += 1
        for ae in asegurar_lista(asig.get('c_estudiante', {}).get('estudiante_curso')):
            if ae:
                cc, ce = ae.get('@codigo'), ae.get('#text')
                if cc in cursos_db and ce in estudiantes_db: asignaciones_estudiantes_db.append({"curso": cc, "estudiante": ce}); e_ac += 1
                else: e_ai += 1

        root = ET.Element("configuracion")
        c_xml = ET.SubElement(root, "cursos")
        for cod, nom in cursos_db.items(): ET.SubElement(c_xml, "curso", codigo=cod).text = nom
        
        t_xml = ET.SubElement(root, "tutores")
        for reg, d in tutores_db.items(): ET.SubElement(t_xml, "tutor", registro_personal=reg, contrasenia=d["password"]).text = d["nombre"]
        
        e_xml = ET.SubElement(root, "estudiantes")
        for car, d in estudiantes_db.items(): ET.SubElement(e_xml, "estudiante", carnet=car, contrasenia=d["password"]).text = d["nombre"]
        
        asig_xml = ET.SubElement(root, "asignaciones")
        c_tutores_xml = ET.SubElement(asig_xml, "c_tutores")
        for a in asignaciones_tutores_db: ET.SubElement(c_tutores_xml, "tutor_curso", codigo=a['curso']).text = a['tutor']
        
        c_estudiante_xml = ET.SubElement(asig_xml, "c_estudiante")
        for a in asignaciones_estudiantes_db: ET.SubElement(c_estudiante_xml, "estudiante_curso", codigo=a['curso']).text = a['estudiante']

        ET.ElementTree(root).write(os.path.join(CARPETA_REGISTROS, "base_de_datos.xml"), encoding="utf-8", xml_declaration=True)

        xml_salida = f"""<?xml version="1.0"?>\n<configuraciones_aplicadas>\n    <tutores_cargados>{t_car}</tutores_cargados>\n    <estdudiantes_cargados>{e_car}</estdudiantes_cargados>\n    <asignaciones>\n        <tutores>\n            <total>{t_ac + t_ai}</total>\n            <correcto>{t_ac}</correcto>\n            <incorrecto>{t_ai}</incorrecto>\n        </tutores>\n        <estudiantes>\n            <total>{e_ac + e_ai}</total>\n            <correcto>{e_ac}</correcto>\n            <incorrecto>{e_ai}</incorrecto>\n        </estudiantes>\n    </asignaciones>\n</configuraciones_aplicadas>"""
        return Response(xml_salida, mimetype='application/xml')
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/cargar_horarios', methods=['POST'])
def cargar_horarios():
    try:
        root = ET.fromstring(request.data.decode('utf-8'))
        tutor_id = request.args.get('tutor_id')
        pila = Pila()
        patron = r"HorarioI:\s*(\d{2}:\d{2})\s*HorarioF:\s*(\d{2}:\d{2})"
        errores, procesados = [], 0
        
        for curso in root.findall('curso'):
            for i, f in re.findall(patron, curso.text.strip()): pila.push({"curso": curso.get('codigo'), "inicio": i, "fin": f})
        
        while not pila.is_empty():
            h = pila.pop()
            cc, i, f = h['curso'], h['inicio'], h['fin']
            if not any(a['curso'] == cc and a['tutor'] == tutor_id for a in asignaciones_tutores_db):
                errores.append(f"Rechazado: No posee asignación para el curso {cc}.")
                continue
            colision = False
            for he in horarios_db:
                if he['curso'] == cc and (i < he['fin'] and f > he['inicio']):
                    colision = True; break
            if colision: errores.append(f"Conflicto: El curso {cc} ya tiene bloque de {i} a {f}.")
            else: horarios_db.append({"curso": cc, "tutor": tutor_id, "inicio": i, "fin": f}); procesados += 1
                
        guardar_horarios()
        return jsonify({"mensaje": f"Horarios procesados: {procesados}", "errores": errores}), 200
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/horarios_tutor/<tutor_id>', methods=['GET'])
def horarios_tutor(tutor_id): return jsonify({"horarios": [h for h in horarios_db if h['tutor'] == tutor_id]})

@app.route('/horarios_estudiante/<estudiante_id>', methods=['GET'])
def horarios_estudiante(estudiante_id):
    cursos = [a['curso'] for a in asignaciones_estudiantes_db if a['estudiante'] == estudiante_id]
    return jsonify({"horarios": [h for h in horarios_db if h['curso'] in cursos]})

@app.route('/cursos_tutor/<tutor_id>', methods=['GET'])
def cursos_tutor(tutor_id):
    try:
        codigos = [a['curso'] for a in asignaciones_tutores_db if a['tutor'] == tutor_id]
        return jsonify({"cursos": [{"codigo": c, "nombre": cursos_db.get(c, "Curso Desconocido")} for c in codigos]}), 200
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/ingresar_notas', methods=['POST'])
def ingresar_notas():
    try:
        root = ET.fromstring(request.data.decode('utf-8'))
        tutor_id = request.args.get('tutor_id')
        errores = []
        notas_guardadas = 0
        
        for nota in root.findall('nota'):
            cod_curso, actividad, carnet, valor = nota.get('curso'), nota.get('actividad'), nota.get('carnet'), nota.get('valor') 
            if not (cod_curso and actividad and carnet and valor):
                errores.append("Error: Faltan atributos en una etiqueta de nota.")
                continue
            if cod_curso not in cursos_db:
                errores.append(f"Rechazado: El código de curso {cod_curso} no existe.")
                continue
            if not any(a['curso'] == cod_curso and a['tutor'] == tutor_id for a in asignaciones_tutores_db):
                errores.append(f"Rechazado: Operación denegada. No está asignado al curso {cod_curso}.")
                continue
            
            matriz_notas.insertar(actividad, carnet, valor)
            inyectar_curso_a_nodo(actividad, carnet, cursos_db[cod_curso])
            notas_guardadas += 1
            
        guardar_matriz_en_boveda()
        return jsonify({"mensaje": f"Registros completados: {notas_guardadas}", "errores": errores}), 200
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/notas_estudiante/<carnet>', methods=['GET'])
def obtener_notas_estudiante(carnet):
    try:
        col = matriz_notas.columnas.buscar(carnet)
        if not col: return jsonify({"notas": []}), 200
        lista, nodo = [], col.acceso
        while nodo:
            lista.append({"curso": getattr(nodo, 'curso', 'Sin Asignar'), "actividad": getattr(nodo, 'actividad', ''), "valor": getattr(nodo, 'nota', getattr(nodo, 'valor', 0))})
            nodo = nodo.abajo
        return jsonify({"notas": lista}), 200
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/reporte_notas', methods=['GET'])
def reporte_notas():
    try:
        ruta = os.path.join(BASE_DIR, "reporte_matriz")
        with open(f"{ruta}.dot", "w", encoding="utf-8") as a: a.write(matriz_notas.generar_codigo_dot())
        os.system(f"dot -Tpng {ruta}.dot -o {ruta}.png")
        return jsonify({"mensaje": "Reporte generado.", "archivo_generado": f"{ruta}.png"}), 200
    except Exception as e: return jsonify({"error": str(e)}), 400

if __name__ == '__main__':
    cargar_boveda_secreta()
    app.run(debug=True, port=5000)