import os
import io
import json
import urllib.request
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from dimensions import get_dimensions

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No se envió ningún archivo'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No se seleccionó ningún archivo'}), 400

    if not file.filename.lower().endswith(('.xlsx', '.xls')):
        return jsonify({'error': 'Formato no soportado. Usa .xlsx'}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    try:
        products, stats = process_excel(filepath)
    except Exception as e:
        return jsonify({'error': f'Error procesando archivo: {str(e)}'}), 500
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)

    return jsonify({'products': products, 'stats': stats, 'filename': file.filename})


def process_excel(filepath):
    wb = openpyxl.load_workbook(filepath)
    ws = wb.active

    products = []
    categories = set()
    with_dims = 0
    without_dims = 0

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=False):
        vals = [cell.value for cell in row]
        upc = vals[1] if len(vals) > 1 else None
        nombre = str(vals[2]) if len(vals) > 2 and vals[2] else ''
        categoria = str(vals[3]) if len(vals) > 3 and vals[3] else ''
        subcategoria = str(vals[4]) if len(vals) > 4 and vals[4] else ''
        marca = str(vals[5]).strip() if len(vals) > 5 and vals[5] else ''
        proveedor = str(vals[6]) if len(vals) > 6 and vals[6] else ''

        if not upc:
            continue

        dims = get_dimensions(nombre, categoria)
        if categoria:
            categories.add(categoria)

        if dims['ancho'] is not None:
            with_dims += 1
        else:
            without_dims += 1

        products.append({
            'upc': str(upc),
            'nombre': nombre,
            'categoria': categoria,
            'subcategoria': subcategoria,
            'marca': marca,
            'proveedor': proveedor,
            'ancho': dims['ancho'],
            'profundidad': dims['profundidad'],
            'alto': dims['alto'],
            'tipo_envase': dims['tipo_envase'],
            'notas': dims['notas'],
        })

    stats = {
        'total': len(products),
        'with_dimensions': with_dims,
        'without_dimensions': without_dims,
        'categories': len(categories),
    }
    return products, stats


@app.route('/product-image/<upc>')
def product_image(upc):
    padded = upc.zfill(13)
    url = f'https://world.openfoodfacts.org/api/v2/product/{padded}.json?fields=product_name,image_front_url,image_url'
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'UPCExplorer/1.0'})
        resp = urllib.request.urlopen(req, timeout=8)
        data = json.loads(resp.read())
        if data.get('status') == 1:
            product = data['product']
            image_url = product.get('image_front_url') or product.get('image_url')
            return jsonify({
                'found': bool(image_url),
                'image_url': image_url,
                'name': product.get('product_name', ''),
            })
    except Exception:
        pass
    return jsonify({'found': False, 'image_url': None, 'name': ''})


@app.route('/download', methods=['POST'])
def download():
    data = request.get_json()
    products = data.get('products', [])
    filename = data.get('filename', 'UPC_Dimensiones.xlsx')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Dimensiones Estimadas'

    header_font = Font(name='Calibri', bold=True, color='FFFFFF', size=11)
    header_fill = PatternFill(start_color='2F5496', end_color='2F5496', fill_type='solid')
    header_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin'),
    )

    headers = ['UPC', 'Nombre', 'Categoria', 'Marca',
               'Ancho (cm)', 'Profundidad (cm)', 'Alto (cm)',
               'Tipo Envase', 'Notas']
    widths = [16, 55, 30, 15, 12, 16, 12, 22, 30]

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = thin_border

    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    data_font = Font(name='Calibri', size=10)
    num_align = Alignment(horizontal='center', vertical='center')
    text_align = Alignment(horizontal='left', vertical='center', wrap_text=True)
    alt_fill = PatternFill(start_color='D6E4F0', end_color='D6E4F0', fill_type='solid')

    for idx, p in enumerate(products):
        row_num = idx + 2
        ws.cell(row=row_num, column=1, value=p.get('upc', ''))
        ws.cell(row=row_num, column=2, value=p.get('nombre', ''))
        ws.cell(row=row_num, column=3, value=p.get('categoria', ''))
        ws.cell(row=row_num, column=4, value=p.get('marca', ''))
        ws.cell(row=row_num, column=5, value=p.get('ancho'))
        ws.cell(row=row_num, column=6, value=p.get('profundidad'))
        ws.cell(row=row_num, column=7, value=p.get('alto'))
        ws.cell(row=row_num, column=8, value=p.get('tipo_envase', ''))
        ws.cell(row=row_num, column=9, value=p.get('notas', ''))

        fill = alt_fill if idx % 2 == 1 else PatternFill()
        for col in range(1, 10):
            cell = ws.cell(row=row_num, column=col)
            cell.font = data_font
            cell.border = thin_border
            cell.fill = fill
            if col in [5, 6, 7]:
                cell.alignment = num_align
                cell.number_format = '0.0'
            else:
                cell.alignment = text_align

    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = f'A1:I{len(products) + 1}'

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    dl_name = filename.replace('.xlsx', '') + ' - Dimensiones.xlsx'
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=dl_name,
    )


if __name__ == '__main__':
    app.run(debug=False, port=5000)
