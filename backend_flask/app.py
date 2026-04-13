from flask import Flask, request, Response, jsonify, send_from_directory
from flask_cors import CORS
import xml.etree.ElementTree as ET
import re
import os
import time
from estructuras.matriz_dispersa import MatrizDispersa
from flask import send_from_directory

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

@app.route('/registros/<path:filename>')
def servir_archivos(filename):
    # Esto permite que el navegador descargue la imagen desde AWS:5000/registros/...
    return send_from_directory('registros', filename)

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
                        cc, rt = tc.get('codigo'), tc.text
                        # Escudo anti-duplicados en carga inicial
                        if not any(a['curso'] == cc and a['tutor'] == rt for a in asignaciones_tutores_db):
                            asignaciones_tutores_db.append({"curso": cc, "tutor": rt})
                
                c_est = asig_node.find('c_estudiante')
                if c_est is not None:
                    for ec in c_est.findall('estudiante_curso'):
                        cc, ce = ec.get('codigo'), ec.text
                        # Escudo anti-duplicados
                        if not any(a['curso'] == cc and a['estudiante'] == ce for a in asignaciones_estudiantes_db):
                            asignaciones_estudiantes_db.append({"curso": cc, "estudiante": ce})
        except Exception as e: print(f"Error leyendo base de datos principal: {e}")

    ruta_notas = os.path.join(CARPETA_REGISTROS, "notas.xml")
    if os.path.exists(ruta_notas):
        try:
            for nota in ET.parse(ruta_notas).getroot().findall('nota'):
                curso_xml = nota.get('curso', 'Sin Asignar')
                actividad = nota.get('actividad')
                carnet = nota.get('carnet')
                valor = nota.get('valor')
                
                if actividad and carnet and valor:
                    cod_curso = curso_xml.strip()
                    curso_buscado = curso_xml.strip().lower()
                    if cod_curso not in cursos_db:
                        for codigo, nombre in cursos_db.items():
                            if nombre and nombre.strip().lower() == curso_buscado:
                                cod_curso = codigo
                                break
                    # La matriz (si actualizaste matriz_dispersa.py) hace el Upsert automático
                    matriz_notas.insertar(cod_curso, actividad, carnet, valor)
                    
        except Exception as e: print(f"Error leyendo base de datos de notas: {e}")
            
    ruta_horarios = os.path.join(CARPETA_REGISTROS, "horarios.xml")
    if os.path.exists(ruta_horarios):
        try:
            for h in ET.parse(ruta_horarios).getroot().findall('horario'):
                cc, tutor, i, f = h.get('curso'), h.get('tutor'), h.get('inicio'), h.get('fin')
                # Escudo anti-duplicados
                if not any(x['curso'] == cc and x['tutor'] == tutor and x['inicio'] == i and x['fin'] == f for x in horarios_db):
                    horarios_db.append({"curso": cc, "tutor": tutor, "inicio": i, "fin": f})
        except Exception as e: print(f"Error leyendo base de datos de horarios: {e}")

@app.route('/', methods=['GET'])
def index(): return jsonify({"mensaje": "API AcadNet en línea y protegida."})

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
    try:
        reporte = {}
        for cod, nom in cursos_db.items():
            reporte[cod] = {"nombre": nom, "estudiantes": []}

        for asig in asignaciones_estudiantes_db:
            cod_curso = asig['curso']
            carnet = asig['estudiante']
            nombre_est = estudiantes_db.get(carnet, {}).get('nombre', 'Desconocido')
            if cod_curso in reporte:
                # Evitar mostrar alumnos duplicados en la vista
                if not any(e['carnet'] == carnet for e in reporte[cod_curso]['estudiantes']):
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
                if cc in cursos_db and rt in tutores_db: 
                    # Upsert Seguro
                    if not any(a['curso'] == cc and a['tutor'] == rt for a in asignaciones_tutores_db):
                        asignaciones_tutores_db.append({"curso": cc, "tutor": rt})
                    t_ac += 1
                else: t_ai += 1
                
        for ae in asegurar_lista(asig.get('c_estudiante', {}).get('estudiante_curso')):
            if ae:
                cc, ce = ae.get('@codigo'), ae.get('#text')
                if cc in cursos_db and ce in estudiantes_db: 
                    # Upsert Seguro
                    if not any(a['curso'] == cc and a['estudiante'] == ce for a in asignaciones_estudiantes_db):
                        asignaciones_estudiantes_db.append({"curso": cc, "estudiante": ce})
                    e_ac += 1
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
            
            if not any(str(a['curso']).strip() == str(cc).strip() and str(a['tutor']).strip() == str(tutor_id).strip() for a in asignaciones_tutores_db):
                errores.append(f"Rechazado: No posee asignación para el curso {cc}.")
                continue
            
            # --- ESCUDO UPSERT HORARIOS ---
            # Si el horario exacto ya existe, lo damos por bueno sin duplicar
            if any(x['curso'] == cc and x['tutor'] == tutor_id and x['inicio'] == i and x['fin'] == f for x in horarios_db):
                procesados += 1
                continue
                
            colision = False
            for he in horarios_db:
                # Verificamos si hay un cruce de horarios para este tutor en cualquier curso
                if he['tutor'] == tutor_id and (i < he['fin'] and f > he['inicio']):
                    colision = True; break
            
            if colision: 
                errores.append(f"Conflicto: Choque de horario detectado de {i} a {f}.")
            else: 
                horarios_db.append({"curso": cc, "tutor": tutor_id, "inicio": i, "fin": f})
                procesados += 1
                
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
            curso_xml = nota.get('curso')
            actividad = nota.get('actividad')
            carnet = nota.get('carnet')
            valor = nota.get('valor') 
            
            if not (curso_xml and actividad and carnet and valor):
                errores.append("Error: Faltan atributos en una etiqueta de nota.")
                continue

            cod_curso = curso_xml.strip()
            curso_buscado = curso_xml.strip().lower()
            
            if cod_curso not in cursos_db:
                for codigo, nombre in cursos_db.items():
                    if nombre and nombre.strip().lower() == curso_buscado:
                        cod_curso = codigo
                        break
            
            if cod_curso not in cursos_db:
                errores.append(f"Rechazado: El curso [{curso_xml}] no se reconoce.")
                continue
                
            if not any(str(a['curso']).strip() == str(cod_curso).strip() and str(a['tutor']).strip() == str(tutor_id).strip() for a in asignaciones_tutores_db):
                errores.append(f"Rechazado: Operación denegada. El tutor {tutor_id} no está asignado al curso {cod_curso}.")
                continue
            
            # --- ESCUDO DE INTEGRIDAD MATEMÁTICA ---
            try:
                nuevo_valor = float(valor.strip())
                if nuevo_valor < 0:
                    errores.append(f"Rechazado: La nota de {actividad} para {carnet} es negativa ({nuevo_valor}).")
                    continue
            except ValueError:
                errores.append(f"Rechazado: El valor '{valor}' para {carnet} no es un número válido.")
                continue

            suma_actual = 0.0
            col = matriz_notas.columnas.buscar(carnet)
            if col and col.acceso:
                nodo_actual = col.acceso
                while nodo_actual:
                    n_curso = str(getattr(nodo_actual, 'curso', '')).strip()
                    n_act = str(getattr(nodo_actual, 'actividad', '')).strip()
                    
                    # Sumamos ignorando la misma actividad (para permitir actualizaciones sin exceder el límite)
                    if n_curso == str(cod_curso).strip() and n_act != str(actividad).strip():
                        try:
                            punteo = float(getattr(nodo_actual, 'nota', getattr(nodo_actual, 'valor', 0)))
                            suma_actual += punteo
                        except ValueError:
                            pass
                    nodo_actual = nodo_actual.abajo

            if suma_actual + nuevo_valor > 100:
                errores.append(f"Rechazado: {carnet} ya tiene {suma_actual} pts en {cod_curso}. Sumar {nuevo_valor} pts de '{actividad}' excede el límite de 100.")
                continue

            matriz_notas.insertar(cod_curso, actividad, carnet, nuevo_valor)
            notas_guardadas += 1
            
        guardar_matriz_en_boveda()
        return jsonify({"mensaje": f"Registros completados de forma segura: {notas_guardadas}", "errores": errores}), 200
        
    except Exception as e: 
        return jsonify({"error": str(e)}), 400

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

@app.route('/reporte_admin_general', methods=['GET'])
def reporte_admin_general():
    try:
        dot = "digraph G {\n  rankdir=TB;\n  node [shape=none, margin=0, fontname=\"Montserrat, Arial\"];\n"

        c_azul = "#0d6efd"; c_blanco = "#ffffff"; c_gris = "#f8f9fa"       
        c_borde = "#ced4da"; c_texto = "#212529"; c_verde = "#27ae60"      
        c_rojo = "#dc3545"; c_texto_sec = "#6c757d" 

        tarjetas_cursos = []

        for cod, nom in cursos_db.items():
            tutores_curso = [tutores_db.get(a['tutor'], {}).get('nombre', a['tutor']) 
                            for a in asignaciones_tutores_db if str(a['curso']).strip() == str(cod).strip()]
            
            estudiantes_list = []
            for asig in asignaciones_estudiantes_db:
                if str(asig['curso']).strip() == str(cod).strip():
                    carnet = str(asig['estudiante']).strip()
                    nombre_e = estudiantes_db.get(carnet, {}).get('nombre', carnet)
                    
                    total_puntos = 0.0
                    actual_fila = matriz_notas.filas.primero
                    while actual_fila:
                        nodo_actual = actual_fila.acceso
                        while nodo_actual:
                            n_curso = str(getattr(nodo_actual, 'curso', '')).strip()
                            n_carnet = str(getattr(nodo_actual, 'carnet', '')).strip()
                            
                            if n_carnet == carnet and (n_curso == str(cod).strip() or n_curso.lower() == str(nom).strip().lower()):
                                try:
                                    punteo = getattr(nodo_actual, 'nota', getattr(nodo_actual, 'valor', 0))
                                    total_puntos += float(str(punteo).strip())
                                except (ValueError, TypeError):
                                    pass
                            nodo_actual = nodo_actual.derecha
                        actual_fila = actual_fila.siguiente
                    
                    estudiantes_list.append({"carnet": carnet, "nombre": nombre_e, "total": total_puntos})

            total_alumnos = len(estudiantes_list)
            aprobados = sum(1 for e in estudiantes_list if e['total'] >= 61)
            reprobados = total_alumnos - aprobados
            suma_notas = sum(e['total'] for e in estudiantes_list)
            promedio = round(suma_notas / total_alumnos, 2) if total_alumnos > 0 else 0.0

            html_inner = f'<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="8" COLOR="{c_borde}">'
            html_inner += f'<TR><TD COLSPAN="2" BGCOLOR="{c_azul}"><FONT COLOR="{c_blanco}"><B>CURSO: {nom} ({cod})</B></FONT></TD></TR>'
            html_inner += f'<TR><TD BGCOLOR="{c_gris}"><B><FONT COLOR="{c_texto}">Catedráticos</FONT></B></TD><TD BGCOLOR="{c_gris}"><B><FONT COLOR="{c_texto}">Estudiantes y Notas</FONT></B></TD></TR>'
            
            t_html = "<TABLE BORDER='0' CELLBORDER='0' CELLSPACING='4'>"
            if tutores_curso:
                for t in tutores_curso: t_html += f"<TR><TD ALIGN='LEFT'>👨‍🏫 <FONT COLOR='{c_texto}'>{t}</FONT></TD></TR>"
            else:
                t_html += f"<TR><TD ALIGN='LEFT'><FONT COLOR='{c_borde}'>Sin asignar</FONT></TD></TR>"
            t_html += "</TABLE>"
            
            e_html = "<TABLE BORDER='0' CELLBORDER='0' CELLSPACING='4'>"
            if estudiantes_list:
                for e in estudiantes_list:
                    color_sem = c_verde if e['total'] >= 61 else c_rojo
                    e_html += f'<TR><TD ALIGN="LEFT">🎓 <FONT COLOR="{c_texto}">{e["nombre"]} ({e["carnet"]})</FONT></TD><TD ALIGN="RIGHT"><FONT COLOR="{color_sem}"><B>{e["total"]} pts</B></FONT></TD></TR>'
            else:
                e_html += f"<TR><TD ALIGN='LEFT'><FONT COLOR='{c_borde}'>Sin estudiantes</FONT></TD></TR>"
            e_html += "</TABLE>"

            html_inner += f'<TR><TD VALIGN="TOP" BGCOLOR="{c_blanco}">{t_html}</TD><TD VALIGN="TOP" BGCOLOR="{c_blanco}">{e_html}</TD></TR>'

            html_totales = f'''
            <TABLE BORDER="0" CELLBORDER="0" CELLSPACING="8">
                <TR>
                    <TD ALIGN="CENTER"><FONT COLOR="{c_azul}"><B>👥 Inscritos: {total_alumnos}</B></FONT></TD>
                    <TD ALIGN="CENTER"><FONT COLOR="{c_verde}"><B>✅ Aprob: {aprobados}</B></FONT></TD>
                    <TD ALIGN="CENTER"><FONT COLOR="{c_rojo}"><B>❌ Reprob: {reprobados}</B></FONT></TD>
                    <TD ALIGN="CENTER"><FONT COLOR="{c_texto_sec}"><B>📊 Promedio: {promedio}</B></FONT></TD>
                </TR>
            </TABLE>
            '''
            html_inner += f'<TR><TD COLSPAN="2" BGCOLOR="{c_gris}">{html_totales}</TD></TR>'
            html_inner += '</TABLE>'
            
            tarjetas_cursos.append(html_inner)

        if not tarjetas_cursos:
            dot += '  "vacio" [label="No hay cursos en el sistema", shape=box];\n}'
            return generar_y_enviar_png(dot, "admin_general")

        html_master = '<<TABLE BORDER="0" CELLSPACING="20" CELLPADDING="0">'
        
        for i in range(0, len(tarjetas_cursos), 3):
            html_master += '<TR>'
            fila = tarjetas_cursos[i:i+3]
            for tarjeta in fila: html_master += f'<TD VALIGN="TOP">{tarjeta}</TD>'
            for _ in range(3 - len(fila)): html_master += '<TD></TD>'
            html_master += '</TR>'
            
        html_master += '</TABLE>>'
        dot += f'  "mosaico" [label={html_master}];\n'
        dot += "}"
        
        return generar_y_enviar_png(dot, "admin_general")
    except Exception as e:
        print(f"Error fatal en Graphviz (Admin): {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/reporte_tutor_materia/<tutor_id>', methods=['GET'])
def reporte_tutor_materia(tutor_id):
    try:
        dot = "digraph G {\n  rankdir=TB;\n  node [shape=none, margin=0, fontname=\"Montserrat, Arial\"];\n"

        c_verde = "#27ae60"; c_blanco = "#ffffff"; c_gris_claro = "#f8f9fa" 
        c_borde = "#adb5bd"; c_texto = "#212529"; c_rojo = "#dc3545"

        cursos_propios = [a['curso'] for a in asignaciones_tutores_db if str(a['tutor']).strip() == str(tutor_id).strip()]
        hay_datos = False
        
        for cp in cursos_propios:
            nom_c = cursos_db.get(cp, cp)
            estudiantes_curso = {}
            actividades_curso = set()
            notas_extraidas = {}

            for asig in asignaciones_estudiantes_db:
                if str(asig['curso']).strip() == str(cp).strip():
                    carnet = str(asig['estudiante']).strip()
                    nombre = estudiantes_db.get(carnet, {}).get('nombre', carnet)
                    estudiantes_curso[carnet] = nombre

            for carnet in estudiantes_curso.keys():
                col = matriz_notas.columnas.buscar(carnet)
                if col and col.acceso:
                    nodo = col.acceso
                    while nodo:
                        n_curso = str(getattr(nodo, 'curso', '')).strip()
                        if n_curso == str(cp).strip() or n_curso.lower() == str(nom_c).strip().lower():
                            try:
                                valor = float(getattr(nodo, 'nota', getattr(nodo, 'valor', 0)))
                                if 0 <= valor <= 100:
                                    act = str(getattr(nodo, 'actividad', 'Sin Nombre')).strip()
                                    actividades_curso.add(act)
                                    notas_extraidas[(carnet, act)] = valor
                            except ValueError:
                                pass
                        nodo = nodo.abajo

            if estudiantes_curso:
                hay_datos = True
                lista_carnets = sorted(list(estudiantes_curso.keys()))
                lista_acts = sorted(list(actividades_curso))
                
                totales_est = {c: 0.0 for c in lista_carnets}
                for (c, a), v in notas_extraidas.items(): totales_est[c] += v

                total_alumnos = len(lista_carnets)
                aprobados = sum(1 for c in lista_carnets if totales_est[c] >= 61)
                reprobados = total_alumnos - aprobados
                suma_clase = sum(totales_est.values())
                promedio = round(suma_clase / total_alumnos, 2) if total_alumnos > 0 else 0.0

                html = f'<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="10" COLOR="{c_borde}">'
                columnas_totales = len(lista_carnets) + 1
                
                html += f'<TR><TD COLSPAN="{columnas_totales}" BGCOLOR="{c_verde}"><FONT COLOR="{c_blanco}" POINT-SIZE="14"><B>RESUMEN DE NOTAS: {nom_c} ({cp})</B></FONT></TD></TR>'
                html += f'<TR><TD BGCOLOR="{c_gris_claro}"><B>Actividades \ Estudiantes</B></TD>'
                for carnet in lista_carnets:
                    nombre = estudiantes_curso[carnet]
                    html += f'<TD BGCOLOR="{c_gris_claro}" ALIGN="CENTER"><B><FONT COLOR="{c_texto}">{nombre}<BR/>({carnet})</FONT></B></TD>'
                html += '</TR>'

                for act in lista_acts:
                    html += f'<TR><TD BGCOLOR="{c_blanco}" ALIGN="LEFT"><B><FONT COLOR="{c_verde}">{act}</FONT></B></TD>'
                    for carnet in lista_carnets:
                        nota = notas_extraidas.get((carnet, act), "-")
                        if nota != "-": html += f'<TD BGCOLOR="{c_blanco}" ALIGN="CENTER"><B>{nota}</B></TD>'
                        else: html += f'<TD BGCOLOR="{c_blanco}" ALIGN="CENTER"><FONT COLOR="{c_borde}">-</FONT></TD>'
                    html += '</TR>'

                html += f'<TR><TD BGCOLOR="{c_gris_claro}" ALIGN="RIGHT"><B>NOTA FINAL:</B></TD>'
                for carnet in lista_carnets:
                    tot = totales_est[carnet]
                    color_tot = c_verde if tot >= 61 else c_rojo
                    html += f'<TD BGCOLOR="{c_gris_claro}" ALIGN="CENTER"><B><FONT COLOR="{color_tot}">{tot} pts</FONT></B></TD>'
                html += '</TR>'

                html_totales = f'''
                <TABLE BORDER="0" CELLBORDER="0" CELLSPACING="8">
                    <TR>
                        <TD ALIGN="CENTER"><FONT COLOR="{c_texto}"><B>👥 Inscritos: {total_alumnos}</B></FONT></TD>
                        <TD ALIGN="CENTER"><FONT COLOR="{c_verde}"><B>✅ Aprob: {aprobados}</B></FONT></TD>
                        <TD ALIGN="CENTER"><FONT COLOR="{c_rojo}"><B>❌ Reprob: {reprobados}</B></FONT></TD>
                        <TD ALIGN="CENTER"><FONT COLOR="{c_texto}"><B>📊 Promedio: {promedio}</B></FONT></TD>
                    </TR>
                </TABLE>
                '''
                html += f'<TR><TD COLSPAN="{columnas_totales}" BGCOLOR="{c_blanco}">{html_totales}</TD></TR>'
                html += '</TABLE>>'
                
                dot += f'  "curso_{cp}" [label={html}];\n'

        if not hay_datos: dot += f'  "vacio" [label="No hay estudiantes asignados a tus cursos.", fontcolor="{c_verde}", shape=note];\n'

        dot += "}"
        return generar_y_enviar_png(dot, f"tutor_{tutor_id}")
        
    except Exception as e:
        print(f"Error fatal en Graphviz (Tutor): {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/datos_graficas_tutor/<tutor_id>', methods=['GET'])
def datos_graficas_tutor(tutor_id):
    try:
        cursos_propios = [a['curso'] for a in asignaciones_tutores_db if str(a['tutor']).strip() == str(tutor_id).strip()]
        datos_graficas = {}

        for cp in cursos_propios:
            nom_c = cursos_db.get(cp, cp)
            notas_por_actividad = {}
            
            estudiantes_curso = [str(a['estudiante']).strip() for a in asignaciones_estudiantes_db if str(a['curso']).strip() == str(cp).strip()]
            
            for carnet in estudiantes_curso:
                nombre_est = estudiantes_db.get(carnet, {}).get('nombre', carnet)
                col = matriz_notas.columnas.buscar(carnet)
                if col and col.acceso:
                    nodo = col.acceso
                    while nodo:
                        n_curso = str(getattr(nodo, 'curso', '')).strip()
                        if n_curso == str(cp).strip() or n_curso.lower() == str(nom_c).strip().lower():
                            try:
                                valor = float(getattr(nodo, 'nota', getattr(nodo, 'valor', 0)))
                                act = str(getattr(nodo, 'actividad', 'Sin Nombre')).strip()
                                
                                if act not in notas_por_actividad:
                                    notas_por_actividad[act] = []
                                notas_por_actividad[act].append({"carnet": carnet, "nombre": nombre_est, "nota": valor})
                            except ValueError:
                                pass
                        nodo = nodo.abajo
            
            promedios = {}
            tops = {}
            
            for act, lista_notas in notas_por_actividad.items():
                suma = sum(n['nota'] for n in lista_notas)
                promedios[act] = round(suma / len(lista_notas), 2) if lista_notas else 0
                
                lista_ordenada = sorted(lista_notas, key=lambda x: x['nota'], reverse=True)
                tops[act] = lista_ordenada

            datos_graficas[cp] = {
                "nombre": nom_c,
                "actividades": list(notas_por_actividad.keys()),
                "promedios": promedios,
                "tops": tops
            }

        return jsonify(datos_graficas), 200
    except Exception as e:
        print(f"Error en datos_graficas_tutor: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/reporte_estudiante_notas/<carnet>', methods=['GET'])
def reporte_estudiante_notas(carnet):
    try:
        dot = "digraph G {\n  rankdir=TB;\n  node [shape=none, margin=0, fontname=\"Montserrat, Arial\"];\n"
        
        c_verde = "#27ae60"; c_blanco = "#ffffff"; c_gris_claro = "#f8f9fa" 
        c_borde = "#adb5bd"; c_texto = "#212529"; c_rojo = "#dc3545"

        materias_totales = {}
        col = matriz_notas.columnas.buscar(carnet)
        nombre_estudiante = estudiantes_db.get(carnet, {}).get('nombre', carnet)
        
        if col and col.acceso:
            nodo = col.acceso
            while nodo:
                cod_curso = str(getattr(nodo, 'curso', 'Desconocido')).strip()
                actividad = str(getattr(nodo, 'actividad', 'Sin Nombre')).strip()
                
                try:
                    valor = float(getattr(nodo, 'nota', getattr(nodo, 'valor', 0)))
                    if 0 <= valor <= 100:
                        if cod_curso not in materias_totales:
                            materias_totales[cod_curso] = {"puntos": 0.0, "actividades": []}
                        
                        materias_totales[cod_curso]["puntos"] += valor
                        materias_totales[cod_curso]["actividades"].append({"nombre": actividad, "valor": valor})
                except ValueError:
                    pass
                nodo = nodo.abajo

        if not materias_totales:
            dot += f'  "vacio" [label="Sin notas registradas para {nombre_estudiante}", fontcolor="{c_texto}", shape=note];\n'
        else:
            html = f'<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="12" COLOR="{c_borde}">'
            html += f'<TR><TD COLSPAN="3" BGCOLOR="{c_verde}"><FONT COLOR="{c_blanco}" POINT-SIZE="14"><B>BOLETA DE CALIFICACIONES: {nombre_estudiante} ({carnet})</B></FONT></TD></TR>'
            html += f'<TR><TD BGCOLOR="{c_gris_claro}"><B>Materia</B></TD><TD BGCOLOR="{c_gris_claro}"><B>Desglose de Actividades</B></TD><TD BGCOLOR="{c_gris_claro}"><B>Nota Final</B></TD></TR>'

            for cod_curso, datos in materias_totales.items():
                total = datos["puntos"]
                nombre_curso = cursos_db.get(cod_curso, cod_curso)
                color_total = c_verde if total >= 61 else c_rojo
                
                desglose = ""
                for act in datos["actividades"]:
                    desglose += f'• {act["nombre"]}: <B>{act["valor"]} pts</B><BR ALIGN="LEFT"/>'
                
                if not desglose: desglose = "Sin actividades detalladas"

                html += f'<TR>'
                html += f'<TD BGCOLOR="{c_blanco}" ALIGN="LEFT" VALIGN="MIDDLE"><B><FONT COLOR="{c_verde}">{nombre_curso}</FONT></B><BR ALIGN="LEFT"/><FONT POINT-SIZE="10" COLOR="{c_borde}">Cód: {cod_curso}</FONT></TD>'
                html += f'<TD BGCOLOR="{c_blanco}" ALIGN="LEFT" VALIGN="MIDDLE"><FONT COLOR="{c_texto}">{desglose}</FONT></TD>'
                html += f'<TD BGCOLOR="{c_blanco}" ALIGN="CENTER" VALIGN="MIDDLE"><FONT COLOR="{color_total}" POINT-SIZE="16"><B>{total} pts</B></FONT></TD>'
                html += f'</TR>'

            html += '</TABLE>>'
            dot += f'  "boleta" [label={html}];\n'

        dot += "}"
        return generar_y_enviar_png(dot, f"est_{carnet}")
        
    except Exception as e:
        print(f"Error fatal en Graphviz (Estudiante): {e}")
        return jsonify({"error": str(e)}), 500

def generar_y_enviar_png(dot_code, nombre):
    ruta = os.path.join(CARPETA_REGISTROS, nombre)
    with open(f"{ruta}.dot", "w", encoding="utf-8") as f: f.write(dot_code)
    os.system(f"dot -Tpng {ruta}.dot -o {ruta}.png")
    sello_tiempo = int(time.time())
    return jsonify({"url": f"http://127.0.0.1:5000/get_reporte/{nombre}.png?v={sello_tiempo}"})

@app.route('/get_reporte/<nombre_archivo>')
def get_reporte(nombre_archivo):
    return send_from_directory(CARPETA_REGISTROS, nombre_archivo)

if __name__ == '__main__':
    cargar_boveda_secreta()
    app.run(debug=True, port=5000)