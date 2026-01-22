const API_BASE = 'http://localhost:5000/api';

async function addContact(phone, message, name) {
    const response = await fetch(`${API_BASE}/contacts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phone_number: phone, message, name })
    });
    return response.ok;
}

document.getElementById('contact-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const phone = document.getElementById('phone').value;
    const message = document.getElementById('message').value;
    const ok = await addContact(phone, message, null);
    if (ok) {
        alert('Contact added');
        document.getElementById('contact-form').reset();
    }
});

document.getElementById('excel-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const file = document.getElementById('excel-file').files[0];
    const formData = new FormData();
    formData.append('file', file);
    const response = await fetch(`${API_BASE}/upload-excel`, {
        method: 'POST',
        body: formData
    });
    if (response.ok) {
        alert('Excel uploaded');
        loadContacts();
    }
});

async function loadContacts() {
    const response = await fetch(`${API_BASE}/contacts`);
    const contacts = await response.json();
    const tbody = document.querySelector('#contacts-table tbody');
    tbody.innerHTML = '';
    contacts.forEach(contact => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><input type="checkbox" class="sel" data-id="${contact.id}"></td>
            <td>${contact.id}</td>
            <td>${contact.name || ''}</td>
            <td>${contact.phone_number}</td>
            <td>${contact.message}</td>
            <td class="status">${contact.status || 'pending'}</td>
        `;
        tbody.appendChild(tr);
    });
}

document.getElementById('load-contacts').addEventListener('click', loadContacts);

document.getElementById('select-all').addEventListener('change', (e) => {
    const checked = e.target.checked;
    document.querySelectorAll('#contacts-table .sel').forEach(cb => cb.checked = checked);
});

document.getElementById('send-selected').addEventListener('click', async () => {
    const ids = Array.from(document.querySelectorAll('#contacts-table .sel'))
        .filter(cb => cb.checked)
        .map(cb => Number(cb.dataset.id));
    if (!ids.length) { alert('No contacts selected'); return; }
    const btn = document.getElementById('send-selected');
    btn.disabled = true;
    btn.textContent = 'Sending...';
    try {
        const resp = await fetch(`${API_BASE}/send`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ids })
        });
        if (!resp.ok) throw new Error('Server error');
        const result = await resp.json();
        // refresh full contact list to update statuses reliably
        await loadContacts();
        alert('Send completed');
    } catch (err) {
        console.error(err);
        alert('Send failed: ' + err.message);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Send Selected';
    }
});

// Load on start
loadContacts();