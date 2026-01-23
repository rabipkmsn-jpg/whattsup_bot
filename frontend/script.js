// script.js
const API_BASE = '/api';

// 1. Load Contacts
async function loadContacts() {
    const res = await fetch(`${API_BASE}/contacts`);
    const data = await res.json();
    const tbody = document.querySelector('#contacts-table tbody');
    tbody.innerHTML = '';
    
    data.forEach(c => {
        tbody.innerHTML += `
            <tr>
                <td><input type="checkbox" class="sel" data-id="${c.id}"></td>
                <td>${c.id}</td>
                <td>${c.name}</td>
                <td>${c.phone}</td>
                <td>${c.message}</td>
                <td id="status-${c.id}">${c.status}</td>
            </tr>`;
    });
}

// 2. Upload File
document.getElementById('excel-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const file = document.getElementById('excel-file').files[0];
    const formData = new FormData();
    formData.append('file', file);

    const res = await fetch(`${API_BASE}/upload-excel`, { method: 'POST', body: formData });
    if(res.ok) {
        alert("File Loaded!");
        loadContacts();
    }
});

// 3. Start Sending
document.getElementById('send-selected').addEventListener('click', async () => {
    const ids = Array.from(document.querySelectorAll('.sel:checked')).map(cb => parseInt(cb.dataset.id));
    if(ids.length === 0) return alert("Select numbers first!");

    document.getElementById('send-selected').innerText = "Sending... Keep WhatsApp Open";
    
    const res = await fetch(`${API_BASE}/send`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ ids })
    });
    
    const results = await res.json();
    for(let id in results) {
        const el = document.getElementById(`status-${id}`);
        if(el) el.innerText = results[id];
    }
    document.getElementById('send-selected').innerText = "Start Sending Messages";
});

// Initial Load
window.onload = loadContacts;