// === State ===
let allProducts = [];
let filteredProducts = [];
let currentFilename = '';

// === DOM Elements ===
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const uploadProgress = document.getElementById('upload-progress');
const progressFill = document.getElementById('progress-fill');
const progressText = document.getElementById('progress-text');
const statsBar = document.getElementById('stats-bar');
const filters = document.getElementById('filters');
const actions = document.getElementById('actions');
const resultsPanel = document.getElementById('results-panel');
const resultsBody = document.getElementById('results-body');
const resultsCount = document.getElementById('results-count');
const contentGrid = document.getElementById('content-grid');
const emptyState = document.getElementById('empty-state');

// === Navigation ===
document.querySelectorAll('.nav-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const view = btn.dataset.view;
        document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
        document.getElementById(`view-${view}`).classList.add('active');
        if (view === 'history') renderHistory();
    });
});

// === Upload: Drag & Drop ===
uploadZone.addEventListener('click', () => fileInput.click());

uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadZone.classList.add('dragover');
});

uploadZone.addEventListener('dragleave', () => {
    uploadZone.classList.remove('dragover');
});

uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) uploadFile(file);
});

fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) uploadFile(fileInput.files[0]);
});

// === Upload File ===
async function uploadFile(file) {
    if (!file.name.match(/\.xlsx?$/i)) {
        alert('Por favor selecciona un archivo .xlsx');
        return;
    }

    currentFilename = file.name;

    // Show progress
    uploadZone.style.display = 'none';
    uploadProgress.style.display = 'block';
    progressFill.style.width = '30%';
    progressText.textContent = 'Subiendo archivo...';

    const formData = new FormData();
    formData.append('file', file);

    try {
        progressFill.style.width = '60%';
        progressText.textContent = 'Procesando productos...';

        const response = await fetch('/upload', {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.error || 'Error procesando archivo');
        }

        progressFill.style.width = '90%';
        progressText.textContent = 'Generando resultados...';

        const data = await response.json();
        allProducts = data.products;
        filteredProducts = [...allProducts];

        // Update stats
        updateStats(data.stats);

        // Populate filters
        populateFilters();

        // Render table
        renderTable();

        // Save to history
        saveToHistory(data.filename, data.stats);

        // Show UI
        progressFill.style.width = '100%';
        setTimeout(() => {
            uploadProgress.style.display = 'none';
            uploadZone.style.display = 'block';
            statsBar.style.display = 'grid';
            filters.style.display = 'flex';
            actions.style.display = 'flex';
            resultsPanel.style.display = 'flex';
            emptyState.style.display = 'none';
            contentGrid.classList.remove('full-width');
        }, 300);

    } catch (error) {
        alert(error.message);
        uploadProgress.style.display = 'none';
        uploadZone.style.display = 'block';
    }
}

// === Update Stats ===
function updateStats(stats) {
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-with').textContent = stats.with_dimensions;
    document.getElementById('stat-without').textContent = stats.without_dimensions;
    document.getElementById('stat-categories').textContent = stats.categories;
}

// === Populate Filters ===
function populateFilters() {
    const categories = [...new Set(allProducts.map(p => p.categoria).filter(Boolean))].sort();
    const types = [...new Set(allProducts.map(p => p.tipo_envase).filter(Boolean))].sort();

    const catSelect = document.getElementById('filter-category');
    catSelect.innerHTML = '<option value="">Todas</option>';
    categories.forEach(c => {
        catSelect.innerHTML += `<option value="${c}">${c}</option>`;
    });

    const typeSelect = document.getElementById('filter-type');
    typeSelect.innerHTML = '<option value="">Todos</option>';
    types.forEach(t => {
        typeSelect.innerHTML += `<option value="${t}">${t}</option>`;
    });
}

// === Filter Events ===
document.getElementById('filter-category').addEventListener('change', applyFilters);
document.getElementById('filter-type').addEventListener('change', applyFilters);
document.getElementById('filter-search').addEventListener('input', applyFilters);

function applyFilters() {
    const cat = document.getElementById('filter-category').value;
    const type = document.getElementById('filter-type').value;
    const search = document.getElementById('filter-search').value.toLowerCase();

    filteredProducts = allProducts.filter(p => {
        if (cat && p.categoria !== cat) return false;
        if (type && p.tipo_envase !== type) return false;
        if (search) {
            const haystack = `${p.upc} ${p.nombre} ${p.marca}`.toLowerCase();
            if (!haystack.includes(search)) return false;
        }
        return true;
    });

    renderTable();
}

// === Render Table ===
function renderTable() {
    resultsCount.textContent = `${filteredProducts.length} de ${allProducts.length}`;

    resultsBody.innerHTML = filteredProducts.map(p => `
        <tr>
            <td>${p.upc}</td>
            <td>${p.nombre}</td>
            <td>${p.categoria}</td>
            <td>${p.marca}</td>
            <td class="${p.ancho !== null ? 'dim-value' : 'dim-null'}">${p.ancho !== null ? p.ancho.toFixed(1) : '—'}</td>
            <td class="${p.profundidad !== null ? 'dim-value' : 'dim-null'}">${p.profundidad !== null ? p.profundidad.toFixed(1) : '—'}</td>
            <td class="${p.alto !== null ? 'dim-value' : 'dim-null'}">${p.alto !== null ? p.alto.toFixed(1) : '—'}</td>
            <td>${getBadgeHTML(p.tipo_envase)}</td>
        </tr>
    `).join('');
}

// === Product Click -> Image ===
const productPreview = document.getElementById('product-preview');
const previewLoading = document.getElementById('preview-loading');
const previewImage = document.getElementById('preview-image');
const previewNoImage = document.getElementById('preview-no-image');
const productImg = document.getElementById('product-img');
const previewName = document.getElementById('preview-name');
const previewUpc = document.getElementById('preview-upc');
const previewDims = document.getElementById('preview-dims');

let imageCache = {};

resultsBody.addEventListener('click', (e) => {
    const row = e.target.closest('tr');
    if (!row) return;

    // Highlight selected row
    resultsBody.querySelectorAll('tr').forEach(r => r.classList.remove('selected'));
    row.classList.add('selected');

    const idx = Array.from(resultsBody.children).indexOf(row);
    if (idx < 0 || idx >= filteredProducts.length) return;

    const product = filteredProducts[idx];
    showProductPreview(product);
});

async function showProductPreview(product) {
    productPreview.style.display = 'block';
    previewLoading.style.display = 'block';
    previewImage.style.display = 'none';
    previewNoImage.style.display = 'none';

    // Show info immediately
    previewName.textContent = product.nombre;
    previewUpc.textContent = `UPC: ${product.upc}`;

    let dimsHtml = '';
    if (product.ancho !== null) {
        dimsHtml = `
            <span><span class="dim-label">An:</span> <span class="dim">${product.ancho.toFixed(1)}</span></span>
            <span><span class="dim-label">Pr:</span> <span class="dim">${product.profundidad.toFixed(1)}</span></span>
            <span><span class="dim-label">Al:</span> <span class="dim">${product.alto.toFixed(1)}</span></span>
            <span class="dim-label">cm</span>
        `;
    } else {
        dimsHtml = '<span class="dim-label">Sin dimensiones</span>';
    }
    previewDims.innerHTML = dimsHtml;

    // Check cache
    if (imageCache[product.upc] !== undefined) {
        displayImage(imageCache[product.upc]);
        return;
    }

    // Fetch image
    try {
        const resp = await fetch(`/product-image/${product.upc}`);
        const data = await resp.json();
        imageCache[product.upc] = data.found ? data.image_url : null;
        displayImage(imageCache[product.upc]);
    } catch {
        imageCache[product.upc] = null;
        displayImage(null);
    }
}

function displayImage(imageUrl) {
    previewLoading.style.display = 'none';
    if (imageUrl) {
        productImg.src = imageUrl;
        previewImage.style.display = 'block';
        previewNoImage.style.display = 'none';
    } else {
        previewImage.style.display = 'none';
        previewNoImage.style.display = 'block';
    }
}

function getBadgeHTML(tipo) {
    if (!tipo) return '';
    let cls = 'badge-pet';
    const t = tipo.toLowerCase();
    if (t.includes('lata')) cls = 'badge-can';
    else if (t.includes('tetrapack')) cls = 'badge-tetrapack';
    else if (t.includes('sobre') || t.includes('polvo')) cls = 'badge-sachet';
    else if (t.includes('pack x') || t.includes('pack (')) cls = 'badge-pack';
    return `<span class="badge ${cls}">${tipo}</span>`;
}

// === Download ===
document.getElementById('btn-download').addEventListener('click', async () => {
    const btn = document.getElementById('btn-download');
    btn.disabled = true;
    btn.textContent = 'Generando...';

    try {
        const response = await fetch('/download', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                products: filteredProducts,
                filename: currentFilename,
            }),
        });

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = currentFilename.replace('.xlsx', '') + ' - Dimensiones.xlsx';
        a.click();
        URL.revokeObjectURL(url);
    } catch (error) {
        alert('Error al descargar: ' + error.message);
    } finally {
        btn.disabled = false;
        btn.innerHTML = `
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
            Descargar Excel`;
    }
});

// === New File ===
document.getElementById('btn-new').addEventListener('click', () => {
    allProducts = [];
    filteredProducts = [];
    currentFilename = '';
    resultsBody.innerHTML = '';
    statsBar.style.display = 'none';
    filters.style.display = 'none';
    actions.style.display = 'none';
    resultsPanel.style.display = 'none';
    emptyState.style.display = 'block';
    fileInput.value = '';
    document.getElementById('filter-search').value = '';
    productPreview.style.display = 'none';
    imageCache = {};
});

// === History (localStorage) ===
function saveToHistory(filename, stats) {
    const history = JSON.parse(localStorage.getItem('upc_explorer_history') || '[]');
    history.unshift({
        filename,
        date: new Date().toISOString(),
        total: stats.total,
        with_dimensions: stats.with_dimensions,
    });
    // Keep last 50
    if (history.length > 50) history.length = 50;
    localStorage.setItem('upc_explorer_history', JSON.stringify(history));
}

function renderHistory() {
    const history = JSON.parse(localStorage.getItem('upc_explorer_history') || '[]');
    const list = document.getElementById('history-list');

    if (history.length === 0) {
        list.innerHTML = '<div class="empty-state"><p>No hay archivos procesados aun</p></div>';
        return;
    }

    list.innerHTML = history.map(item => {
        const date = new Date(item.date);
        const dateStr = date.toLocaleDateString('es-EC', {
            year: 'numeric', month: 'short', day: 'numeric',
            hour: '2-digit', minute: '2-digit',
        });
        return `
            <div class="history-item" style="animation: slideIn 0.3s ease">
                <div class="history-item-info">
                    <div class="history-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                    </div>
                    <div>
                        <div class="history-name">${item.filename}</div>
                        <div class="history-meta">${dateStr}</div>
                    </div>
                </div>
                <div class="history-stats">
                    <span class="history-stat"><strong>${item.total}</strong> productos</span>
                    <span class="history-stat"><strong>${item.with_dimensions}</strong> con dimensiones</span>
                </div>
            </div>
        `;
    }).join('');
}

document.getElementById('btn-clear-history').addEventListener('click', () => {
    if (confirm('Limpiar todo el historial?')) {
        localStorage.removeItem('upc_explorer_history');
        renderHistory();
    }
});
