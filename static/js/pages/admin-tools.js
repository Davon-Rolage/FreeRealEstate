document.addEventListener('DOMContentLoaded', function() {
    const dataEl = document.getElementById('admin-tools-data');
    if (!dataEl) return;

    const csrfToken = dataEl.dataset.csrfToken;
    const url = dataEl.dataset.url;
    const modalEl = document.getElementById('toolOutputModal');
    const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
    const outputContent = document.getElementById('toolOutputContent');
    const spinner = document.getElementById('toolOutputSpinner');
    const title = document.getElementById('toolOutputTitle');

    document.addEventListener('click', function(e) {
        const btn = e.target.closest('[data-action="run-tool"]');
        if (!btn) return;

        const toolId = btn.dataset.toolId;
        const toolName = btn.closest('.admin-tool-card').querySelector('.card-title').textContent.trim();

        title.textContent = toolName + ' — Output';
        outputContent.textContent = '';
        spinner.classList.remove('d-none');
        outputContent.classList.add('d-none');
        modal.show();

        fetch(url, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrfToken,
                'X-Requested-With': 'XMLHttpRequest',
            },
            body: new URLSearchParams({ tool_id: toolId }),
        })
        .then(function(response) {
            return response.json();
        })
        .then(function(data) {
            spinner.classList.add('d-none');
            outputContent.classList.remove('d-none');

            let text = '';
            if (data.success) {
                text += data.output || '(no output)';
                if (data.errors) {
                    text += '\n\n--- STDERR ---\n' + data.errors;
                }
            } else {
                text += 'ERROR: ' + (data.error || 'Unknown error');
                if (data.output) {
                    text += '\n\n--- STDOUT ---\n' + data.output;
                }
                if (data.errors) {
                    text += '\n\n--- STDERR ---\n' + data.errors;
                }
            }
            outputContent.textContent = text;
        })
        .catch(function(err) {
            spinner.classList.add('d-none');
            outputContent.classList.remove('d-none');
            outputContent.textContent = 'Network/JS Error: ' + err.message;
        });
    });
});
