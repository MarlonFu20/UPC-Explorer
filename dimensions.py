import re

# === DIMENSION TABLES (Ancho x Profundidad x Alto in cm) ===

PET_BOTTLES = {
    200:  (5.0, 5.0, 15.0),
    250:  (5.5, 5.5, 17.0),
    300:  (6.0, 6.0, 18.5),
    330:  (6.0, 6.0, 19.5),
    355:  (6.2, 6.2, 20.5),
    370:  (6.2, 6.2, 21.0),
    400:  (6.5, 6.5, 21.5),
    410:  (6.5, 6.5, 21.5),
    450:  (6.5, 6.5, 22.5),
    473:  (6.5, 6.5, 23.0),
    475:  (6.5, 6.5, 23.0),
    500:  (6.5, 6.5, 24.0),
    540:  (6.8, 6.8, 24.5),
    550:  (6.8, 6.8, 24.5),
    600:  (7.0, 7.0, 25.0),
    625:  (7.0, 7.0, 25.5),
    750:  (7.5, 7.5, 27.0),
    1000: (8.0, 8.0, 28.5),
    1200: (8.5, 8.5, 30.0),
    1250: (8.5, 8.5, 30.5),
    1350: (9.0, 9.0, 30.0),
    1500: (9.5, 9.5, 31.5),
    1600: (9.5, 9.5, 32.0),
    1700: (10.0, 10.0, 32.5),
    1750: (10.0, 10.0, 33.0),
    2000: (10.5, 10.5, 33.0),
    2750: (11.5, 11.5, 36.0),
    3000: (12.5, 12.5, 37.0),
    3050: (12.5, 12.5, 37.5),
    3500: (13.0, 13.0, 38.0),
    3785: (14.0, 14.0, 38.5),
    3800: (14.0, 14.0, 38.5),
    3980: (14.0, 14.0, 39.0),
    5000: (16.0, 16.0, 33.0),
    6000: (18.0, 18.0, 34.0),
}

CANS = {
    250: (5.3, 5.3, 13.5),
    330: (6.6, 6.6, 11.5),
    340: (6.6, 6.6, 12.0),
    350: (6.6, 6.6, 12.2),
    355: (6.6, 6.6, 12.3),
    473: (6.6, 6.6, 16.0),
}

TETRAPACKS = {
    145: (5.0, 3.2, 8.5),
    200: (6.3, 3.8, 9.5),
    225: (6.3, 3.8, 10.0),
    250: (6.3, 3.8, 10.5),
    300: (6.5, 4.0, 11.0),
    330: (6.5, 4.0, 12.0),
    1000: (9.5, 6.3, 16.5),
    2000: (9.5, 9.5, 19.5),
}

SACHETS = {
    13:  (8.0, 1.0, 11.0),
    15:  (8.0, 1.0, 11.0),
    22:  (8.0, 1.5, 12.0),
    30:  (9.0, 1.5, 13.0),
    40:  (9.0, 2.0, 14.0),
    100: (10.0, 4.0, 15.0),
    115: (10.0, 4.5, 16.0),
    266: (12.0, 6.0, 18.0),
    465: (14.0, 7.0, 20.0),
    500: (14.0, 7.5, 21.0),
    532: (14.0, 8.0, 21.0),
}

CONTAINER_LABELS = {
    'pet_bottle': 'Botella PET',
    'can': 'Lata',
    'tetrapack': 'Tetrapack',
    'sachet': 'Sobre/Polvo',
}


def _find_closest(table, target_ml):
    if target_ml in table:
        return table[target_ml]
    closest = min(table.keys(), key=lambda x: abs(x - target_ml))
    return table[closest]


def extract_volume_ml(nombre):
    nombre_upper = nombre.upper()
    m = re.search(r'(\d+\.?\d*)\s*(LT|LTS|L)\b', nombre_upper)
    if m:
        return float(m.group(1)) * 1000
    m = re.search(r'(\d+)\s*(ML|CC)\b', nombre_upper)
    if m:
        return float(m.group(1))
    m = re.search(r'(\d+)\s*(GR|G)\b', nombre_upper)
    if m:
        return float(m.group(1))
    return None


def detect_container_type(nombre, categoria):
    nombre_upper = nombre.upper()
    cat_upper = (categoria or '').upper()
    if 'LATA' in nombre_upper:
        return 'can'
    if 'TETRAPACK' in nombre_upper or 'TETRAPAK' in nombre_upper:
        return 'tetrapack'
    if cat_upper == 'BEBIDAS SOLUBLES':
        if re.search(r'\d+\s*(GR|G)\b', nombre_upper):
            return 'sachet'
    if 'NECTAR' in cat_upper:
        vol = extract_volume_ml(nombre)
        if vol and vol <= 350:
            return 'tetrapack'
    return 'pet_bottle'


def detect_multipack(nombre):
    nombre_upper = nombre.upper()
    patterns = [
        (r'SIXPACK|SIX\s*PACK', 6),
        (r'FOURPACK|FOUR\s*PACK', 4),
        (r'2\s*PACK|TWOPACK|TWO\s*PACK|DUO\s*PACK', 2),
        (r'3\s*PACK|THREE\s*PACK', 3),
        (r'12\s*PACK', 12),
    ]
    for pat, count in patterns:
        if re.search(pat, nombre_upper):
            return count
    m = re.search(r'PACK\s*X\s*(\d+)', nombre_upper)
    if m:
        return int(m.group(1))
    m = re.search(r'(\d+)\s*PACK', nombre_upper)
    if m:
        return int(m.group(1))
    m = re.search(r'PAGUE\s*(\d+)\s*LLEV[AE]\s*(\d+)', nombre_upper)
    if m:
        return int(m.group(2))
    return 1


def _estimate_multipack_dims(unit_dims, count):
    w, d, h = unit_dims
    layouts = {
        2:  (w * 2 + 1, d, h),
        3:  (w * 3 + 1, d, h),
        4:  (w * 2 + 1, d * 2 + 1, h),
        5:  (w * 3 + 1, d * 2 + 1, h),
        6:  (w * 3 + 1, d * 2 + 1, h),
        8:  (w * 4 + 2, d * 2 + 1, h),
        10: (w * 4 + 2, d * 3 + 2, h),
        12: (w * 4 + 2, d * 3 + 2, h),
        16: (w * 4 + 2, d * 4 + 2, h),
    }
    dims = layouts.get(count, (w * count + 1, d, h))
    return tuple(round(v, 1) for v in dims)


def get_dimensions(nombre, categoria):
    volume = extract_volume_ml(nombre)
    container = detect_container_type(nombre, categoria)
    pack_count = detect_multipack(nombre)
    tipo_label = CONTAINER_LABELS.get(container, container)

    if volume is None:
        return {
            'ancho': None,
            'profundidad': None,
            'alto': None,
            'tipo_envase': tipo_label,
            'notas': 'Sin datos de volumen',
        }

    unit_vol = int(round(volume))
    tables = {
        'can': CANS,
        'tetrapack': TETRAPACKS,
        'sachet': SACHETS,
    }
    table = tables.get(container, PET_BOTTLES)
    unit_dims = _find_closest(table, unit_vol)

    if pack_count > 1:
        dims = _estimate_multipack_dims(unit_dims, pack_count)
        tipo_label = f'Pack x{pack_count} ({tipo_label})'
        nota = f'Pack x{pack_count} - {unit_vol}ml c/u'
    else:
        dims = unit_dims
        nota = f'{unit_vol}ml'

    return {
        'ancho': round(dims[0], 1),
        'profundidad': round(dims[1], 1),
        'alto': round(dims[2], 1),
        'tipo_envase': tipo_label,
        'notas': nota,
    }
