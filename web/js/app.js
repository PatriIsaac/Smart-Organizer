// Navigation Logic
document.querySelectorAll('.nav-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        let targetBtn = e.currentTarget;
        document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
        targetBtn.classList.add('active');
        
        document.querySelectorAll('.view-section').forEach(sec => sec.classList.remove('active'));
        document.getElementById(targetBtn.dataset.target).classList.add('active');
        
        if (targetBtn.dataset.target === 'history') {
            loadHistory();
        }
    });
});

// Tabs navigation (Folders / Tags)
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');
        if (e.target.dataset.tab === 'folders') {
            document.getElementById('tree-container').style.display = 'block';
            document.getElementById('tags-container').style.display = 'none';
        } else {
            document.getElementById('tree-container').style.display = 'none';
            document.getElementById('tags-container').style.display = 'block';
        }
    });
});

// ==========================================
// DASHBOARD LOGIC (Tree & Cards)
// ==========================================
let globalTree = {}; // Will hold our folder hierarchy
let globalFlatItems = [];

const btnScan = document.getElementById('btn-scan');
const treeContainer = document.getElementById('tree-container');

btnScan.addEventListener('click', async () => {
    let folder = await eel.select_folder()();
    if (folder) {
        treeContainer.innerHTML = '<div class="laser-scanner-container" style="margin-top:20px;"><div class="laser-line"></div></div><p style="color:var(--accent-neon); font-size:14px; text-align:center; font-family:var(--tech-font); margin-top:10px;">ANALIZANDO SISTEMA...</p>';
        await eel.start_scan(folder)();
    }
});

let currentFileView = 'list';
const btnViewList = document.getElementById('btn-view-list');
const btnViewGrid = document.getElementById('btn-view-grid');
const viewListContainer = document.getElementById('view-list-container');
const viewGridContainer = document.getElementById('view-grid-container');

btnViewList.addEventListener('click', () => {
    currentFileView = 'list';
    btnViewList.classList.add('active');
    btnViewGrid.classList.remove('active');
    viewListContainer.style.display = 'block';
    viewGridContainer.style.display = 'none';
});

btnViewGrid.addEventListener('click', () => {
    currentFileView = 'grid';
    btnViewGrid.classList.add('active');
    btnViewList.classList.remove('active');
    viewListContainer.style.display = 'none';
    viewGridContainer.style.display = 'grid';
});

let currentSelectedNode = null;
const fileSearchInput = document.getElementById('file-search-input');

if (fileSearchInput) {
    fileSearchInput.addEventListener('input', () => {
        if (currentSelectedNode) {
            renderCurrentNodeFiles();
        }
    });
}

// Build tree from flat paths
function buildTree(items, basePath) {
    let root = { name: basePath.split('\\').pop() || basePath.split('/').pop(), path: basePath, is_dir: true, children: {}, files: [] };
    
    items.forEach(item => {
        // Skip base path itself
        if (item.path === basePath) return;
        
        // Remove base path to get relative path
        let relativePath = item.path.replace(basePath, "");
        if (relativePath.startsWith("\\") || relativePath.startsWith("/")) {
            relativePath = relativePath.substring(1);
        }
        
        let parts = relativePath.split(/[\\/]/);
        let current = root;
        
        for (let i = 0; i < parts.length - 1; i++) {
            let part = parts[i];
            if (!current.children[part]) {
                current.children[part] = { name: part, path: current.path + "/" + part, is_dir: true, children: {}, files: [] };
            }
            current = current.children[part];
        }
        
        let finalPart = parts[parts.length - 1];
        if (item.is_dir) {
            if (!current.children[finalPart]) {
                current.children[finalPart] = { name: finalPart, path: item.path, is_dir: true, children: {}, files: [] };
            }
        } else {
            current.files.push({ name: finalPart, path: item.path, is_dir: false });
        }
    });
    
    return root;
}

eel.expose(update_scan_progress);
function update_scan_progress(stats) {
    // optional progress handling
}

eel.expose(scan_complete);
function scan_complete(stats) {
    globalFlatItems = stats.items || [];
    globalTree = buildTree(globalFlatItems, stats.base_path);
    
    renderTree(globalTree);
    renderTags();
    
    // Select root by default
    selectNode(globalTree);
}

function renderTags() {
    const container = document.getElementById('tags-container');
    container.innerHTML = '';
    
    let extMap = {};
    globalFlatItems.forEach(item => {
        if (!item.is_dir) {
            let ext = item.path.split('.').pop().toLowerCase();
            if (ext === item.path.toLowerCase()) ext = "file";
            extMap[ext] = (extMap[ext] || 0) + 1;
        }
    });
    
    let exts = Object.keys(extMap).sort();
    if (exts.length === 0) {
        container.innerHTML = '<p style="color:var(--text-muted); font-size:14px; text-align:center;">No hay archivos.</p>';
        return;
    }
    
    let tagsHTML = '<div style="display:flex; flex-wrap:wrap; gap:8px;">';
    exts.forEach(ext => {
        tagsHTML += `<div class="tag-badge" style="background:rgba(255,255,255,0.1); padding:5px 10px; border-radius:12px; font-size:12px; cursor:pointer;" onclick="filterByTag('${ext}')">${ext.toUpperCase()} <span style="opacity:0.5; margin-left:5px;">${extMap[ext]}</span></div>`;
    });
    tagsHTML += '</div>';
    container.innerHTML = tagsHTML;
}

window.filterByTag = function(targetExt) {
    document.getElementById('current-folder-title').innerText = `Archivos: .${targetExt.toUpperCase()}`;
    document.getElementById('folders-grid').innerHTML = '<p style="color:var(--text-muted); font-size:14px; grid-column: 1 / -1;">Mostrando vista filtrada por etiqueta.</p>';
    
    const filesTableBody = document.querySelector('#files-table tbody');
    filesTableBody.innerHTML = '';
    
    let filteredFiles = globalFlatItems.filter(item => {
        if (item.is_dir) return false;
        let ext = item.path.split('.').pop().toLowerCase();
        if (ext === item.path.toLowerCase()) ext = "file";
        return ext === targetExt;
    });
    
    filteredFiles.forEach(f => {
        let tr = document.createElement('tr');
        let fileName = f.path.split('\\').pop() || f.path.split('/').pop();
        tr.innerHTML = `
            <td><i class="fa-solid fa-file file-icon"></i> ${fileName}</td>
            <td><span style="background:rgba(255,255,255,0.1); padding:4px 8px; border-radius:4px; font-size:11px;">${targetExt.toUpperCase()}</span></td>
        `;
        filesTableBody.appendChild(tr);
    });
}

function renderTree(node, container = treeContainer, level = 0) {
    if (level === 0) container.innerHTML = '';
    
    let div = document.createElement('div');
    div.className = 'tree-node';
    div.style.paddingLeft = `${10 + (level * 15)}px`;
    div.innerHTML = `<i class="fa-solid fa-folder"></i> ${node.name}`;
    
    div.addEventListener('click', () => {
        document.querySelectorAll('.tree-node').forEach(n => n.classList.remove('active'));
        div.classList.add('active');
        selectNode(node);
    });
    
    container.appendChild(div);
    
    // If root, auto active
    if (level === 0) div.classList.add('active');
    
    for (let childKey in node.children) {
        renderTree(node.children[childKey], container, level + 1);
    }
}

function selectNode(node) {
    document.getElementById('current-folder-title').innerText = node.name;
    
    const foldersGrid = document.getElementById('folders-grid');
    const filesTableBody = document.querySelector('#files-table tbody');
    
    // Render subfolders as cards
    foldersGrid.innerHTML = '';
    let hasFolders = false;
    for (let childKey in node.children) {
        hasFolders = true;
        let child = node.children[childKey];
        let fileCount = child.files.length + Object.keys(child.children).length;
        
        let card = document.createElement('div');
        card.className = 'folder-card';
        card.innerHTML = `
            <div class="folder-icon"><i class="fa-solid fa-folder"></i></div>
            <div class="folder-name">${child.name}</div>
            <div class="folder-count">${fileCount} Items</div>
        `;
        apply3DTilt(card);
        card.addEventListener('click', () => selectNode(child));
        foldersGrid.appendChild(card);
    }
    
    if (!hasFolders) {
        foldersGrid.innerHTML = '<p style="color:var(--text-muted); font-size:14px; grid-column: 1 / -1;">No hay subcarpetas.</p>';
    }
    
    currentSelectedNode = node;
    renderCurrentNodeFiles();
}

// Helper function to get styles and icons by extension
function getFileStyle(ext) {
    const styles = {
        'ai': { r: 255, g: 124, b: 0, icon: 'fa-solid fa-bezier-curve' }, // Illustrator
        'psd': { r: 49, g: 168, b: 255, icon: 'fa-solid fa-image' },
        'pdf': { r: 244, g: 15, b: 2, icon: 'fa-solid fa-file-pdf' },
        'doc': { r: 43, g: 87, b: 154, icon: 'fa-solid fa-file-word' },
        'docx': { r: 43, g: 87, b: 154, icon: 'fa-solid fa-file-word' },
        'xls': { r: 33, g: 115, b: 70, icon: 'fa-solid fa-file-excel' },
        'xlsx': { r: 33, g: 115, b: 70, icon: 'fa-solid fa-file-excel' },
        'ppt': { r: 208, g: 68, b: 35, icon: 'fa-solid fa-file-powerpoint' },
        'pptx': { r: 208, g: 68, b: 35, icon: 'fa-solid fa-file-powerpoint' },
        'png': { r: 163, g: 73, b: 164, icon: 'fa-solid fa-file-image' },
        'jpg': { r: 163, g: 73, b: 164, icon: 'fa-solid fa-file-image' },
        'jpeg': { r: 163, g: 73, b: 164, icon: 'fa-solid fa-file-image' },
        'mp4': { r: 255, g: 51, b: 102, icon: 'fa-solid fa-file-video' },
        'mkv': { r: 255, g: 51, b: 102, icon: 'fa-solid fa-file-video' },
        'mp3': { r: 153, g: 51, b: 255, icon: 'fa-solid fa-file-audio' },
        'wav': { r: 153, g: 51, b: 255, icon: 'fa-solid fa-file-audio' },
        'zip': { r: 255, g: 193, b: 7, icon: 'fa-solid fa-file-zipper' },
        'rar': { r: 255, g: 193, b: 7, icon: 'fa-solid fa-file-zipper' },
        'txt': { r: 150, g: 150, b: 150, icon: 'fa-solid fa-file-lines' },
    };
    return styles[ext.toLowerCase()] || { r: 0, g: 243, b: 255, icon: 'fa-solid fa-file' };
}

let currentExtensionFilter = null;

function renderCurrentNodeFiles() {
    const filesTableBody = document.querySelector('#files-table tbody');
    const gridContainer = document.getElementById('view-grid-container');
    const extFiltersContainer = document.getElementById('ext-filters-container');
    
    filesTableBody.innerHTML = '';
    gridContainer.innerHTML = '';
    if (extFiltersContainer) extFiltersContainer.innerHTML = '';
    
    if (!currentSelectedNode) return;
    
    let query = (fileSearchInput ? fileSearchInput.value.trim().toLowerCase() : "");
    let filteredFiles = currentSelectedNode.files;
    
    // Generar botones de filtro basados en las extensiones presentes
    if (extFiltersContainer) {
        let uniqueExts = new Set();
        currentSelectedNode.files.forEach(f => {
            let ext = f.name.includes('.') ? f.name.split('.').pop().toLowerCase() : "file";
            uniqueExts.add(ext);
        });
        
        // Botón "Todos"
        let btnAll = document.createElement('button');
        btnAll.className = 'btn-secondary';
        if (!currentExtensionFilter) btnAll.classList.add('active-filter');
        btnAll.style.padding = '4px 8px';
        btnAll.style.fontSize = '11px';
        btnAll.innerText = 'Todos';
        btnAll.addEventListener('click', () => {
            currentExtensionFilter = null;
            renderCurrentNodeFiles();
        });
        extFiltersContainer.appendChild(btnAll);
        
        uniqueExts.forEach(ext => {
            let styleInfo = getFileStyle(ext);
            let colorRGB = `rgb(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b})`;
            
            let btnExt = document.createElement('button');
            btnExt.className = 'btn-secondary';
            if (currentExtensionFilter === ext) btnExt.classList.add('active-filter');
            btnExt.style.padding = '4px 8px';
            btnExt.style.fontSize = '11px';
            btnExt.style.borderColor = `rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.5)`;
            btnExt.innerHTML = `<i class="${styleInfo.icon}" style="color: ${colorRGB};"></i> ${ext.toUpperCase()}`;
            
            if (currentExtensionFilter === ext) {
                btnExt.style.background = `rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.2)`;
                btnExt.style.boxShadow = `0 0 10px rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.5)`;
            }
            
            btnExt.addEventListener('click', () => {
                currentExtensionFilter = currentExtensionFilter === ext ? null : ext;
                renderCurrentNodeFiles();
            });
            extFiltersContainer.appendChild(btnExt);
        });
    }
    
    if (query) {
        filteredFiles = filteredFiles.filter(f => f.name.toLowerCase().includes(query));
    }
    
    if (currentExtensionFilter) {
        filteredFiles = filteredFiles.filter(f => {
            let ext = f.name.includes('.') ? f.name.split('.').pop().toLowerCase() : "file";
            return ext === currentExtensionFilter;
        });
    }
    
    if (filteredFiles.length === 0) {
        filesTableBody.innerHTML = '<tr><td colspan="2" style="text-align:center; color:var(--text-muted);">No se encontraron archivos.</td></tr>';
        gridContainer.innerHTML = '<p style="color:var(--text-muted); font-size:14px; grid-column: 1 / -1; text-align:center;">No se encontraron archivos.</p>';
    } else {
        filteredFiles.forEach(f => {
            let baseName = f.name;
            let ext = f.name.includes('.') ? f.name.split('.').pop() : "FILE";
            if (ext !== "FILE") baseName = f.name.substring(0, f.name.lastIndexOf('.'));
            
            let styleInfo = getFileStyle(ext);
            let colorRGB = `rgb(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b})`;
            
            let tr = document.createElement('tr');
            tr.style.background = `rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.03)`;
            tr.style.borderBottom = `1px solid rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.1)`;
            
            let tdName = document.createElement('td');
            
            // View Mode
            let viewDiv = document.createElement('div');
            viewDiv.className = 'file-name-container';
            viewDiv.style.display = 'flex';
            viewDiv.style.alignItems = 'center';
            viewDiv.style.gap = '10px';
            
            let nameSpan = document.createElement('span');
            nameSpan.innerHTML = `<i class="${styleInfo.icon} file-icon" style="color: ${colorRGB};"></i> ${f.name}`;
            
            let editBtn = document.createElement('button');
            editBtn.className = 'btn-icon';
            editBtn.innerHTML = '<i class="fa-solid fa-pen"></i>';
            editBtn.title = 'Renombrar';
            
            viewDiv.appendChild(nameSpan);
            viewDiv.appendChild(editBtn);
            
            // Edit Mode
            let editDiv = document.createElement('div');
            editDiv.style.display = 'none';
            editDiv.style.gap = '10px';
            
            let inputName = document.createElement('input');
            inputName.className = 'text-input';
            inputName.value = baseName;
            
            let saveBtn = document.createElement('button');
            saveBtn.className = 'btn-primary';
            saveBtn.style.padding = '5px 10px';
            saveBtn.innerHTML = '<i class="fa-solid fa-check"></i>';
            
            let cancelBtn = document.createElement('button');
            cancelBtn.className = 'btn-secondary';
            cancelBtn.style.padding = '5px 10px';
            cancelBtn.innerHTML = '<i class="fa-solid fa-xmark"></i>';
            
            editDiv.appendChild(inputName);
            editDiv.appendChild(saveBtn);
            editDiv.appendChild(cancelBtn);
            
            tdName.appendChild(viewDiv);
            tdName.appendChild(editDiv);
            
            // Logic
            editBtn.addEventListener('click', () => {
                viewDiv.style.display = 'none';
                editDiv.style.display = 'flex';
                inputName.focus();
            });
            
            cancelBtn.addEventListener('click', () => {
                editDiv.style.display = 'none';
                viewDiv.style.display = 'flex';
            });
            
            saveBtn.addEventListener('click', async () => {
                let newName = inputName.value.trim();
                if (newName && newName !== baseName) {
                    let result = await eel.rename_item(f.path, newName)();
                    if (result.success) {
                        let folderPath = orgPath.innerText;
                        showToast("Renombrado con éxito. Vuelve a escanear la carpeta para ver los cambios.");
                        editDiv.style.display = 'none';
                        nameSpan.innerHTML = `<i class="fa-solid fa-file file-icon"></i> ${newName}.${ext}`;
                        viewDiv.style.display = 'flex';
                    } else {
                        showToast("Error: " + result.error, "error");
                    }
                } else {
                    cancelBtn.click();
                }
            });
            
            let tdExt = document.createElement('td');
            tdExt.innerHTML = `<span style="background:rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.15); border: 1px solid rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.5); color: ${colorRGB}; padding:4px 8px; border-radius:4px; font-size:11px;">${ext.toUpperCase()}</span>`;
            
            tr.appendChild(tdName);
            tr.appendChild(tdExt);
            filesTableBody.appendChild(tr);
            
            // Grid Card
            let gridCard = document.createElement('div');
            gridCard.className = 'file-card-grid';
            
            // Apply semi-transparent background and border based on extension color
            gridCard.style.background = `rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.08)`;
            gridCard.style.border = `1px solid rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.4)`;
            gridCard.style.boxShadow = `inset 0 0 10px rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.1)`;
            
            gridCard.innerHTML = `
                <div class="icon-lg" style="color: ${colorRGB}; text-shadow: 0 0 10px rgba(${styleInfo.r}, ${styleInfo.g}, ${styleInfo.b}, 0.5);"><i class="${styleInfo.icon}"></i></div>
                <div class="name-grid" title="${f.name}">${baseName}</div>
                <div class="ext-grid" style="background-color: ${colorRGB}; color: #fff; text-shadow: none; box-shadow: 0 0 8px ${colorRGB};">${ext.toUpperCase()}</div>
            `;
            
            let editBtnGrid = document.createElement('button');
            editBtnGrid.className = 'btn-icon';
            editBtnGrid.innerHTML = '<i class="fa-solid fa-pen"></i>';
            editBtnGrid.style.position = 'absolute';
            editBtnGrid.style.top = '5px';
            editBtnGrid.style.right = '5px';
            editBtnGrid.title = 'Renombrar';
            editBtnGrid.addEventListener('click', () => {
                btnViewList.click();
                editBtn.click();
            });
            gridCard.appendChild(editBtnGrid);
            gridContainer.appendChild(gridCard);
        });
    }
}

// ==========================================
// ORGANIZADOR LOGIC
// ==========================================
let currentPreviewItems = [];
const btnOrgSelect = document.getElementById('btn-org-select');
const btnOrgExecute = document.getElementById('btn-org-execute');
const orgPath = document.getElementById('org-path');
const orgTableBody = document.querySelector('#org-table tbody');
const btnOrgAll = document.getElementById('btn-org-all');
const btnOrgNone = document.getElementById('btn-org-none');

btnOrgSelect.addEventListener('click', async () => {
    let folder = await eel.select_folder()();
    if (folder) {
        orgPath.innerText = folder;
        orgTableBody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-muted);">Generando vista previa...</td></tr>';
        btnOrgExecute.disabled = true;
        
        const recursive = document.getElementById('org-recursive').checked;
        const inplace = document.getElementById('org-inplace').checked;
        
        showGlobalLoader("Escaneando Directorio...");
        currentPreviewItems = await eel.generate_preview(folder, recursive, inplace)();
        hideGlobalLoader();
        renderOrgPreview();
    }
});

async function refreshPreview() {
    let folder = orgPath.innerText;
    if (folder && folder !== "Ninguna carpeta seleccionada") {
        orgTableBody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-muted);">Generando vista previa...</td></tr>';
        btnOrgExecute.disabled = true;
        const recursive = document.getElementById('org-recursive').checked;
        const inplace = document.getElementById('org-inplace').checked;
        showGlobalLoader("Actualizando Vista Previa...");
        currentPreviewItems = await eel.generate_preview(folder, recursive, inplace)();
        hideGlobalLoader();
        renderOrgPreview();
    }
}

document.getElementById('org-recursive').addEventListener('change', refreshPreview);
document.getElementById('org-inplace').addEventListener('change', refreshPreview);

function renderOrgPreview() {
    orgTableBody.innerHTML = '';
    let hasMovements = false;
    
    currentPreviewItems.forEach((item, index) => {
        if (item.action !== "skip") {
            hasMovements = true;
            item.selected = true;
            
            let tr = document.createElement('tr');
            
            let tdCheck = document.createElement('td');
            let cb = document.createElement('input');
            cb.type = 'checkbox';
            cb.checked = true;
            cb.dataset.index = index;
            cb.addEventListener('change', (e) => {
                currentPreviewItems[e.target.dataset.index].selected = e.target.checked;
                updateOrgExecuteButton();
            });
            
            let lbl = document.createElement('label');
            lbl.style.display = 'flex';
            lbl.style.alignItems = 'center';
            lbl.style.gap = '10px';
            lbl.style.cursor = 'pointer';
            lbl.appendChild(cb);
            lbl.appendChild(document.createTextNode(item.filename));
            tdCheck.appendChild(lbl);
            
            let tdAction = document.createElement('td');
            tdAction.innerHTML = `<span style="background:rgba(255,255,255,0.1); padding:4px 8px; border-radius:4px; font-size:11px;">${item.rule_name}</span>`;
            
            let tdDest = document.createElement('td');
            tdDest.innerText = item.destination.split('\\').pop() || item.destination.split('/').pop();
            
            tr.appendChild(tdCheck);
            tr.appendChild(tdAction);
            tr.appendChild(tdDest);
            orgTableBody.appendChild(tr);
        }
    });
    
    if (!hasMovements) {
        orgTableBody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-muted);">Ningún archivo coincide con las reglas.</td></tr>';
        btnOrgAll.disabled = true;
        btnOrgNone.disabled = true;
    } else {
        btnOrgAll.disabled = false;
        btnOrgNone.disabled = false;
    }
    updateOrgExecuteButton();
}

function updateOrgExecuteButton() {
    const selectedCount = currentPreviewItems.filter(i => i.action !== "skip" && i.selected).length;
    if (selectedCount > 0) {
        btnOrgExecute.disabled = false;
        btnOrgExecute.innerText = `Confirmar (${selectedCount} archivos)`;
    } else {
        btnOrgExecute.disabled = true;
        btnOrgExecute.innerText = `Confirmar (0 archivos)`;
    }
}

btnOrgAll.addEventListener('click', () => {
    document.querySelectorAll('#org-table input[type="checkbox"]').forEach(cb => { cb.checked = true; currentPreviewItems[cb.dataset.index].selected = true; });
    updateOrgExecuteButton();
});

btnOrgNone.addEventListener('click', () => {
    document.querySelectorAll('#org-table input[type="checkbox"]').forEach(cb => { cb.checked = false; currentPreviewItems[cb.dataset.index].selected = false; });
    updateOrgExecuteButton();
});

btnOrgExecute.addEventListener('click', async () => {
    btnOrgExecute.disabled = true;
    btnOrgExecute.innerText = "Organizando...";
    const filesToMove = currentPreviewItems.filter(i => i.action !== "skip" && i.selected);
    showGlobalLoader("Moviendo Archivos...");
    let result = await eel.execute_organization(filesToMove)();
    hideGlobalLoader();
    orgTableBody.innerHTML = `<tr><td colspan="3" style="text-align:center; color: var(--accent-neon);">¡Éxito! Se organizaron ${result.success} de ${result.total} archivos.</td></tr>`;
    btnOrgExecute.innerText = "Confirmar y Organizar";
    loadHistory();
});

// ==========================================
// HISTORIAL LOGIC
// ==========================================
const histTableBody = document.querySelector('#hist-table tbody');
const btnHistRefresh = document.getElementById('btn-hist-refresh');
const btnHistClear = document.getElementById('btn-hist-clear');
const btnHistUndoSelected = document.getElementById('btn-hist-undo-selected');
const histSelectAll = document.getElementById('hist-select-all');

let currentHistoryRecords = [];

btnHistRefresh.addEventListener('click', loadHistory);

btnHistClear.addEventListener('click', () => {
    showConfirm("¿Estás seguro de que quieres borrar todo el historial? No podrás deshacer tus organizaciones.", async () => {
        await eel.clear_history()();
        loadHistory();
    });
});

histSelectAll.addEventListener('change', (e) => {
    const isChecked = e.target.checked;
    document.querySelectorAll('.hist-checkbox').forEach(cb => {
        if (!cb.disabled) cb.checked = isChecked;
    });
    updateHistUndoBtn();
});

function updateHistUndoBtn() {
    let checkedCount = document.querySelectorAll('.hist-checkbox:checked').length;
    if (checkedCount > 0) {
        btnHistUndoSelected.disabled = false;
        btnHistUndoSelected.innerHTML = `<i class="fa-solid fa-rotate-left"></i> Deshacer Sel. (${checkedCount})`;
    } else {
        btnHistUndoSelected.disabled = true;
        btnHistUndoSelected.innerHTML = `<i class="fa-solid fa-rotate-left"></i> Deshacer Sel.`;
    }
}

btnHistUndoSelected.addEventListener('click', async () => {
    let selectedIds = Array.from(document.querySelectorAll('.hist-checkbox:checked')).map(cb => parseInt(cb.value));
    if (selectedIds.length > 0) {
        btnHistUndoSelected.disabled = true;
        btnHistUndoSelected.innerHTML = "Deshaciendo...";
        await eel.undo_multiple_operations(selectedIds)();
        loadHistory();
    }
});

async function loadHistory() {
    histSelectAll.checked = false;
    updateHistUndoBtn();
    
    histTableBody.innerHTML = '<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">Cargando...</td></tr>';
    let records = await eel.get_history()();
    histTableBody.innerHTML = '';
    
    if (records.length === 0) {
        histTableBody.innerHTML = '<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">No hay operaciones recientes.</td></tr>';
        return;
    }
    
    records.forEach(rec => {
        let tr = document.createElement('tr');
        
        let tdCheck = document.createElement('td');
        let cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.className = 'hist-checkbox';
        cb.value = rec.id;
        if (rec.status === 'REVERTED') cb.disabled = true;
        cb.addEventListener('change', updateHistUndoBtn);
        tdCheck.appendChild(cb);
        
        let tdTime = document.createElement('td');
        tdTime.style.fontFamily = "var(--tech-font)";
        tdTime.style.fontSize = "12px";
        tdTime.style.color = "var(--accent-neon)";
        tdTime.innerText = rec.timestamp;
        
        let tdSource = document.createElement('td'); tdSource.innerText = rec.source_path.split('\\').pop() || rec.source_path.split('/').pop();
        
        let tdDest = document.createElement('td');
        if (rec.status === 'REVERTED') {
            tdDest.innerText = "Revertido";
            tdDest.style.color = "var(--text-muted)";
            tr.style.opacity = "0.5";
        } else {
            tdDest.innerText = rec.destination_path.split('\\').pop() || rec.destination_path.split('/').pop();
        }
        
        let tdBtn = document.createElement('td');
        if (rec.status !== 'REVERTED') {
            let btn = document.createElement('button');
            btn.innerText = "Deshacer";
            btn.className = "btn-secondary";
            btn.style.padding = "5px 10px";
            btn.addEventListener('click', async () => {
                btn.disabled = true;
                btn.innerText = "...";
                let success = await eel.undo_operation(rec.id)();
                if (success) {
                    showToast("Operación revertida con éxito.");
                    loadHistory();
                }
                else {
                    showToast("No se pudo deshacer la operación.", "error");
                    btn.disabled = false;
                    btn.innerText = "Deshacer";
                }
            });
            tdBtn.appendChild(btn);
        }
        
        tr.append(tdCheck, tdTime, tdSource, tdDest, tdBtn);
        histTableBody.appendChild(tr);
    });
}


// ==========================================
// SETTINGS LOGIC
// ==========================================
const settingsTableBody = document.querySelector('#settings-table tbody');
const btnAddRule = document.getElementById('btn-add-rule');
const inputRuleName = document.getElementById('rule-folder-name');
const inputRuleExt = document.getElementById('rule-ext-input');
const inputRuleContains = document.getElementById('rule-contains-input');
const btnAddExt = document.getElementById('btn-add-ext');
const badgesContainer = document.getElementById('ext-badges-container');
const editRuleId = document.getElementById('edit-rule-id');
const btnCancelEdit = document.getElementById('btn-cancel-edit');
const ruleFormTitle = document.getElementById('rule-form-title');
const btnAddRuleText = document.getElementById('btn-add-rule-text');

let currentExtensions = [];

document.querySelector('[data-target="settings"]').addEventListener('click', loadSettings);

function renderBadges() {
    badgesContainer.innerHTML = '';
    currentExtensions.forEach((ext, index) => {
        let badge = document.createElement('span');
        badge.style.display = 'inline-flex';
        badge.style.alignItems = 'center';
        badge.style.gap = '5px';
        badge.style.padding = '3px 8px';
        badge.style.backgroundColor = 'rgba(0, 243, 255, 0.1)';
        badge.style.border = '1px solid var(--accent-neon)';
        badge.style.borderRadius = '12px';
        badge.style.color = 'var(--accent-neon)';
        badge.style.fontFamily = 'var(--tech-font)';
        badge.style.fontSize = '12px';
        
        let text = document.createElement('span');
        text.innerText = ext;
        
        let closeBtn = document.createElement('i');
        closeBtn.className = 'fa-solid fa-xmark';
        closeBtn.style.cursor = 'pointer';
        closeBtn.addEventListener('click', () => {
            currentExtensions.splice(index, 1);
            renderBadges();
        });
        
        badge.append(text, closeBtn);
        badgesContainer.appendChild(badge);
    });
}

if (btnAddExt) {
    btnAddExt.addEventListener('click', () => {
        let val = inputRuleExt.value.trim().toLowerCase();
        if (val) {
            val = val.replace(/[^a-z0-9]/g, '');
            if (val && !currentExtensions.includes(val)) {
                currentExtensions.push(val);
                renderBadges();
            }
            inputRuleExt.value = '';
        }
    });
    
    inputRuleExt.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            btnAddExt.click();
        }
    });
}

async function loadSettings() {
    settingsTableBody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-muted);">Cargando reglas...</td></tr>';
    let rules = await eel.get_custom_rules()();
    
    settingsTableBody.innerHTML = '';
    
    let customRules = rules.filter(r => r.condition_type === 'extensions');
    if (customRules.length === 0) {
        settingsTableBody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-muted);">No tienes reglas personalizadas.</td></tr>';
        return;
    }
    
    customRules.forEach(r => {
        let tr = document.createElement('tr');
        
        let tdName = document.createElement('td');
        tdName.innerText = r.target;
        
        let tdExt = document.createElement('td');
        tdExt.style.fontFamily = "var(--tech-font)";
        tdExt.style.color = "var(--accent-neon)";
        let extText = r.condition_value;
        if (r.contains_text) {
            extText += ` <span style="color:var(--text-muted); font-size:11px;">(Contiene: "${r.contains_text}")</span>`;
        }
        tdExt.innerHTML = extText;
        
        let tdAction = document.createElement('td');
        tdAction.style.display = 'flex';
        tdAction.style.gap = '5px';
        tdAction.style.justifyContent = 'center';
        
        let btnEdit = document.createElement('button');
        btnEdit.className = 'btn-icon';
        btnEdit.innerHTML = '<i class="fa-solid fa-pen" style="color:var(--accent-neon);"></i>';
        btnEdit.title = 'Editar regla';
        btnEdit.addEventListener('click', () => {
            inputRuleName.value = r.target;
            inputRuleContains.value = r.contains_text || "";
            currentExtensions = r.condition_value.split(',').map(e => e.trim()).filter(e => e);
            renderBadges();
            editRuleId.value = r.id;
            ruleFormTitle.innerText = "Editar Regla Personalizada";
            btnAddRuleText.innerText = "Actualizar Regla";
            btnCancelEdit.style.display = 'inline-block';
            document.querySelector('#settings').scrollIntoView({ behavior: 'smooth' });
        });
        
        let btnDel = document.createElement('button');
        btnDel.className = 'btn-icon';
        btnDel.innerHTML = '<i class="fa-solid fa-trash" style="color:#ff3366;"></i>';
        btnDel.title = 'Eliminar regla';
        btnDel.addEventListener('click', () => {
            showConfirm("¿Eliminar esta regla?", async () => {
                showGlobalLoader("Eliminando Regla...");
                let success = await eel.delete_custom_rule(r.id)();
                if (success) {
                    showToast("Regla eliminada correctamente.");
                    if (editRuleId.value == r.id) {
                        btnCancelEdit.click();
                    }
                    loadSettings();
                } else {
                    showToast("No se pudo eliminar la regla.", "error");
                }
                hideGlobalLoader();
            });
        });
        tdAction.append(btnEdit, btnDel);
        
        tr.append(tdName, tdExt, tdAction);
        settingsTableBody.appendChild(tr);
    });
}

if (btnCancelEdit) {
    btnCancelEdit.addEventListener('click', () => {
        editRuleId.value = '';
        inputRuleName.value = '';
        inputRuleExt.value = '';
        if(inputRuleContains) inputRuleContains.value = '';
        currentExtensions = [];
        renderBadges();
        ruleFormTitle.innerText = "Nueva Regla Personalizada";
        btnAddRuleText.innerText = "Guardar Regla";
        btnCancelEdit.style.display = 'none';
    });
}

if (btnAddRule) {
    btnAddRule.addEventListener('click', async () => {
        let folder = inputRuleName.value.trim();
        let ext = inputRuleExt.value.trim().toLowerCase();
        
        // Add pending extension if it wasn't added yet
        if (ext) {
            ext = ext.replace(/[^a-z0-9]/g, '');
            if (ext && !currentExtensions.includes(ext)) {
                currentExtensions.push(ext);
                renderBadges();
            }
            inputRuleExt.value = '';
        }
        
        if (!folder || currentExtensions.length === 0) {
            showToast("Debes ingresar nombre de carpeta y añadir al menos una extensión.", "error");
            return;
        }
        
        let extensionsStr = currentExtensions.join(',');
        
        btnAddRule.disabled = true;
        btnAddRuleText.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';
        
        let success = false;
        let isEdit = editRuleId.value !== '';
        let containsText = inputRuleContains ? inputRuleContains.value.trim() : "";
        showGlobalLoader(isEdit ? "Actualizando Regla..." : "Guardando Regla...");
        
        if (isEdit) {
            success = await eel.update_custom_rule(parseInt(editRuleId.value), folder, extensionsStr, containsText)();
        } else {
            success = await eel.add_custom_rule(folder, extensionsStr, containsText)();
        }
        
        if (success) {
            showToast(isEdit ? "Regla actualizada con éxito." : "Regla añadida con éxito.");
            btnCancelEdit.click();
            loadSettings();
        } else {
            showToast("Error al guardar la regla.", "error");
        }
        
        hideGlobalLoader();
        btnAddRule.disabled = false;
        btnAddRuleText.innerText = isEdit ? "Actualizar Regla" : "Guardar Regla";
    });
}

// ==========================================
// TOASTS Y MODALES CUSTOM (SCI-FI)
// ==========================================

function showGlobalLoader(text = "PROCESANDO...") {
    const loader = document.getElementById('global-loader');
    const loaderText = document.getElementById('global-loader-text');
    if (loader && loaderText) {
        loaderText.innerText = text;
        loader.classList.add('show');
    }
}

function hideGlobalLoader() {
    const loader = document.getElementById('global-loader');
    if (loader) {
        loader.classList.remove('show');
    }
}

function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    let icon = type === 'error' ? '<i class="fa-solid fa-triangle-exclamation" style="color:#ff3366"></i>' : '<i class="fa-solid fa-circle-check" style="color:var(--accent-neon)"></i>';
    toast.innerHTML = `${icon} <span>${message}</span>`;
    
    container.appendChild(toast);
    
    setTimeout(() => toast.classList.add('show'), 10);
    
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function showConfirm(message, onConfirm) {
    const overlay = document.getElementById('custom-modal-overlay');
    if (!overlay) return;
    const msgDiv = document.getElementById('custom-modal-message');
    const btnCancel = document.getElementById('modal-btn-cancel');
    const btnConfirm = document.getElementById('modal-btn-confirm');
    
    msgDiv.innerText = message;
    
    const cleanup = () => {
        overlay.classList.remove('show');
        btnCancel.removeEventListener('click', onCancel);
        btnConfirm.removeEventListener('click', onAccept);
    };
    
    const onCancel = () => cleanup();
    const onAccept = () => {
        cleanup();
        onConfirm();
    };
    
    btnCancel.addEventListener('click', onCancel);
    btnConfirm.addEventListener('click', onAccept);
    
    overlay.classList.add('show');
}

// ==========================================
// 3D TILT EFFECT LOGIC
// ==========================================
function apply3DTilt(element) {
    element.addEventListener('mousemove', (e) => {
        const rect = element.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        const centerX = rect.width / 2;
        const centerY = rect.height / 2;
        
        // Calculate rotation based on cursor position
        // Max rotation: 15 degrees
        const rotateX = ((y - centerY) / centerY) * -15; 
        const rotateY = ((x - centerX) / centerX) * 15;
        
        element.style.transform = `perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) scale3d(1.02, 1.02, 1.02)`;
    });
    
    element.addEventListener('mouseleave', () => {
        element.style.transform = 'perspective(1000px) rotateX(0deg) rotateY(0deg) scale3d(1, 1, 1)';
    });
}
// ==========================================
// WELCOME HUD LOGIC
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
    const welcomeOverlay = document.getElementById('welcome-modal-overlay');
    const btnCloseWelcome = document.getElementById('btn-close-welcome');
    
    if (welcomeOverlay && btnCloseWelcome) {
        // Show welcome screen every time for now to show off the HUD
        setTimeout(() => {
            welcomeOverlay.classList.add('show');
        }, 500);
        
        btnCloseWelcome.addEventListener('click', () => {
            welcomeOverlay.classList.remove('show');
        });
    }
});
