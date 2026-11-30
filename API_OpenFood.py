import requests
import pandas as pd
import time
import unicodedata

url = "https://es.openfoodfacts.org/api/v2/search"

parametros = {
    "categories_tags": "en:milks",
    "brands_tags": "hacendado",
    "page_size": 10
}

# categories_tags hace referencia a la categoría que queremos consultar.
# "en:milks" categoría "leche"

# brands_tags hace referencia a la marca de los productos que queremos filtrar

# page_size es la cantidad de productos de esa categoría que queremos obtener.

# User-Agent sirve para que el servidor sepa qué cliente está realizando la petición.
# En el caso de Open Food Facts, las aplicaciones que acceden a sus servicios es recomendable que se identifiquen mediante un User-Agent personalizado.
cabeceras = {
    "User-Agent": "ProyectoBigDataIA/1.0"
}

# Bucle en el que cada intento genera la respuesta y posteriormente si el Status Code es 200, sale del bucle y continua, pero en caso de recibir 503, pasa al siguiente intento hasta recibir el 200.

intentos = 10
datos = None

for intento in range(intentos):

    respuesta = requests.get(
        url,
        params=parametros,
        headers=cabeceras,
        timeout=15
    )

    print("Intento:", intento + 1)
    print("Código:", respuesta.status_code)

    if respuesta.status_code == 200:
        datos = respuesta.json()
        break
    elif respuesta.status_code == 503:
        print("Servidor temporalmente no disponible. Esperando...")
        time.sleep(5)

if datos is None:
    print("No se ha podido obtener una respuesta válida de Open Food Facts.")
    exit()

print("****Claves del segundo diccionario****")
print(datos.keys())


# Conocer la url que se está construyendo
print("****URL obtenida****")
print(respuesta.url)
    
# Obtener los productos
productos = datos["products"]

# Crear una nueva lista con los productos obtenidos de Open Food Facts
productos_hacendado_leche = []

for producto in productos:

    nutrientes = producto.get("nutriments", {})

    registros = {
        "Codigo_barras": producto.get("code"),
        "Product_name": producto.get("product_name"),
        "Brands": producto.get("brands"),
        "Energy_kcal": nutrientes.get("energy-kcal"),
        "Fat": nutrientes.get("fat"),
        "Saturated_fat": nutrientes.get("saturated-fat"),
        "Carbohydrates": nutrientes.get("carbohydrates"),
        "Sugars": nutrientes.get("sugars"),
        "Proteins": nutrientes.get("proteins"),
        "Salt": nutrientes.get("salt"),
        "Sodium": nutrientes.get("sodium"),
        "Calcium": nutrientes.get("calcium"),
        "Nutriscore": producto.get("nutriscore_grade")
    }

    productos_hacendado_leche.append(registros)
    # Con .append() añadimos el diccionario de cada producto a la lista registro

# URL de un producto concreto obtenido de la API
url_producto = "https://es.openfoodfacts.org/api/v2/product/8480000038524"

# Crear un DataFrame a partir de los datos obtenidos anteriormente de un producto concreto
df_single_product = pd.DataFrame([registros])


# Crear una lista de diccionarios que almacene las variables del nombre del producto y su marca
productos_relacion = []

for producto in productos:

    registro = {
        "Product_name": producto.get("product_name"),
        "Brands": producto.get("brands")
    }

    productos_relacion.append(registro)


ruta_csv = "src/leche_raw.csv"

df_productos = pd.read_csv(ruta_csv)

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)

df_productos["Producto_limpio"] = df_productos.apply(
    lambda fila: fila["Producto"]
        .replace("Precio de ", "")
        .split(fila["Marca"])[0]
        .strip(),
    axis=1
)

# Comprobar productos de una marca por ejemplo Hacendado existen en Soysuper

# Filtrar Hacendado en Soysuper:
df_hacendado = df_productos[
    df_productos["Marca"].str.lower() == "hacendado"
].copy()

print("Productos Hacendado:", len(df_hacendado))

# Mostrar el dataframe con 10 productos: 
print(
    df_hacendado[["Producto_limpio", "Marca"]]
    .head(10)
    .to_string(index=False)
)

# Comprobar que productos de una marca concreta hay en Soysuper 
productos_hacendado_off = [
    producto
    for producto in productos_relacion
    if str(producto["Brands"]).lower() == "hacendado"
]

print("Productos Hacendado en Open Food Facts:", len(productos_hacendado_off))

for producto in productos_hacendado_off:
    print(producto["Product_name"], "-", producto["Brands"])

# La función normalizar_texto() para que las diferencias de formato no impidan comparar productos:

def normalizar_texto(texto):
    texto = str(texto).lower()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )
    texto = " ".join(texto.split())
    
    return texto

# Normalizar los nombres de Soysuper
# Nueva columna Producto_normalizado a partir de otra llamada Producto_limpio.
# Llamamos a la función normalizar_texto para conseguir que los nombres de ambas fuentes estén en un formato comparable.
df_hacendado["Producto_normalizado"] = (
    df_hacendado["Producto_limpio"]
    .apply(normalizar_texto)
)

# Normalizar los nombres de Open Food Facts
for producto in productos_hacendado_off:
    producto["Product_name_normalizado"] = normalizar_texto(
        producto["Product_name"]
    )

for producto in productos_hacendado_leche:
    print(producto["Product_name"], "-", producto["Brands"])

# Crear un conjunto con los nombres de Soysuper
# Convertir los nombres de los productos de Soysuper en un conjunto (set) de nombres únicos y normalizados.

nombres_soysuper = set(
    df_hacendado["Producto_limpio"]
    .apply(normalizar_texto)
)

# Crear el conjunto de nombres de Open Food Facts
nombres_openfoodfacts = set()

for producto in productos_hacendado_leche:
    nombre = producto.get("Product_name")

    if nombre:
        nombres_openfoodfacts.add(
            normalizar_texto(nombre)
        )

coincidencias = nombres_soysuper.intersection(
    nombres_openfoodfacts
)

print("Número de coincidencias:", len(coincidencias))

# Crear los registros de Open Food Facts que coinciden
registros_coincidentes = []

for producto in productos_hacendado_leche:
    nombre = producto.get("Product_name")

    if nombre:
        nombre_normalizado = normalizar_texto(nombre)

        if nombre_normalizado in coincidencias:
            registros_coincidentes.append(producto)

print("Registros coincidentes:", len(registros_coincidentes))

for producto in registros_coincidentes: 

    print( 

        producto.get("Product_name"), 

        "-", 

        producto.get("Brands") 

    )

registros_finales = []

for _, producto_soysuper in df_hacendado.iterrows():

    nombre_soysuper = producto_soysuper["Producto_limpio"]
    nombre_normalizado = normalizar_texto(nombre_soysuper)

    if nombre_normalizado in coincidencias:

        for producto_off in registros_coincidentes:

            nombre_off = producto_off.get("Product_name")

            if nombre_off and normalizar_texto(nombre_off) == nombre_normalizado:

                registros_finales.append({
                    "Producto": nombre_soysuper,
                    "Marca": producto_soysuper["Marca"],
                    "Precio Total": producto_soysuper["Precio Total"],
                    "Precio Unitario": producto_soysuper["Precio Unitario"],
                    "Codigo_barras": producto_off.get("Codigo_barras"),
                    "Product_name_OFF": nombre_off,
                    "Brands_OFF": producto_off.get("Brands"),
                    "Energy_kcal": producto_off.get("Energy_kcal"),
                    "Fat": producto_off.get("Fat"),
                    "Saturated_fat": producto_off.get("Saturated_fat"),
                    "Carbohydrates": producto_off.get("Carbohydrates"),
                    "Sugars": producto_off.get("Sugars"),
                    "Proteins": producto_off.get("Proteins"),
                    "Salt": producto_off.get("Salt"),
                    "Sodium": producto_off.get("Sodium"),
                    "Calcium": producto_off.get("Calcium"),
                    "Nutriscore": producto_off.get("Nutriscore")
                })

df_relacion = pd.DataFrame(registros_finales)

print(df_relacion)

# Exportar DataFrame generado en CSV
df_relacion.to_csv("src/productos_relacionados_2.csv", index=False, encoding="utf-8-sig")