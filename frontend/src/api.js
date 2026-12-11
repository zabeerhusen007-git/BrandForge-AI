const API_BASE = '';

async function handleJson(res) {
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      msg = data.detail || JSON.stringify(data);
    } catch {
      // ignore parse failure
    }
    throw new Error(msg);
  }
  return res.json();
}

export async function fetchProviders() {
  const res = await fetch(`${API_BASE}/api/providers`);
  return handleJson(res);
}

export async function updateProviders(payload) {
  const res = await fetch(`${API_BASE}/api/providers`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleJson(res);
}

export async function testProviderConnection(provider) {
  const res = await fetch(`${API_BASE}/api/providers/test`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ provider }),
  });
  return handleJson(res);
}

export async function fetchProjects() {
  const res = await fetch(`${API_BASE}/api/projects`);
  return handleJson(res);
}

export async function deleteProject(projectId) {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}`, {
    method: 'DELETE',
  });
  return handleJson(res);
}

export async function generateLogos(brief) {
  const res = await fetch(`${API_BASE}/api/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(brief),
  });
  return handleJson(res);
}

export async function refineConcept(conceptId, instruction, provider = null) {
  const res = await fetch(`${API_BASE}/api/concepts/${conceptId}/refine`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ instruction, provider }),
  });
  return handleJson(res);
}

export async function downloadExportPng(conceptId, exportConfig) {
  const res = await fetch(`${API_BASE}/api/concepts/${conceptId}/export`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(exportConfig),
  });
  if (!res.ok) {
    throw new Error(`Export failed (${res.status})`);
  }
  const blob = await res.blob();
  const safeName = (exportConfig.brand_name || 'logo').replace(/[^a-z0-9]/gi, '_');
  triggerBlobDownload(
    blob,
    `${safeName}_${exportConfig.variant}_${exportConfig.background}_${exportConfig.size}px.png`
  );
}

export async function downloadBrandKitZip(conceptId, brandName, tagline) {
  const params = new URLSearchParams({
    brand_name: brandName || '',
    tagline: tagline || '',
  });
  const res = await fetch(
    `${API_BASE}/api/concepts/${conceptId}/brand-kit?${params.toString()}`
  );
  if (!res.ok) {
    throw new Error(`Brand kit download failed (${res.status})`);
  }
  const blob = await res.blob();
  const safeName = (brandName || 'brand').replace(/[^a-z0-9]/gi, '_');
  triggerBlobDownload(blob, `${safeName}_brand_kit.zip`);
}

function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
