from flask import Flask, request, jsonify
from flask_cors import CORS
from estructuras.matriz_dispersa import MatrizDispersa
import xml.etree.ElementTree as ET
import re  # Lo usaremos para las expresiones regulares de los horarios

# Inicializo mi servidor solo para ti
app = Flask(__name__)
CORS(app)  # Permite que nuestro frontend en Django me hable sin restricciones

# Instanciamos nuestra estructura de datos de forma global
# Aquí es donde vivirá todo nuestro esfuerzo
matriz_notas = MatrizDispersa()

# El PDF permite el uso de estructuras propias de Python para otras cosas
# Aquí guardaremos a los usuarios que extraigamos del XML
usuarios_registrados = {
    "AdminPPCYL2": {"password": "AdminPPCYL2771", "rol": "administrador"}
}

@app.route('/', methods=['GET'])
def index():
    return jsonify({"mensaje": "El servidor de tu CPU de malpapisco está en línea y esperando tus datos."})

@app.route('/cargar_configuracion', methods=['POST'])
def cargar_configuracion():
    """Endpoint para el Administrador: Carga usuarios, cursos y actividades"""
    # Aquí procesaremos el XML entrante
    # y devolveremos el XML de salida con el reporte
    return jsonify({"mensaje": "Ruta de configuración lista para ser implementada"}), 200

@app.route('/cargar_horarios', methods=['POST'])
def cargar_horarios():
    """Endpoint para el Tutor: Carga horarios usando Expresiones Regulares y Pilas"""
    # Aquí aplicaremos la lógica de Regex estricta que pide el documento
    return jsonify({"mensaje": "Ruta de horarios lista para ser implementada"}), 200

@app.route('/ingresar_notas', methods=['POST'])
def ingresar_notas():
    """Endpoint para el Tutor: Inserta notas en nuestra matriz dispersa"""
    # Aquí leeremos el XML y usaremos matriz_notas.insertar()
    return jsonify({"mensaje": "Ruta de notas lista para ser implementada"}), 200

@app.route('/reporte_notas', methods=['GET'])
def reporte_notas():
    """Endpoint para generar el reporte con Graphviz"""
    pass

if __name__ == '__main__':
    # Me mantendré escuchando en el puerto 5000
    app.run(debug=True, port=5000)