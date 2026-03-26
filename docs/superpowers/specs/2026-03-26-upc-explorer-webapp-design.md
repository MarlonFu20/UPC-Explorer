# UPC Explorer — Web App Design Spec

## Overview
Web application that takes an Excel file with UPC product data and returns estimated physical dimensions (width, height, depth) in centimeters based on container type and volume.

## Tech Stack
- **Backend:** Python + Flask
- **Frontend:** HTML/CSS/JS (single-page dashboard)
- **Processing:** openpyxl for Excel read/write, existing dimension estimation logic

## Architecture

```
UPC Explorer/
├── app.py                    # Flask server (routes, upload, processing)
├── dimensions.py             # Dimension estimation logic (extracted from existing script)
├── templates/
│   └── index.html            # Dashboard (single-page app)
├── static/
│   ├── css/style.css         # Dashboard styles
│   └── js/app.js             # Frontend logic (upload, table, filters, history)
├── uploads/                  # Temporary uploaded files
└── requirements.txt          # Flask, openpyxl
```

## Data Flow
1. User uploads .xlsx file via drag & drop or file picker
2. Flask receives file, processes each row with dimensions.py
3. Flask returns JSON: array of {upc, nombre, categoria, marca, ancho, profundidad, alto, tipo_envase, notas}
4. Frontend renders stats cards, table with filters, and download button
5. Download triggers Flask endpoint that generates Excel with dimensions on-the-fly
6. History saved to browser localStorage (filename, date, product count)

## UI Design: Dashboard Professional (Option B)

### Layout
- **Sidebar** (60px): Logo, nav icons (Home, History)
- **Main area**: Stats bar + Upload panel + Results table

### Components

| Zone | Description |
|------|-------------|
| Stats cards (top) | Total products, with dimensions, without data, categories count |
| Upload panel (left) | Drag & drop zone + file picker button, accepts .xlsx/.xls |
| Filters | Category dropdown, container type dropdown, text search (name/UPC) |
| Results table (right) | Columns: UPC, Name, Category, Brand, Width, Depth, Height, Type (badges) |
| Actions | Download Excel button, copy data button |
| History panel | List of previously processed files from localStorage |

### Color Scheme
- Primary: #6366f1 (indigo)
- Success: #10b981 (green)
- Background: #f8fafc (light gray)
- Sidebar: #1e293b → #0f172a (dark gradient)
- Cards: white with subtle shadows

### Container Type Badges
- PET: blue (#3b82f6)
- Lata: amber (#d97706)
- Tetrapack: green (#10b981)
- Sobre/Polvo: purple (#8b5cf6)
- Pack: orange (#f97316)

## API Endpoints

### POST /upload
- Receives: multipart form with .xlsx file
- Returns: JSON with processed products and stats
```json
{
  "products": [...],
  "stats": {
    "total": 266,
    "with_dimensions": 260,
    "without_dimensions": 6,
    "categories": 12
  }
}
```

### POST /download
- Receives: JSON array of processed products
- Returns: .xlsx file download with dimensions

## History (localStorage)
- Key: `upc_explorer_history`
- Array of: `{filename, date, total_products, with_dimensions}`
- No login required, persists in browser

## Constraints
- No authentication
- Single-page application
- Dimensions are estimates based on standard packaging
- Supports .xlsx format
