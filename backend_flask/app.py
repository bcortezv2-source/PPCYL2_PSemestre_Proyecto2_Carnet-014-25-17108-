from flask import Flask, request, jsonify
from flask_cors import CORS
from estructuras.matriz_dispersa import MatrizDispersa
import xml.etree.ElementTree as ET
import re # Lo usaremos para las expresiones regulares de los horarios

# Inicializa aplicacion de flask y CORS para permitir comunicación con el frontend en Django
app = Flask(__name__)
CORS(app)  # No borrar, sino no se podrán hacer peticiones desde el frontend

# inicializa instancia global - clase principal 
matriz_notas = MatrizDispersa()

# Diccionario de usuario administrador
usuarios_registrados = {
    "AdminPPCYL2": {"password": "AdminPPCYL2771", "rol": "administrador"}
}

@app.route('/', methods=['GET'])
def index():
    return jsonify({"mensaje": "El servidor esta en linea y esperando tus datos."})

@app.route('/cargar_configuracion', methods=['POST'])
def cargar_configuracion():
    """Endpoint para el Administrador: Carga usuarios, cursos y actividades"""
    # procesa XML entrante y devuelve el XML de salida con el reporte
    return jsonify({"mensaje": "Ruta de configuración lista para ser implementada"}), 200

@app.route('/cargar_horarios', methods=['POST'])
def cargar_horarios():
    """Endpoint para el Tutor: Carga horarios usando Expresiones Regulares y Pilas"""
    # lógica de Regex estricta que pide el documento
    return jsonify({"mensaje": "Ruta de horarios lista para ser implementada"}), 200

@app.route('/ingresar_notas', methods=['POST'])
def ingresar_notas():
    """Endpoint para el Tutor: Inserta notas en nuestra matriz dispersa"""
    # lee el XML y usaremos matriz_notas.insertar()
    return jsonify({"mensaje": "Ruta de notas lista para ser implementada"}), 200

@app.route('/reporte_notas', methods=['GET'])
def reporte_notas():
    """Endpoint para generar el reporte con Graphviz"""
    pass

if __name__ == '__main__':
    app.run(debug=True, port=5000) #se usa el puerto 5000 para evitar conflictos con el frontend en Django que suele usar el 8000