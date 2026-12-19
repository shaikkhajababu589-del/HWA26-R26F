const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const ROOT_DIR = __dirname;
const CONFIG_FILE = path.join(ROOT_DIR, 'config', 'app-config.xml');
const PY_SERVICE_PATH = path.join(ROOT_DIR, 'backend', 'db_service.py');

function readXmlTag(xml, tag, fallback) {
  const match = xml.match(new RegExp(`<${tag}>([^<]*)</${tag}>`, 'i'));
  return match ? match[1].trim() : fallback;
}

function loadConfig() {
  const cfg = {
    appName: 'WorkConnect',
    version: '4.0.0',
    nodeHost: '0.0.0.0',
    nodePort: 3000,
    pythonHost: '127.0.0.1',
    pythonPort: 5051
  };
  try {
    if (fs.existsSync(CONFIG_FILE)) {
      const xml = fs.readFileSync(CONFIG_FILE, 'utf8');
      cfg.appName = readXmlTag(xml, 'name', cfg.appName);
      cfg.version = readXmlTag(xml, 'version', cfg.version);
      cfg.nodeHost = readXmlTag(xml, 'nodeHost', cfg.nodeHost);
      cfg.nodePort = parseInt(readXmlTag(xml, 'nodePort', String(cfg.nodePort)), 10) || 3000;
      cfg.pythonHost = readXmlTag(xml, 'pythonHost', cfg.pythonHost);
      cfg.pythonPort = parseInt(readXmlTag(xml, 'pythonPort', String(cfg.pythonPort)), 10) || 5051;
    }
  } catch (err) {
    console.warn('[server.js] Could not read app-config.xml:', err.message);
  }
  return cfg;
}

const CONFIG = loadConfig();
let pythonProc = null;

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.ico': 'image/x-icon'
};

function setCorsHeaders(res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PUT, PATCH, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
}

function sendJson(res, statusCode, payload) {
  setCorsHeaders(res);
  const body = JSON.stringify(payload);
  res.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body)
  });
  res.end(body);
}

function checkPythonHealth() {
  return new Promise((resolve) => {
    const req = http.get(
      {
        hostname: CONFIG.pythonHost,
        port: CONFIG.pythonPort,
        path: '/health',
        timeout: 1200
      },
      (resp) => {
        let data = '';
        resp.on('data', (c) => (data += c));
        resp.on('end', () => {
          try {
            resolve({ ok: resp.statusCode === 200, data: JSON.parse(data) });
          } catch {
            resolve({ ok: false });
          }
        });
      }
    );
    req.on('error', () => resolve({ ok: false }));
    req.on('timeout', () => {
      req.destroy();
      resolve({ ok: false });
    });
  });
}

async function ensurePythonService() {
  const health = await checkPythonHealth();
  if (health.ok) {
    console.log(`[server.js] Connected to existing Python Supabase service on ${CONFIG.pythonHost}:${CONFIG.pythonPort}`);
    return;
  }

  const pyCmd = process.platform === 'win32' ? 'python' : 'python3';
  console.log(`[server.js] Starting Python Supabase service (${pyCmd} backend/db_service.py --serve)...`);
  pythonProc = spawn(pyCmd, [PY_SERVICE_PATH, '--serve'], {
    cwd: ROOT_DIR,
    stdio: ['ignore', 'pipe', 'pipe']
  });

  pythonProc.stdout.on('data', (chunk) => process.stdout.write(chunk));
  pythonProc.stderr.on('data', (chunk) => process.stderr.write(chunk));
  pythonProc.on('exit', (code) => {
    if (code !== null && code !== 0) {
      console.error(`[server.js] Python service exited with code ${code}`);
    }
    pythonProc = null;
  });

  for (let i = 0; i < 25; i++) {
    await new Promise((r) => setTimeout(r, 200));
    const check = await checkPythonHealth();
    if (check.ok) return;
  }
  console.warn('[server.js] Python Supabase service did not respond to /health within 5s');
}

function proxyToPython(req, res) {
  const chunks = [];
  req.on('data', (chunk) => chunks.push(chunk));
  req.on('end', () => {
    const body = Buffer.concat(chunks);
    const headers = {
      'Content-Type': req.headers['content-type'] || 'application/json; charset=utf-8'
    };
    if (req.headers['authorization']) {
      headers['Authorization'] = req.headers['authorization'];
    }
    if (req.headers['x-forwarded-for'] || req.socket?.remoteAddress) {
      headers['X-Forwarded-For'] = req.headers['x-forwarded-for'] || req.socket.remoteAddress;
    }
    if (body.length > 0) {
      headers['Content-Length'] = body.length;
    }

    const proxyReq = http.request(
      {
        hostname: CONFIG.pythonHost,
        port: CONFIG.pythonPort,
        path: req.url,
        method: req.method,
        headers
      },
      (proxyRes) => {
        setCorsHeaders(res);
        res.writeHead(proxyRes.statusCode || 500, {
          'Content-Type': proxyRes.headers['content-type'] || 'application/json; charset=utf-8'
        });
        proxyRes.pipe(res);
      }
    );

    proxyReq.on('error', (err) => {
      sendJson(res, 502, {
        error: 'Python Supabase service unavailable',
        detail: err.message
      });
    });

    if (body.length > 0) proxyReq.write(body);
    proxyReq.end();
  });
}

function serveStaticFile(req, res, pathname) {
  let target = pathname === '/' ? '/index.html' : pathname;
  try {
    target = decodeURIComponent(target);
  } catch {
    res.writeHead(400);
    return res.end('Bad Request');
  }

  const safePath = path.normalize(path.join(ROOT_DIR, target));
  const rel = path.relative(ROOT_DIR, safePath).replace(/\\/g, '/');
  if (rel.startsWith('..') || path.isAbsolute(rel)) {
    res.writeHead(403);
    return res.end('Forbidden');
  }

  const ext = path.extname(safePath).toLowerCase();
  const baseName = path.basename(safePath).toLowerCase();
  if (
    rel.startsWith('backend/') ||
    rel.startsWith('flet_ui/') ||
    rel.startsWith('supabase/') ||
    rel.startsWith('config/') ||
    rel.startsWith('data/') ||
    rel.startsWith('.git/') ||
    baseName === '.env' ||
    baseName.startsWith('.env.') ||
    ext === '.db' ||
    ext === '.py' ||
    ext === '.sql' ||
    rel === 'server.js' ||
    rel === 'package.json'
  ) {
    res.writeHead(403);
    return res.end('Forbidden');
  }

  fs.stat(safePath, (err, stat) => {
    if (err || !stat.isFile()) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('Not Found');
    }
    setCorsHeaders(res);
    res.writeHead(200, {
      'Content-Type': MIME_TYPES[ext] || 'application/octet-stream',
      'Cache-Control': 'no-cache'
    });
    fs.createReadStream(safePath).pipe(res);
  });
}

const server = http.createServer(async (req, res) => {
  if (req.method === 'OPTIONS') {
    setCorsHeaders(res);
    res.writeHead(204);
    return res.end();
  }

  const reqUrl = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
  const pathname = reqUrl.pathname;

  if (pathname === '/api/health') {
    const py = await checkPythonHealth();
    return sendJson(res, py.ok ? 200 : 503, {
      status: py.ok ? 'ok' : 'degraded',
      node: { host: CONFIG.nodeHost, port: CONFIG.nodePort, version: process.version },
      python: py.ok ? py.data : { status: 'unreachable' },
      app: { name: CONFIG.appName, version: CONFIG.version }
    });
  }

  if (pathname.startsWith('/api/')) {
    return proxyToPython(req, res);
  }

  return serveStaticFile(req, res, pathname);
});

function shutdown() {
  if (pythonProc) {
    pythonProc.kill();
    pythonProc = null;
  }
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 1000).unref();
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

(async () => {
  await ensurePythonService();
  server.listen(CONFIG.nodePort, CONFIG.nodeHost, () => {
    console.log(`[server.js] ${CONFIG.appName} v${CONFIG.version} running at http://localhost:${CONFIG.nodePort}`);
  });
})();
